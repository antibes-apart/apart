"""Report or validate the exact sixteen K/L Pages source changes."""
from base64 import b64encode
import json
from pathlib import Path
import sys
import subprocess

from build import SITE


def main():
    exported = Path(sys.argv[1])
    paths = {"about.html", "sitemap.xml"}
    manifest = json.loads((SITE / "_guides/annual-release.json").read_text())
    paths.update(x.lstrip("/") for pair in manifest["routes"].values() for x in pair.values())
    if len(paths) != 16:
        raise SystemExit("Incorrect annual export membership")
    if len(sys.argv) > 2 and sys.argv[2] == "--emit":
        for path in sorted(paths):
            encoded = b64encode((exported / path).read_bytes()).decode()
            for offset in range(0, len(encoded), 4000):
                print("ANNUAL_EXPORT", path, offset, encoded[offset:offset+4000])
        return
    base = "8b2d4bb275c237baab8370ad19db12c5fb4ee28c"
    for target in exported.rglob("*"):
        if target.is_file():
            name = target.relative_to(exported).as_posix()
            if target.read_bytes() != (SITE / name).read_bytes():
                raise SystemExit("Source export mismatch: " + name)
            if name not in paths:
                prior = subprocess.check_output(["git", "show", f"{base}:{name}"], cwd=SITE)
                if prior != target.read_bytes():
                    raise SystemExit("Unexpected public difference: " + name)


if __name__ == "__main__":
    main()
