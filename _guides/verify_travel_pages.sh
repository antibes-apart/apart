#!/usr/bin/env bash
# Build the production checkout with the pinned GitHub Pages Jekyll engine.
set -euo pipefail
apart_output=$1
mkdir -p "$apart_output"
apart_output=$(realpath "$apart_output")
apart_image=ghcr.io/actions/jekyll-build-pages@sha256:6791ebfd912185ed59bfb5fb102664fa872496b79f87ff8b9cfba292a7345041
apart_jekyll() {
  docker run --rm --network none --user "$(id -u):$(id -g)" \
    --mount "type=bind,src=$PWD,dst=/src,readonly" \
    --mount "type=bind,src=$apart_output,dst=/tmp/output" \
    --entrypoint jekyll "$apart_image" build --safe --source /src "$@"
}
apart_today=$(TZ=Europe/Paris date +%F)
apart_jekyll --destination /tmp/output/actual
test "$apart_today" = "$(TZ=Europe/Paris date +%F)"
python3 -B _guides/build.py --as-of "$apart_today" --release --render-pages --output "$apart_output/expected-actual" >/dev/null
diff -rq --exclude=_checks "$apart_output/expected-actual" "$apart_output/actual"
for label in fresh stale; do
  case "$label" in fresh) day=2026-12-16;; stale) day=2027-01-13;; esac
  printf 'time: %s 12:00:00 +0100\n' "$day" > "$apart_output/clock.yml"
  apart_jekyll --destination "/tmp/output/$label" --config /src/_config.yml,/tmp/output/clock.yml
  python3 -B _guides/build.py --as-of "$day" --release --render-pages --output "$apart_output/expected-$label" >/dev/null
  diff -rq --exclude=_checks "$apart_output/expected-$label" "$apart_output/$label"
done
