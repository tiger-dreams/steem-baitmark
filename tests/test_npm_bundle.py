import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tarfile
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
DATA = "data/comment-reviewed-url-sha256.txt"
MANIFEST = "data/manifest.json"

@unittest.skipUnless(shutil.which("npm"), "npm required for package tests")
class PackTests(unittest.TestCase):
    def test_package_only_contains_the_reviewed_data_and_manifest(self):
        with tempfile.TemporaryDirectory() as out:
            result = subprocess.run(
                ["npm", "pack", "--ignore-scripts", "--json", "--pack-destination", out],
                cwd=ROOT, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            package = json.loads(result.stdout)[0]
            with tarfile.open(Path(out)/package["filename"]) as archive:
                self.assertEqual(set(archive.getnames()),
                                 {"package/package.json", "package/README.md", "package/LICENSE",
                                  "package/"+DATA, "package/"+MANIFEST})
                p = json.load(archive.extractfile("package/package.json"))
                data = archive.extractfile("package/"+DATA).read()
                m = json.load(archive.extractfile("package/"+MANIFEST))
                self.assertEqual(p["name"], "steem-baitmark")
                self.assertEqual(p["license"], "MIT")
                self.assertEqual(archive.extractfile("package/LICENSE").read(), (ROOT/"LICENSE").read_bytes())
                self.assertFalse(any(p.get(k) for k in
                                     ["dependencies", "optionalDependencies", "peerDependencies", "scripts", "bin"]))
                self.assertEqual(data, (ROOT/DATA).read_bytes())
                self.assertEqual(m["version"], p["version"])
                self.assertEqual(m["count"], len(data.splitlines()))
                self.assertEqual(m["sha256"], hashlib.sha256(data).hexdigest())

if __name__ == "__main__":
    unittest.main()
