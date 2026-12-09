"""Generate or verify the npm-package metadata for the reviewed list."""
import argparse
import hashlib
import json
from pathlib import Path
import re

from catalog import build

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/comment-reviewed-url-sha256.txt"
MANIFEST = ROOT / "data/manifest.json"
VERSION = r"(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)"

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--write", action="store_true", help="regenerate the manifest after a reviewed update")
    p.add_argument("--release-tag", help="verify a publish tag matches the package")
    args = p.parse_args()
    package = json.loads((ROOT/"package.json").read_text())
    version = package["version"]
    if package["name"] != "steem-baitmark" or not re.fullmatch(VERSION, version):
        p.error("unexpected package or version")
    if args.release_tag and args.release_tag != "npm-v" + version:
        p.error("release tag must match package version")
    reviewed = build(json.loads((ROOT/"data/reviews.json").read_text())).encode("ascii")
    if DATA.read_bytes() != reviewed:
        p.error("regenerate the reviewed export first")
    manifest = {
        "schema": 1,
        "version": version,
        "file": DATA.name,
        "count": len(reviewed.splitlines()),
        "sha256": hashlib.sha256(reviewed).hexdigest(),
    }
    output = json.dumps(manifest, indent=2) + "\n"
    if args.write:
        MANIFEST.write_text(output, encoding="ascii")
    elif not MANIFEST.is_file() or MANIFEST.read_text(encoding="ascii") != output:
        p.error("manifest mismatch; regenerate with --write")
    print(f"Verified {package['name']}@{version}: {manifest['count']} reviewed hashes")

if __name__ == "__main__":
    main()
