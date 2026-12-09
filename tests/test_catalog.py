import hashlib
import unittest
from tools.catalog import canonical, candidates, build, scan

class CatalogTests(unittest.TestCase):
    def test_canonical_preserves_encoded_path_and_query(self):
        self.assertEqual(canonical("HTTPS://eXaMpLe.test.:443/%2f?q=%2B#x"),
                         "https://example.test/%2f?q=%2B")
        self.assertEqual(canonical("http://example.test:80"), "http://example.test/")
        self.assertIsNone(canonical("javascript:alert(1)"))
        self.assertIsNone(canonical("https://user:pass@example.test/"))

    def test_candidates_are_exact_and_do_not_include_source_body_or_url(self):
        body = "A sample: [Claim reward](https://sample.test/check?token=x)."
        result = candidates(body, set())
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0][0], hashlib.sha256(b"https://sample.test/check?token=x").hexdigest())
        self.assertEqual(result[0][1], {"reward-or-account-prompt"})
        self.assertNotIn("sample.test", repr(result))
        self.assertFalse(candidates("[Claim reward](https://steemit.com/steem/@some/test)", set()))
        self.assertFalse(candidates("[Documentation](https://sample.test/)", set()))
        self.assertEqual(len(candidates("[https://steemit.com](https://sample.test/)", set())), 1)
        self.assertFalse(candidates("`[Claim reward](https://sample.test/check)`", set()))

    def test_crypto_candidates_do_not_require_steem_or_a_known_coin(self):
        for label, signal in [
            ("Connect your wallet", "wallet-or-secret-prompt"),
            ("Enter your recovery phrase", "wallet-or-secret-prompt"),
            ("Sign to confirm wallet ownership", "wallet-or-secret-prompt"),
            ("ETH giveaway", "crypto-offer"),
            ("SOL airdrop", "crypto-offer"),
            ("Claim 8 XYZ", "crypto-offer"),
            ("Send BTC to receive double", "crypto-offer"),
            ("지갑 연결", "wallet-or-secret-prompt"),
            ("복구 문구 입력", "wallet-or-secret-prompt"),
            ("솔라나 토큰 에어드롭", "crypto-offer"),
        ]:
            with self.subTest(label=label):
                hit = candidates(f"[{label}](https://sample.test/)", set())
                self.assertTrue(hit)
                self.assertIn(signal, hit[0][1])

    def test_generic_action_uses_nearby_crypto_context_only(self):
        with_context = "SOL airdrop. [Click here](https://sample.test/)"
        self.assertIn("crypto-offer", candidates(with_context, set())[0][1])
        separate = "SOL airdrop.\n\n[Click here](https://sample.test/)"
        self.assertFalse(candidates(separate, set()))
        for label in ("BTC price chart", "Ethereum reference", "How to connect a wallet",
                      "Never share your seed phrase", "Claim 10 points"):
            with self.subTest(label=label):
                self.assertFalse(candidates(f"[{label}](https://sample.test/)", set()))

    def test_wallet_brand_label_inherits_previous_security_prompt(self):
        text = ("Important security alert: your account may be compromised. "
                "Change your password now.\n[Steem Wallet](https://wallet.example.test/update)")
        result = candidates(text, set())
        self.assertEqual(len(result), 1)
        self.assertIn("security-password-prompt", result[0][1])
        actual_order = ("Important security alert. An account may be compromised. "
                        "[Steem Wallet](https://wallet.example.test/update). "
                        "Please change your password now.")
        self.assertIn("security-password-prompt", candidates(actual_order, set())[0][1])
        self.assertFalse(candidates("Security alert: change your password. [Wallet](https://steemit.com/)", set()))
        self.assertFalse(candidates("Security alert: change your password.\n\n[Guide](https://docs.example.test/)", set()))
        self.assertFalse(candidates("> Security alert: change your password.\n[Guide](https://docs.example.test/)", set()))
        self.assertFalse(candidates("[Primer](https://docs.example.test/) on why you should not reset a password from links", set()))

    def test_bare_links_and_wrappers_are_collected_once(self):
        key = "https://sample.test/a%60?q=x"
        expected = hashlib.sha256(key.encode()).hexdigest()
        result = candidates("Claim a reward. (" + key + ").", set())
        self.assertEqual(result, [(expected, {"reward-or-account-prompt"})])
        mixed = "[Claim reward](" + key + ") and <" + key + ">."
        self.assertEqual([digest for digest, _ in candidates(mixed, set())], [expected])
        for body in (f"Claim reward. ![Claim reward]({key})",
                     f'Claim reward. <img src="{key}">',
                     f'Claim reward. <script>url="{key}"</script>',
                     f"Claim reward. " + chr(96) + key + chr(96)):
            self.assertFalse(candidates(body, set()))

    def test_shorteners_and_lookalikes_are_candidate_signals_not_blocklist_entries(self):
        self.assertEqual(candidates("[Reference](https://bit.ly/exampleOnly)", set())[0][1], {"shortened-link"})
        self.assertFalse(candidates("[About Bitly](https://bit.ly/)", set()))
        self.assertFalse(candidates("[My portfolio](https://drawing.pages.dev/)", set()))
        self.assertFalse(candidates("[Community](https://notes.example.xyz/)", set()))
        for host in ("steemit-wallet.test", "sreemit.pages.dev"):
            with self.subTest(host=host):
                hit = candidates(f"[Wallet](https://{host}/)", set())
                self.assertIn("steemit-lookalike", hit[0][1])
        self.assertIn("shared-or-generic-host",
                      candidates("[Wallet](https://sreemit.pages.dev/)", set())[0][1])

    def test_claim_and_official_footer_are_context_signals(self):
        key = "https://cutt.ly/exampleOnly"
        s = ("Balance: 0.000 STEEM.\n\nClaim your reward below.\n"
             f"[Steem activity]({key})\n\n©Steemit™ 2026")
        hit = candidates(s, set())[0][1]
        self.assertTrue({"reward-or-account-prompt","balance-and-brand-claim","shortened-link"} <= hit)
        self.assertFalse(candidates(f"Balance: 0.000 STEEM. [Chart](https://charts.example.test/)", set()))
        self.assertFalse(candidates("©Steemit™ 2026 [Steemit](https://steemit.com/)", set()))

    def test_export_never_ships_suspected_or_removed_rows(self):
        rows = [dict(sha256=c*64, status=status, reviewed_on="2026-12-09", reason="incident-review")
                for c,status in [("a","suspected"),("b","confirmed"),("c","removed")]]
        self.assertEqual(build({"schema":1,"entries":rows}), "b"*64+"\n")
        with self.assertRaises(ValueError):
            build({"schema":1,"entries":rows+[rows[1]]})

    def test_scan_deduplicates_roots_and_counts_failed_threads(self):
        root={"author":"alice","permlink":"one","children":1}
        bad={"author":"alice","permlink":"two","children":1}
        calls=[]
        def call(method, params):
            calls.append((method,params))
            if method.endswith("get_discussions_by_created"):
                return [root,bad] if not params[0]["tag"] else [root]
            if params[1]=="two":
                raise ValueError("unavailable")
            return [{"author":"bob","permlink":"reply","body":"[Claim bonus](https://sample.test/)"}]
        report=scan(call, ["","kr"], 10, set())
        self.assertEqual((report["root_posts"],report["replied_threads_checked"],report["failed_threads"],report["comments"],len(report["candidates"])),(2,1,1,1,1))
        self.assertEqual(len(calls), 4)

if __name__ == "__main__":
    unittest.main()
