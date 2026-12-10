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
        self.assertNotIn('class="ad"', home)
        self.assertNotIn('class="tip"', home)
        self.assertFalse(os.path.exists(os.path.join(out, "upi.svg")))

    def test_shown_when_set(self):
        out, home = self.build({"REFERRAL_URL": "https://ekaro.in/example", "UPI_ID": "test.user@okaxis"})
        self.assertIn('href="https://ekaro.in/example"', home)
        self.assertIn('rel="sponsored', home)
        self.assertIn("upi://pay?pa=test.user%40okaxis", home)
        self.assertTrue(os.path.exists(os.path.join(out, "upi.svg")))

    def test_bad_values_ignored(self):
        out, home = self.build({"REFERRAL_URL": "javascript:alert(1)", "UPI_ID": "not a upi id"})
        self.assertNotIn("javascript:", home)
        self.assertNotIn('class="tip"', home)
