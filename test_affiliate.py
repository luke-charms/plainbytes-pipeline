"""Run: python3 -m unittest test_affiliate"""
import json, os, tempfile, unittest
import youtube_upload as y

UPL = "===== TITLE =====\n1. T\n===== DESCRIPTION =====\nHello.\n{}===== SOURCES =====\nhttps://s.example\n"
GEAR = "===== GEAR =====\na\nb\nnope\n"


class Affiliate(unittest.TestCase):
    def desc(self, links, gear=GEAR):
        with tempfile.TemporaryDirectory() as d:
            y.LINKS_FILE = os.path.join(d, "l.json")
            if links is not None:
                with open(y.LINKS_FILE, "w") as f: f.write(links)
            p = os.path.join(d, "u.txt")
            with open(p, "w") as f: f.write(UPL.format(gear))
            return y.parse_upload_file(p)[1]

    def items(self, a, b=""):
        return json.dumps({"items": {"a": {"label": "A", "url": a}, "b": {"label": "B", "url": b}}})

    plain = "Hello.\n\nSources:\nhttps://s.example"

    def test_label_first_and_only_filled_links(self):
        d = self.desc(self.items("https://a.example"))
        self.assertTrue(d.startswith(y.AD_LABEL + "\n\nHello."))
        self.assertIn("A: https://a.example\n\nSources:", d)
        self.assertNotIn("B:", d)

    def test_unchanged_without_links(self):
        for links, gear in ((self.items(""), GEAR), (self.items("https://a.example"), ""), (self.items("http://a.example"), GEAR),
                            (None, GEAR), ("{broken", GEAR), ("[]", GEAR)):
            self.assertEqual(self.desc(links, gear), self.plain)


if __name__ == "__main__":
    unittest.main()
