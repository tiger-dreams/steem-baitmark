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

def deferred_links(rows, blocked):
    if not isinstance(rows, list) or len(rows) > 24:
        raise ValueError("expected at most 24 reviewed deferred links")
    entries = {}
    for row in rows:
        if not isinstance(row, dict) or set(row) != {"sha256", "status", "reviewedAt", "expiresAt"}:
            raise ValueError("unexpected deferred review fields")
        key, start, end = row["sha256"], row["reviewedAt"], row["expiresAt"]
        if (not isinstance(key, str) or not re.fullmatch(r"[a-f0-9]{64}", key)
                or row["status"] != "deferred" or key in blocked or key in entries
                or type(start) is not int or type(end) is not int
                or not 0 < start < end < 4_102_444_800 or end - start > 30 * 86400):
            raise ValueError("invalid or conflicting deferred review")
        entries[key] = end
    return [{"sha256": key, "expiresAt": entries[key]} for key in sorted(entries)]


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
    try:
        if (ROOT/"data/pending-reviews.json").exists():
            rows = json.loads((ROOT/"data/pending-reviews.json").read_text())
            manifest["pending"] = deferred_links(rows, set(reviewed.decode("ascii").splitlines()))
    except ValueError as exc:
        p.error(str(exc))
    output = json.dumps(manifest, indent=2) + "\n"
    if len(output.encode("ascii")) > 4096:
        p.error("manifest exceeds mobile size limit")
    if args.write:
        MANIFEST.write_text(output, encoding="ascii")
    elif not MANIFEST.is_file() or MANIFEST.read_text(encoding="ascii") != output:
        p.error("manifest mismatch; regenerate with --write")
    print(f"Verified {package['name']}@{version}: {manifest['count']} reviewed hashes")

if __name__ == "__main__":
    main()
