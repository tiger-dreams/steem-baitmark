# Coverage and change history

## v0.2.0 · 2026-12-09

- The project is now Baitmark, at `tiger-dreams/steem-baitmark`. Steem remains the source of comments; the scanner now explicitly looks for crypto offers, wallet and recovery-phrase prompts, transaction/signature prompts, and suspicious links across assets, not just STEEM. These are candidate signals, not automatic blocks.
- Sample at 11:18 UTC: 151 unique recent root posts from the global and `kr` feeds, 55 threads with replies, and 96 distinct first-level replies. No feed or thread fetch failed. Both candidates matched the existing reviewed entries. There were no newly detected candidates in this sample; the exported bundle is unchanged.

## v0.1.0 · 2026-12-09

- Seeded with two previously reviewed exact Steem-comment destinations from Geul.it. Neither author names nor URLs are in the dataset.
- Read-only baseline at 11:14 UTC: up to 80 root posts from each of the global and `kr` latest feeds, 153 unique posts after deduplication. Fetched 55 threads with replies and examined 96 distinct top-level comments. No feed or thread fetch failed.
- Two distinct candidate fingerprints matched the existing reviewed set. No new candidate to review in this sample. This is a coverage statement, not a finding that other comments are safe.
