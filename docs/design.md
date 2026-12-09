# First public dataset release

1. Sample recent public Steem root posts and their direct replies without fetching linked destinations. Keep candidate results local and record sample coverage and failures.
2. Keep manually reviewed exact-URL fingerprints in a versioned JSON registry. Export only confirmed active records to the app-compatible digest file. Candidate scores never write the registry.
3. Verify with unit tests, a sample run, and a source comparison against Geul.it’s two already-reviewed digests. Publish the standalone repository and an initial version tag; do not change or release the app.
