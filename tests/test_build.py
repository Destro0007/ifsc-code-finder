import json, os, subprocess, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))

class BuildTest(unittest.TestCase):
    def test_builds_pages_index_and_sitemap(self):
        with tempfile.TemporaryDirectory() as out:
            subprocess.run([sys.executable, os.path.join(HERE, "..", "scripts", "build.py"),
                            os.path.join(HERE, "sample.csv"), out], check=True)
            for f in ("index.html", "404.html", "sitemap.xml", "sitemap-0.xml", "robots.txt"):
                self.assertTrue(os.path.exists(os.path.join(out, f)), f)
            idx = json.load(open(os.path.join(out, "idx", "AANB.json")))
            page = idx["AANB0000001"]
            self.assertTrue(os.path.exists(os.path.join(out, page)))
            self.assertIn("AANB0000001", open(os.path.join(out, page), encoding="utf-8").read())

if __name__ == "__main__":
    unittest.main()


class MoneySettingsTest(unittest.TestCase):
    def build(self, env):
        out = tempfile.mkdtemp()
        e = dict(os.environ, CONFIG_PATH=os.path.join(HERE, "no-config.json"), **env)
        subprocess.run([sys.executable, os.path.join(HERE, "..", "scripts", "build.py"),
                        os.path.join(HERE, "sample.csv"), out], check=True, env=e)
        return out, open(os.path.join(out, "index.html"), encoding="utf-8").read()

    def test_hidden_when_unset(self):
        out, home = self.build({"REFERRAL_URL": "", "UPI_ID": "", "AFFILIATE_HTML": ""})
        self.assertNotIn('class="offer"', home)
        self.assertNotIn('class="tip"', home)
        self.assertFalse(os.path.exists(os.path.join(out, "upi.svg")))

    def test_shown_when_set(self):
        out, home = self.build({"REFERRAL_URL": "https://ekaro.in/example", "UPI_ID": "test.user@okaxis"})
        self.assertIn('href="https://ekaro.in/example"', home)
        self.assertIn('rel="sponsored', home)
        self.assertIn("upi://pay?pa=test.user@okaxis", home)
        self.assertTrue(os.path.exists(os.path.join(out, "upi.svg")))

    def test_bad_values_ignored(self):
        out, home = self.build({"REFERRAL_URL": "javascript:alert(1)", "UPI_ID": "not a upi id"})
        self.assertNotIn("javascript:", home)
        self.assertNotIn('class="tip"', home)


class IndexNowTest(unittest.TestCase):
    def test_only_changed_urls(self):
        sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
        from indexnow import changed_urls
        self.assertEqual(changed_urls({"a": "1", "b": "2", "c": "3"}, {"a": "1", "b": "9"}), ["b", "c"])

    def test_manifest_and_verification(self):
        out = tempfile.mkdtemp()
        man = os.path.join(out, "m.json")
        env = dict(os.environ, CONFIG_PATH=os.path.join(HERE, "no-config.json"), INDEXNOW_KEY="abcdef0123456789",
                   GOOGLE_SITE_VERIFICATION='<meta name="google-site-verification" content="AbCdEf123456_-x" />')
        subprocess.run([sys.executable, os.path.join(HERE, "..", "scripts", "build.py"),
                        os.path.join(HERE, "sample.csv"), os.path.join(out, "site"), man], check=True, env=env)
        self.assertTrue(json.load(open(man)))
        self.assertEqual(open(os.path.join(out, "site", "abcdef0123456789.txt")).read(), "abcdef0123456789")
        home = open(os.path.join(out, "site", "index.html"), encoding="utf-8").read()
        self.assertIn('<meta name="google-site-verification" content="AbCdEf123456_-x">', home)


class RotationTest(unittest.TestCase):
    def test_pages_rotate_offers(self):
        cfg = os.path.join(tempfile.mkdtemp(), "c.json")
        json.dump({"REFERRALS": [{"url": f"https://ex.in/{i}", "text": "Offer"} for i in range(5)]}, open(cfg, "w"))
        out = tempfile.mkdtemp()
        subprocess.run([sys.executable, os.path.join(HERE, "..", "scripts", "build.py"),
                        os.path.join(HERE, "sample.csv"), out], check=True,
                       env=dict(os.environ, CONFIG_PATH=cfg, REFERRAL_URL=""))
        found = set()
        for root, _, files in os.walk(out):
            for f in files:
                if f.endswith(".html"):
                    t = open(os.path.join(root, f), encoding="utf-8").read()
                    found |= {i for i in range(5) if f'href="https://ex.in/{i}"' in t}
        self.assertGreaterEqual(len(found), 2)
