# Coverage and change history

## Scanner v0.3.0 · 2026-12-09

- Added bare HTTP(S) destinations, lookalike or shortened destination signals, security warnings paired with password-change prompts, and a bounded balance/brand-footer check. Ignore code blocks, quoted lines, and image URLs when collecting visible links. Shorteners and shared hosting are signals, not domain block rules.
- Both previously reviewed comment URLs were detected from the public Steem source without preloading their fingerprints: security/password plus brand lookalike for one, and reward/shortener plus a balance and brand footer for the other. No link destination was opened.
- Latest sample at 12:46 UTC: 148 deduplicated root posts, 55 threads with replies, 102 first-level replies, no feed or thread failures. Five candidate fingerprints: two previously reviewed and three name-similarity candidates without enough evidence to confirm. No change to the two approved npm fingerprints.

## v0.2.0 · 2026-12-09

- The project is now Baitmark, at `tiger-dreams/steem-baitmark`. Steem remains the source of comments; the scanner now explicitly looks for crypto offers, wallet and recovery-phrase prompts, transaction/signature prompts, and suspicious links across assets, not just STEEM. These are candidate signals, not automatic blocks.
- Sample at 11:18 UTC: 151 unique recent root posts from the global and `kr` feeds, 55 threads with replies, and 96 distinct first-level replies. No feed or thread fetch failed. Both candidates matched the existing reviewed entries. There were no newly detected candidates in this sample; the exported bundle is unchanged.

## v0.1.0 · 2026-12-09

- Seeded with two previously reviewed exact Steem-comment destinations from Geul.it. Neither author names nor URLs are in the dataset.
- Read-only baseline at 11:14 UTC: up to 80 root posts from each of the global and `kr` latest feeds, 153 unique posts after deduplication. Fetched 55 threads with replies and examined 96 distinct top-level comments. No feed or thread fetch failed.
- Two distinct candidate fingerprints matched the existing reviewed set. No new candidate to review in this sample. This is a coverage statement, not a finding that other comments are safe.
