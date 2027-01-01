"""Checks pinned to today's wording, run on this PC only.

On GitHub these are skipped, so the owner can change the email, delete a project or rewrite
the About page in the admin without publishing failing. Run locally before big edits to see
what the SEO groundwork relied on.
"""
import os
import unittest

from scripts.build_site import project_href
from tests.helpers import PAGES, parse


@unittest.skipIf(os.environ.get("GITHUB_ACTIONS"), "content snapshot: local only")
class ContentSnapshot(unittest.TestCase):
    def test_about_story_facts(self):
        p = parse(PAGES["about"])
        t = p.text.lower()
        for s in ("Brahmanbaria", "Dhaka", "Bangladesh", "Tagore", "Morse code", "SEO", "video editing"):
            self.assertIn(s.lower(), t)
        self.assertGreaterEqual(len(p.text.split()), 500)

    def test_about_no_sensitive(self):
        t = parse(PAGES["about"]).text.lower()
        for s in ("blood group", "religion", "marital", "mental health", "hindu"):
            self.assertNotIn(s, t)

    def test_video_showcase_linked(self):
        self.assertIn("https://video-showcase.mogdhopaul.com/", parse(PAGES["home"]).hrefs)

    def test_home_and_services_text_link_to_projects(self):
        for key in ("home", "services"):
            main = PAGES[key].read_text(encoding="utf-8").split("<main", 1)[1]
            self.assertIn('<a href="/projects/">projects page</a>', main, key)

    def test_home_about_and_projects_text_link_to_services(self):
        for key in ("home", "about", "projects"):
            main = PAGES[key].read_text(encoding="utf-8").split("<main", 1)[1].split("</main>", 1)[0]
            self.assertIn('href="/services/', main, key)

    def test_known_projects_listed(self):
        p = parse(PAGES["projects"])
        for name in ("Copilot2Gemini", "NN-tab", "leaflet", "video-showcase-paul"):
            self.assertIn(name, p.text)
            self.assertIn(project_href({"url": f"https://github.com/mogdho/{name}"}), p.hrefs)


if __name__ == "__main__":
    unittest.main()
