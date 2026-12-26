"""python -m unittest discover -s tools -p "test_*.py" """

import pathlib
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import URLError
from urllib.parse import parse_qs, urlsplit
import xml.dom.minidom

import profile_svg as p


class Downloads(unittest.TestCase):
    def nuget_responses(self, counts):
        index = {"resources": [{"@type": "SearchQueryService", "@id": "https://search.nuget.org/query"}]}

        def get_json(url):
            if url == "https://api.nuget.org/v3/index.json":
                return index
            self.assertEqual(urlsplit(url).netloc, "search.nuget.org")
            query = parse_qs(urlsplit(url).query)["q"][0].lower()
            count = counts.get(query)
            result = {"id": query.removeprefix("packageid:"), "owners": ["0xLaileb"]}
            if count is not None:
                result["totalDownloads"] = count
            return {"data": [result]}

        return get_json

    def test_nuget_totals_cover_both_packages(self):
        counts = {"packageid:winforms.fc_ui": 761, "packageid:laileb.inifile": 1074}
        with patch.object(p, "get_json", side_effect=self.nuget_responses(counts)):
            self.assertEqual(p.nuget_downloads(), 1835)

    def test_nuget_missing_count_does_not_publish_partial_total(self):
        counts = {"packageid:winforms.fc_ui": 0}
        with patch.object(p, "get_json", side_effect=self.nuget_responses(counts)):
            self.assertIsNone(p.nuget_downloads())

    def test_maya_counts_uploaded_zips_across_stable_releases(self):
        def asset(name, count):
            return {"name": name, "download_count": count, "state": "uploaded"}

        def release(name, assets, draft=False, prerelease=False):
            return {"tag_name": name, "assets": assets, "draft": draft, "prerelease": prerelease}

        releases = [
            release("1.2.1", [asset("latest.zip", 42), asset("SHA256SUMS.txt", 100)]),
            release("1.2.0", [asset("previous.zip", 17)]),
            release("1.3.0-beta", [asset("beta.zip", 50)], prerelease=True),
            release("unpublished", [asset("draft.zip", 99)], draft=True),
        ]
        with patch.object(p, "get_json", return_value=releases):
            self.assertEqual(p.maya_downloads(), 59)

    def test_download_api_failure_is_unavailable(self):
        for fetch in (p.nuget_downloads, p.maya_downloads):
            with self.subTest(fetch=fetch.__name__), patch.object(p, "get_json", side_effect=URLError("offline")):
                self.assertIsNone(fetch())

    def test_no_maya_releases_is_zero_downloads(self):
        with patch.object(p, "get_json", return_value=[]):
            self.assertEqual(p.maya_downloads(), 0)


class RecentRepos(unittest.TestCase):
    def test_public_metadata_is_separate_from_private_stats(self):
        self.assertNotIn("defaultBranchRef", p.QUERY)
        self.assertNotIn("latestRelease", p.QUERY)
        with patch.object(p, "get_json", side_effect=[{"default_branch": "master"}, {"tag_name": "2.1.1"}]):
            self.assertEqual(p.project_details("0xLaileb", "IniFile"), ("master", "2.1.1"))

    def test_public_branch_is_retained_when_release_api_fails(self):
        with patch.object(p, "get_json", side_effect=[{"default_branch": "trunk"}, URLError("offline")]):
            self.assertEqual(p.project_details("owner", "example"), ("trunk", ""))

    def test_stack_uses_public_active_projects_and_real_branch_names(self):
        repo = {
            "pushedAt": "2026-12-20T09:00:00Z",
            "isFork": False,
            "isPrivate": False,
            "isArchived": False,
            "stargazerCount": 13,
        }
        repos = [
            {**repo, "name": "IniFile"},
            {**repo, "name": "0XlaileB", "pushedAt": "2026-12-26T09:00:00Z"},
            {**repo, "name": "forked", "isFork": True},
            {**repo, "name": "private", "isPrivate": True},
            {**repo, "name": "archived", "isArchived": True},
            {**repo, "name": "unpushed", "pushedAt": None},
            {
                **repo,
                "name": "MayaX-Battery",
                "pushedAt": "2026-12-21T09:00:00Z",
            },
        ]

        with patch.object(p, "project_details", side_effect=[("trunk", ""), ("master", "v2.1.1")]) as details:
            stack = p.recent_repos(repos, "0xLaileb")
        self.assertEqual([call.args for call in details.call_args_list],
                         [("0xLaileb", "MayaX-Battery"), ("0xLaileb", "IniFile")])

        self.assertEqual([repo["name"] for repo in stack], ["MayaX-Battery", "IniFile"])
        self.assertEqual([repo["branch"] for repo in stack], ["trunk", "master"])
        self.assertEqual([repo["release"] for repo in stack], ["", "v2.1.1"])


class Cards(unittest.TestCase):
    def test_every_card_is_well_formed(self):
        data = p.demo()
        empty = {**data, "repos": [], "nuget": None, "maya": None}
        hostile = {
            **data,
            "repos": [{**data["repos"][0], "name": '</text><script>&"', "branch": "a&b", "release": "v&1"}],
        }
        for colors in p.THEMES.values():
            for mobile in (False, True):
                xml.dom.minidom.parseString(p.render_header(colors, mobile=mobile))
                for sample in (data, empty, hostile):
                    for render in (p.render_stats, p.render_activity):
                        doc = render(colors, sample, mobile=mobile)
                        xml.dom.minidom.parseString(doc)
                        self.assertNotIn("<script", doc)

    def test_both_layouts_render_counts_and_release_metadata(self):
        data = p.demo()
        data["nuget"], data["maya"] = 1234, None
        data["repos"][0].update(name="Example", branch="trunk", release="v1.2")
        for mobile in (False, True):
            stats = p.render_stats(p.THEMES["dark"], data, mobile)
            stack = p.render_activity(p.THEMES["dark"], data, mobile)
            self.assertIn(">1,234</text>", stats)
            self.assertIn(">—</text>", stats)
            self.assertIn(">Example!trunk</text>", stack)
            self.assertIn(">v1.2</text>", stack)

    def test_header_rows_are_complete(self):
        for row in p.ROWS:
            self.assertEqual(len(row), 16)

    def test_mobile_sources_depend_on_width_only(self):
        readme = pathlib.Path(__file__).resolve().parents[1] / "README.md"
        sources = [line for line in readme.read_text(encoding="utf-8").splitlines() if "-mobile" in line]
        self.assertEqual(len(sources), 3)
        for source in sources:
            self.assertIn("max-width", source)
            self.assertNotIn("prefers-color-scheme", source)
        self.assertEqual(p.render_header(p.MOBILE_COLORS, True),
                         (readme.parent / "assets/header-mobile.svg").read_text(encoding="utf-8"))

    def test_all_only_publishes_profile_cards(self):
        with tempfile.TemporaryDirectory() as out:
            with patch("sys.argv", ["profile_svg.py", "all", "--out", out, "--demo"]):
                p.main()
            self.assertEqual(
                {path.name for path in pathlib.Path(out).iterdir()},
                {
                    f"{card}-{theme}.svg"
                    for card in ("stats", "activity")
                    for theme in ("light", "dark", "mobile")
                },
            )
            for path in pathlib.Path(out).glob("*-mobile.svg"):
                mobile = path.read_text(encoding="utf-8")
                xml.dom.minidom.parseString(mobile)
                self.assertIn("@media(prefers-color-scheme:dark)", mobile)
                self.assertIn("var(--panel,", mobile)


if __name__ == "__main__":
    unittest.main()