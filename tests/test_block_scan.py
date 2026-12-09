import hashlib
import sys
from pathlib import Path
import unittest
from datetime import datetime, timedelta, timezone

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import block_scan

def reply(author="user", body="[Verify wallet](https://wallet.example.test/path)"):
    return ["comment", dict(author=author, permlink="reply-1", parent_author="old-parent", body=body)]

class BlockScanTests(unittest.TestCase):
    def test_no_sampling_and_dedupe_refs_not_operations(self):
        def fetch(start, end):
            self.assertEqual((start, end), (8, 10))
            root = reply("root")
            root[1]["parent_author"] = ""
            return [[root], [], [reply(), reply(), reply("another")]]
        result=block_scan.scan_blocks(fetch, lambda *_: "", 7, 10, set(), workers=1)
        self.assertEqual((result["blocks"],result["root_writes"],result["reply_writes"]), (3,1,3))
        self.assertEqual((result["unique_replies"],result["candidates"][0]["occurrences"]), (2,2))
        self.assertEqual(result["last_scanned_block"],10)

    def test_incomplete_slice_never_produces_checkpoint(self):
        with self.assertRaisesRegex(ValueError,"incomplete"):
            block_scan.scan_blocks(lambda *_: [[],[]], lambda *_: "", 7, 10, set(), workers=1)

    def test_patch_fetches_current_content_and_outage_fails(self):
        op=reply(body="@@ -1 +1 @@\n-a\n+b\n")
        got=block_scan.scan_blocks(lambda *_: [[op]],lambda *_:reply()[1]["body"],7,8,set(),workers=1)
        self.assertEqual((got["patch_writes"],len(got["candidates"])), (1,1))
        def outage(*_):
            raise OSError("unavailable")
        with self.assertRaises(OSError):
            block_scan.scan_blocks(lambda *_: [[op]],outage,7,8,set(),workers=1)
 
    def test_deleted_patch_keeps_its_added_link_without_requesting_it(self):
        op=reply(body="@@ -1 +1 @@\n-a\n+Verify%20wallet%20https%3A%2F%2Fwallet.example.test%2Fpath\n")
        got=block_scan.scan_blocks(lambda *_: [[op]], lambda *_:None, 7,8,set(),workers=1)
        self.assertEqual(got["patch_current_unavailable"],1)
        self.assertEqual(got["candidates"][0]["sha256"],hashlib.sha256(b"https://wallet.example.test/path").hexdigest())

    def test_bootstrap_respects_timestamp_boundary(self):
        now=datetime(2026,12,9,15,0,tzinfo=timezone.utc)
        ts=lambda block: now-timedelta(seconds=3*(50000-block))
        self.assertEqual(block_scan.bootstrap(ts,50000),21200)

    def test_max_batch_bounds_and_end(self):
        self.assertEqual(block_scan.ranges(7,508),[(8,257),(258,507),(508,508)])
        self.assertEqual(block_scan.ranges(7,7),[])
        with self.assertRaises(ValueError):block_scan.ranges(8,7)
