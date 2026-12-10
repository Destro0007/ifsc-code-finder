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
