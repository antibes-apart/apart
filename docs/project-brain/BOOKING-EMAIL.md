# Apart Antibes booking enquiries by email

The public form is opt-in. The normal static build keeps bilingual links to Gmail and WhatsApp. The opted-in build adds the FR/EN form, and its same-origin POST goes to the separate `apart-antibes-enquiries` Worker. The Worker submits a single plain-text email from `enquiries@apartantibes.com` to `antibescharmingapartment@gmail.com`. The visitor’s validated address appears as Reply-To. Cloudflare’s acceptance lets the form report “sent for delivery”. The owner can check actual delivery in Gmail.

## Owner launch checklist

1. In Cloudflare, open **Compute → Email Service → Email Sending** and confirm **apartantibes.com** is onboarded. Under **Destination Addresses**, confirm **antibescharmingapartment@gmail.com** is **Verified**. Open the sending domain’s **Settings**, turn **Enable email preview** off and leave **Drop suppressed recipients** off. Cloudflare’s outbound setup may add records for its bounce handling and authentication. Keep existing inbound routing and apex MX in place. Sending to the verified Gmail address is available on Workers Free. [Onboard a sending domain](https://developers.cloudflare.com/email-service/get-started/send-emails/) · [Verify a destination](https://developers.cloudflare.com/email-service/configuration/destination-addresses/) · [Domain settings](https://developers.cloudflare.com/email-service/configuration/domains/) · [Workers Free](https://developers.cloudflare.com/changelog/post/2026-11-24-email-sending-workers-free/)
2. On your own computer, check out the reviewed PR commit and run the private test below. Use your own Cloudflare browser session for Wrangler OAuth. Proceed when the smoke email is visible in Gmail and the From and Reply-To match the checks below. [Wrangler browser login](https://developers.cloudflare.com/workers/wrangler/commands/general/#login) · [Remote email binding support](https://developers.cloudflare.com/workers/local-development/bindings-per-env/)
3. In **apartantibes.com → DNS → Records**, confirm the existing `www` record is proxied and the HTTPS site works. In **Workers & Pages**, check that no existing Worker owns the exact HTTPS route `www.apartantibes.com/api/enquiry`. Deploy from the same reviewed checkout using the command under **Worker deployment**. Verify the route and bindings in the Worker dashboard before publishing the form. [Worker Routes and proxied DNS](https://developers.cloudflare.com/workers/configuration/routing/routes/)
4. Use **Publish the frontend** after the inbox check and Worker deployment succeed. Confirm both languages load and keep the direct email and WhatsApp links. Keep a copy of the fallback build and record the existing Pages source before changing it.

### Private inbox smoke test

Run in the reviewed checkout with Node.js 24+ and Python 3.10+. Open the Cloudflare login only on your own computer. This session listens on loopback, uses local rate counters and reaches the real Email Sending binding. The smoke configuration has no public route or preview URL.

```sh
npx --yes wrangler@4.173.1 login
npx --yes wrangler@4.173.1 dev --config _enquiry/worker/wrangler.smoke.json --ip 127.0.0.1 --local-protocol https --port 8787
```

Leave Wrangler running. In a second terminal, run the following once. Curl connects to the loopback Worker, keeping the production hostname and Origin for the request checks. The certificate exception applies to this loopback test only.

```sh
python3 -c 'import datetime as d, json; from zoneinfo import ZoneInfo; t=d.datetime.now(ZoneInfo("Europe/Paris")).date(); print(json.dumps(dict(locale="en", arrival=str(t+d.timedelta(days=1)), departure=str(t+d.timedelta(days=3)), guests="2", email="smoke@example.com", note="Synthetic Apart Antibes delivery check", website="")))' |
  curl --noproxy '*' --connect-to www.apartantibes.com:443:127.0.0.1:8787 \
    --insecure --silent --show-error --fail-with-body \
    https://www.apartantibes.com/api/enquiry \
    -H 'Origin: https://www.apartantibes.com' -H 'Content-Type: application/json' \
    --data-binary @-
```

Expect `{"ok":true}`, then look in Gmail for **Apart Antibes booking enquiry** containing **Synthetic Apart Antibes delivery check**. Check Spam if necessary and use Gmail’s **Show original** to confirm the From is `enquiries@apartantibes.com`, Reply-To is `smoke@example.com` and domain authentication passes. Stop Wrangler with Ctrl+C after the test. If the email cannot be found, use Email Sending’s Activity log to inspect delivery status and keep the public form off. [Cloudflare Activity log](https://developers.cloudflare.com/email-service/observability/logs/)

### Worker deployment

The Cloudflare documentation specifies Wrangler for these restricted Email Sending and rate-limit bindings. Deploy the checked-in configuration with browser OAuth so all restrictions are applied together. This path needs no account token or shared secret.

```sh
npx --yes wrangler@4.173.1 deploy --config _enquiry/worker/wrangler.json
```

In **Workers & Pages → apart-antibes-enquiries**, confirm **Settings → Domains & Routes** lists the one HTTPS route `https://www.apartantibes.com/api/enquiry`, with `workers.dev` and public version preview URLs off. Confirm the bindings below and keep Worker observability off. The two rate-limit namespace IDs are intended to be unique within this Cloudflare account. If either ID is already allocated, choose an unused one and update both config files together.

| Worker binding | Setting |
|---|---|
| `EMAIL` | Email Sending. Single destination `antibescharmingapartment@gmail.com`, allowed sender `enquiries@apartantibes.com`. |
| `ENQUIRY_RATE` | Rate Limiting. Namespace `28371201`, 5 requests per 60 seconds per derived client key, per Cloudflare location. |
| `ENQUIRY_BUDGET` | Rate Limiting. Namespace `28371202`, 30 requests per 60 seconds per Cloudflare location across clients. |

Before exposing the form, check that `GET https://www.apartantibes.com/api/enquiry` returns `405` and a POST with no Origin returns `403`. Those checks send no email. [Binding restrictions](https://developers.cloudflare.com/email-service/configuration/send-bindings/) · [Email Sending Workers API](https://developers.cloudflare.com/email-service/api/send-emails/workers-api/) · [Native rate-limiting binding](https://developers.cloudflare.com/workers/runtime-apis/bindings/rate-limit/)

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

To roll back immediately, remove the Worker’s exact route in **Settings → Domains & Routes** and switch Pages back to the recorded approved static source. For the current deployment that source is `main` at `/(root)` **only while it remains the static-only release**. If source code has since been merged there, publish the retained fallback artifact to a static-only branch and select that branch instead. Verify the direct links after rollback.

## Privacy and verification scope

The form asks for dates, guest count, a reply address and an optional 500-character note. Its French and English notices explain Cloudflare delivery to the host’s Gmail, the purpose, and how to contact the host about the data. The owner should confirm mailbox access and retention and reflect those practices in the site privacy information before launch. The app has no storage or analytics for enquiries. Rate limiting uses short-lived counters with a derived per-client key and a location-wide budget. Cloudflare processes email and retains delivery metadata in its Activity log even with email-content preview disabled.

A successful provider call indicates acceptance for delivery. The client blocks overlapping submissions in the same form and makes no automatic retries. A visitor can still resubmit after an ambiguous network failure or from a fresh page. The rate limits are approximate and per Cloudflare location. The verified destination, domain, route and inbox delivery require the owner’s account-side check.

The implementation branches from approved live main `34b403a32a2dccdf159f692f2252c99636d1339e` and reuses the bilingual rendering, styles and test scaffold from verified Mission B `f4bc99f7641be3bf8c6edc9bc48590e8751beabd`. It retains the live headings, SEO URLs and existing consent scripts. The separate Python simulator is development-only. Tourism remains in [PR #4](https://github.com/antibes-apart/apart/pull/4).
