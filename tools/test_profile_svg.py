"""python -m unittest discover -s tools -p "test_*.py" """

import pathlib
import tempfile
import unittest
from unittest.mock import patch
import xml.dom.minidom

import profile_svg as p


class Cards(unittest.TestCase):
    def test_every_card_is_well_formed(self):
        data = p.demo()
        empty = {**data, "repos": []}
        hostile = {**data, "repos": [{**data["repos"][0], "name": '</text><script>&"'}]}
        for colors in p.THEMES.values():
            xml.dom.minidom.parseString(p.render_header(colors))
            for sample in (data, empty, hostile):
                for render in (p.render_stats, p.render_activity):
                    doc = render(colors, sample)
                    xml.dom.minidom.parseString(doc)
                    self.assertNotIn("<script", doc)

    def test_header_rows_are_complete(self):
        for row in p.ROWS:
            self.assertEqual(len(row), 16)

    def test_all_only_publishes_profile_cards(self):
        with tempfile.TemporaryDirectory() as out:
            with patch("sys.argv", ["profile_svg.py", "all", "--out", out, "--demo"]):
                p.main()
            self.assertEqual(
                {path.name for path in pathlib.Path(out).iterdir()},
                {f"{card}-{theme}.svg" for card in ("stats", "activity") for theme in ("light", "dark")},
            )


if __name__ == "__main__":
    unittest.main()