# Apart Antibes booking enquiries by email

The default site build keeps bilingual links to Gmail and WhatsApp. The opt-in frontend sends enquiries to the separate Cloudflare Worker `apart`. The Worker submits one plain-text email from `enquiries@apartantibes.com` to `antibescharmingapartment@gmail.com`, with the visitor’s validated address as Reply-To. The form reports “sent for delivery” after Cloudflare accepts the message. Actual delivery is checked in Gmail.

## Launch in Cloudflare Workers Builds

1. In **Compute → Email Service → Email Sending**, confirm **apartantibes.com** is onboarded and **antibescharmingapartment@gmail.com** is **Verified** in **Destination Addresses**. In the sending domain’s **Settings**, turn **Enable email preview** off and leave **Drop suppressed recipients** off. Keep existing inbound routing and apex MX in place. The verified recipient is supported on Workers Free. [Sending setup](https://developers.cloudflare.com/email-service/get-started/send-emails/) · [Domain settings](https://developers.cloudflare.com/email-service/configuration/domains/) · [Workers Free](https://developers.cloudflare.com/changelog/post/2026-11-24-email-sending-workers-free/)
2. Confirm the existing `www` DNS record is proxied, HTTPS works, and no other Worker owns the exact `https://www.apartantibes.com/api/enquiry` route. In **Workers & Pages → apart → Settings → Variables and Secrets**, add a **Secret** named `APART_SMOKE_TOKEN` under the production runtime settings. Generate its value locally with `openssl rand -hex 32` and keep it private. The smoke config uses `keep_vars: true` to preserve dashboard-managed values during deploy. Build-time variables are separate from runtime secrets. [Worker Routes](https://developers.cloudflare.com/workers/configuration/routing/routes/) · [Runtime secrets](https://developers.cloudflare.com/workers/configuration/secrets/) · [Build and runtime settings](https://developers.cloudflare.com/workers/ci-cd/builds/configuration/)
3. In **Workers & Pages → apart → Settings → Build**, confirm the connected repo is **antibes-apart/apart**. Under **Build Configuration**, set **Root directory** to `/`, leave **Build command** blank and paste the smoke **Deploy command** below. Under **Branch control**, turn **Enable Preview Builds** off and set **Production branch** to `feature/apart-enquiry-email`. Leave the integration’s existing build authorization in place. [Build settings](https://developers.cloudflare.com/workers/ci-cd/builds/configuration/) · [Branch control](https://developers.cloudflare.com/workers/ci-cd/builds/build-branches/)

   ```sh
   npx --yes wrangler@4.173.1 deploy --config _enquiry/worker/wrangler.dashboard-smoke.json
   ```

4. Trigger the build for the reviewed feature-branch commit. Saving settings applies them to the next build. In **Deployments → View Build History**, use **Retry build** if the history already has a build for that exact branch and commit. Otherwise use the next owner-approved push to that feature branch or a branch-specific [Workers Builds deploy hook](https://developers.cloudflare.com/workers/ci-cd/builds/deploy-hooks/) kept private. Check the commit, command and result in the build history. Under **Settings → Domains & Routes**, verify the exact HTTPS route and keep **workers.dev** and public preview URLs off. [Cloudflare build retries](https://developers.cloudflare.com/workers/ci-cd/builds/troubleshoot/) · [How retries apply settings](https://developers.cloudflare.com/workers/ci-cd/builds/configuration/#build-settings)
5. With the public form still off, run the authenticated test below once and confirm the synthetic email reached Gmail. **After Root confirms receipt and authorizes activation**, replace the deploy command with the live command below and trigger the same reviewed commit again. Confirm the live deployment succeeded. Remove the runtime `APART_SMOKE_TOKEN` in the Worker’s **Variables and Secrets** after the live deployment. Publish the opt-in Pages frontend last.

   ```sh
   npx --yes wrangler@4.173.1 deploy --config _enquiry/worker/wrangler.dashboard-live.json
   ```

Both configurations deploy Worker `apart` and the same HTTPS route. The staged configuration uses a separate entry point that requires the secret header and accepts only the fixed synthetic payload. The live bundle uses the regular form handler and contains no smoke authentication or synthetic payload.

| Worker binding | Setting |
|---|---|
| `EMAIL` | Email Sending. Single destination `antibescharmingapartment@gmail.com`, allowed sender `enquiries@apartantibes.com`. |
| `ENQUIRY_RATE` | Rate Limiting. Namespace `28371201`, 5 requests per 60 seconds per derived client key, per Cloudflare location. |
| `ENQUIRY_BUDGET` | Rate Limiting. Namespace `28371202`, 30 requests per 60 seconds per Cloudflare location across clients. |

Keep Worker observability off. If either rate namespace ID is already allocated to another service in this Cloudflare account, choose unused IDs and update both configs in the review. [Binding restrictions](https://developers.cloudflare.com/email-service/configuration/send-bindings/) · [Native rate limiting](https://developers.cloudflare.com/workers/runtime-apis/bindings/rate-limit/)

### Authenticated inbox test

The route uses the public HTTPS hostname. In smoke mode, an ordinary form submission or a request without the exact secret and synthetic fields cannot send mail. `GET` should return `405`; a same-origin JSON POST with no secret should return `403`. Both checks send no email.

In your own Bash terminal, paste the private secret at the hidden prompt. Curl reads the secret header from standard input. The secret stays out of shell history, the curl argument list and the URL. Use Python 3.10+ for the dates.

```bash
(
  set +x
  read -r -s -p 'Apart smoke secret: ' apart_smoke_token || exit 1
  printf '\n'
  apart_smoke_payload=$(python3 - <<'PYTHON'
import datetime as d
import json
from zoneinfo import ZoneInfo

today = d.datetime.now(ZoneInfo("Europe/Paris")).date()
print(json.dumps({
    "locale": "en",
    "arrival": str(today + d.timedelta(days=1)),
    "departure": str(today + d.timedelta(days=3)),
    "guests": "2",
    "email": "smoke@example.com",
    "note": "Synthetic Apart Antibes delivery check",
    "website": "",
}))
PYTHON
  ) || exit 1
  printf 'X-Apart-Smoke-Token: %s\n' "$apart_smoke_token" |
    curl -q --proto '=https' --silent --show-error --fail-with-body \
      --header @- --header 'Origin: https://www.apartantibes.com' \
      --header 'Content-Type: application/json' --data-binary "$apart_smoke_payload" \
      https://www.apartantibes.com/api/enquiry
)
```

Expect `{"ok":true}`, then find **Apart Antibes booking enquiry** containing **Synthetic Apart Antibes delivery check**. Check Spam if necessary. Use Gmail’s **Show original** to confirm From `enquiries@apartantibes.com`, Reply-To `smoke@example.com` and passing domain authentication. If Gmail delivery remains unverified, keep the regular form off and check the [Email Sending Activity log](https://developers.cloudflare.com/email-service/observability/logs/). Never paste the runtime secret or deploy hook URL into GitHub, chat, logs or screenshots.

### Publish the frontend

GitHub Pages currently publishes `main` at `/(root)`. Use a dedicated static artifact branch to publish. This keeps build and Worker source, test fixtures, project docs and logs outside Pages. The example below assumes a new release branch named `release/apart-enquiry-public`. Use a clean, reviewed checkout.

```sh
set -e
apart_release=$(mktemp -d)
python3 -B _enquiry/build_public.py --output "$apart_release/fallback"
python3 -B _enquiry/build_public.py --output "$apart_release/public" --enable-enquiry
touch "$apart_release/public/.nojekyll"
git -C "$apart_release/public" init -b release/apart-enquiry-public
git -C "$apart_release/public" add .
git -C "$apart_release/public" diff --cached --name-only
git -C "$apart_release/public" commit -m "Publish approved Apart Antibes enquiry frontend"
git -C "$apart_release/public" push https://github.com/antibes-apart/apart.git HEAD:refs/heads/release/apart-enquiry-public
```

In **GitHub → antibes-apart/apart → Settings → Pages → Build and deployment**, select **Deploy from a branch**, **release/apart-enquiry-public**, **/(root)**, then **Save**. Keep the existing custom domain. Require HTTPS at the public edge before go-live. Verify the Home, About and Contact canonicals, sitemap, FR and EN enquiry links, direct-contact fallback, and that paths such as `/_enquiry/app.py` and `/docs/project-brain/BOOKING-EMAIL.md` return 404. [GitHub Pages publishing source](https://docs.github.com/en/pages/getting-started-with-github-pages-site/configuring-a-publishing-source-for-your-github-pages-site)

To roll back immediately, remove the Worker’s exact route in **Settings → Domains & Routes** and switch Pages back to the recorded approved static source. Pause further deployment until the Worker and Builds settings are reviewed because a new deploy can reapply the configured route. For the current deployment that source is `main` at `/(root)` **only while it remains the static-only release**. If source code has since been merged there, publish the retained fallback artifact to a static-only branch and select that branch instead. Verify the direct links after rollback.

## Privacy and verification scope

The updated form asks for dates, guest count, a full name, a reply address and an optional 500-character note. Its French and English notices explain Cloudflare delivery to the host’s Gmail, the purpose, and how to contact the host about the data. The owner should confirm mailbox access and retention and reflect those practices in the site privacy information before launch. The app has no storage or analytics for enquiries. Rate limiting uses short-lived counters with a derived per-client key and a location-wide budget. Cloudflare processes email and retains delivery metadata in its Activity log even with email-content preview disabled.

A successful provider call indicates acceptance for delivery. The client blocks overlapping submissions in the same form and makes no automatic retries. A visitor can still resubmit after an ambiguous network failure or from a fresh page. The rate limits are approximate and per Cloudflare location. The verified destination, domain, route and inbox delivery require the owner’s account-side check.

The implementation branches from approved live main `34b403a32a2dccdf159f692f2252c99636d1339e` and reuses the bilingual rendering, styles and test scaffold from verified Mission B `f4bc99f7641be3bf8c6edc9bc48590e8751beabd`. It retains the live headings, SEO URLs and existing consent scripts. The separate Python simulator is development-only. Tourism remains in [PR #4](https://github.com/antibes-apart/apart/pull/4).

### Rollout checkpoint, 14 December 2026

The owner connected the dedicated `apart` Worker build to `antibes-apart/apart`. The launch check uses the smoke-only deploy command and the reviewed feature branch; no production site attachment beyond the separately scoped `/api/enquiry` test route. Do not enable the public form until delivery is confirmed. Cloudflare’s Email Sending destination is verified and email content previews are disabled for the Apart Antibes sending domain. No test receipt confirmed yet.

## Release update: required name and a maximum of five guests

The owner confirmed the previous test email arrived. Use the existing result as delivery evidence. This update keeps the same route and fixed delivery binding. The initial-launch commands above record the original setup.

1. Review the exact revision on `feature/apart-enquiry-party-name`, based on deployed Worker source `b91fade6ce090904109bae11a5dcd0d452971735`. For the update only, deploy `_enquiry/worker/wrangler.dashboard-transition.json` through the approved Workers Builds release process. This version enforces 1–5 guests. It accepts the old form payload when the name field is absent and requires a valid name when it is present.
2. From the green **Booking enquiry checks** run for that revision, download and unpack `apart-contact-frontend`. Run `sha256sum -c SHA256SUMS` in the extracted directory. In a static-only review branch based on live main `9185f9924f160853869a73121ff612f930571866`, replace only `contact.html` and `scripts/enquiry.js` with the verified files at those same paths. Approve and publish those two files through the existing static release process. The optional local equivalent is `python3 -B _enquiry/build_public.py --output /path/to/new-directory --enable-enquiry` at the reviewed Worker-source revision, then copy those two files from the resulting directory. Check that the static diff contains only those two files.
3. Verify both public languages show the required name and the estimated 1–5 guest range, and that Contact loads `/scripts/enquiry.js?v=2`. Confirm the direct contact links on both pages. Let cached copies of the prior Contact page expire before deploying the strict `_enquiry/worker/wrangler.dashboard-live.json` from the same reviewed revision. Check rendering and client validation without submitting another real enquiry.

To roll back only the frontend after the strict deploy, restore the transition config before republishing the prior static files. The five-person limit remains enforced during the transition.
