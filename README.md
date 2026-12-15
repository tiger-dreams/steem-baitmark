# Baitmark

**English** · [한국어](docs/readme/ko.md) · [简体中文](docs/readme/zh-CN.md) · [Español](docs/readme/es.md) · [Русский](docs/readme/ru.md) · [日本語](docs/readme/ja.md)

[![Download on npm](https://img.shields.io/npm/v/steem-baitmark.svg)](https://www.npmjs.com/package/steem-baitmark) · [Report a false positive](https://github.com/tiger-dreams/steem-baitmark/issues/new)

Was a legitimate link blocked? Open a GitHub issue with its SHA-256 fingerprint, if available, and a brief explanation. Please don't post clickable suspect links, private keys, or personal data.

Baitmark maintains a versioned list of **reviewed, exact-URL SHA-256 fingerprints** for crypto phishing observed in public Steem comments. Steem is the source, not a restriction on the coins, wallets, or services targeted. This is not an official list from Steem, Steemit, or [PhishDestroy](https://github.com/phishdestroy/destroylist).

## Use the data

| File | Purpose |
| --- | --- |
| [comment-reviewed-url-sha256.txt](data/comment-reviewed-url-sha256.txt) | Sorted, confirmed fingerprints, one lowercase SHA-256 per line. |
| [reviews.json](data/reviews.json) | Fingerprint, review date, status, and reason code. Suspected and removed entries are not included in the confirmed list. |
| [manifest.json](data/manifest.json) | Package version, entry count, and dataset checksum. The checksum is not a signature. |
| [Coverage notes](docs/coverage.md) | Historical sampling scope and counts, not a live coverage dashboard. |

```sh
npm install steem-baitmark
```

The npm package ships the reviewed data and manifest, with README and package metadata. It has no scanner, candidate reports, executable code, or dependencies. A fingerprint matches **one exact normalized URL**, not its whole domain or any author. No match does not mean the link is safe.

To compare an HTTP(S) URL, lowercase the scheme and ASCII host, remove trailing dots from the host, remove the default port (80 for HTTP, 443 for HTTPS) and the fragment, and use `/` if there is no path. Preserve the encoded path and query exactly, including an empty query marker. Hash the normalized UTF-8 string with SHA-256 and compare the lowercase hex digest. Reject ambiguous URLs according to the [normalization tests](tests/test_catalog.py).

## Scan and review

The block scanner reads confirmed Steem blocks in order via the public SteemWorld SDS index and uses a fixed set of public Steem RPC endpoints for metadata and current comment text. It counts top-level post operations without scanning their bodies for phishing. Comment operations are analyzed at any reply depth, including writes to old threads and edits. For patch-form edits, it checks available added and context fragments and attempts to retrieve the current comment from Steem. Fragments may lack context or contain only part of a link. If the current body is unavailable or has since changed, that is not a reconstruction of the exact historical text. The scanner reads public chain data only and never opens or resolves URLs found in comments.

Requires Python 3.9+ and uses only the standard library.

```sh
python3 -m unittest discover -s tests
review_dir="$(mktemp -d)"
python3 tools/block_scan.py --out "$review_dir/first.json"
# For a later scan, replace BLOCK with last_scanned_block from a successful report.
python3 tools/block_scan.py --after BLOCK --out "$review_dir/next.json"
```

Without `--after`, the first run starts with the preceding 24 hours of confirmed blocks. `--through BLOCK` can cap the range at a confirmed block. A pass is bounded; after a successful report, resume from its `last_scanned_block` until caught up. Keep the report outside the repository and save the checkpoint only after processing a successful, contiguous report. If a block range fails, retry from the previous checkpoint rather than skipping it. The old `tools/catalog.py scan` command remains available for sampling recent feeds; it does not provide block coverage.

Candidates are **not verified phishing**. A fake airdrop, wallet or password prompt, or mismatch between link text and destination can warrant review. Shorteners, shared hosting, similar names, and account reputation are not proof. Confirm against reliable evidence before adding a fingerprint; mark false positives or retired entries as `removed`. Nothing is published or blocked automatically by a scan. Links without a supported URL form, unavailable content, and behavior behind a link are outside this scanner's reach.

## Maintain the package

After reviewing an entry, update `data/reviews.json`, regenerate the confirmed list, and verify the package:

```sh
python3 tools/catalog.py export
python3 tools/catalog.py export --check
python3 tools/npm_bundle.py --write
python3 -m unittest discover -s tests
npm pack --dry-run --ignore-scripts
```

Publish only when reviewed data changes: bump the package version before generating the manifest, merge the reviewed commit, then push its `npm-v<version>` tag. Manual execution of [the publishing workflow](.github/workflows/publish-npm.yml) only validates. The workflow uses [npm Trusted Publishing](https://docs.npmjs.com/trusted-publishers/) for `tiger-dreams/steem-baitmark` and `publish-npm.yml`, without a long-lived npm token. npm 0.1.1 was the one-time trusted publishing verification and has the same two reviewed entries as 0.1.0.

Baitmark's own scanner, documentation, and reviewed fingerprints are released under the [MIT License](LICENSE). The new license metadata will appear on npm with the next data release.

### Deferred reviews (0.2.0)

The signed package manifest optionally includes a separate `pending` array
with exact URL SHA-256 digests and UTC Unix-second expiries. These are advisory
only: never merge them into the blocklist. Add an entry to
`data/pending-reviews.json` only after second-pass review has explicitly
deferred a verdict. Include `sha256`, `status: "deferred"`, `reviewedAt`
and `expiresAt`; validity is capped at 30 days. Do not publish raw URLs,
comment text or unreviewed scanner candidates. An empty list is valid.
