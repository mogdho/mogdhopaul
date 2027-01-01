import copy
import re
import unittest

from scripts.content import LINK, ContentError, inline, load_content, render_article, render_text, validate, word_count
from tests.helpers import ROOT


class Inline(unittest.TestCase):
    def test_link(self):
        self.assertEqual(inline("my [photos page](/photos/)."), 'my <a href="/photos/">photos page</a>.')

    def test_html_escaped(self):
        self.assertEqual(inline("<b>hi</b> & co"), "&lt;b&gt;hi&lt;/b&gt; &amp; co")

    def test_bad_scheme_left_as_text(self):
        self.assertEqual(inline("[x](javascript:alert(1))"), "[x](javascript:alert(1))")

    def test_quote_in_url_escaped(self):
        self.assertNotIn('"onmouseover', inline('[x](https://a.b/"onmouseover=1)'))

    def test_mailto(self):
        self.assertIn('href="mailto:a@b.c"', inline("[mail](mailto:a@b.c)"))


class RenderText(unittest.TestCase):
    def test_paragraphs(self):
        self.assertEqual(render_text("One.\n\nTwo\nlines."), "<p>One.</p>\n<p>Two\nlines.</p>")

    def test_empty(self):
        self.assertEqual(render_text("  "), "")


class RenderArticle(unittest.TestCase):
    def test_blocks(self):
        out = render_article("Intro **bold** and `Num Lock`.\n\n## Why it happens\n\n- one\n- two\n\n"
                             "1. first\n2. second")
        self.assertIn("<p>Intro <strong>bold</strong> and <kbd>Num Lock</kbd>.</p>", out)
        self.assertIn('<h2 id="why-it-happens">Why it happens</h2>', out)
        self.assertIn("<ul>\n<li>one</li>\n<li>two</li>\n</ul>", out)
        self.assertIn("<ol>\n<li>first</li>\n<li>second</li>\n</ol>", out)

    def test_escapes_and_links(self):
        out = render_article("<script>x</script> [tool](/nn-tab/) [bad](javascript:x)")
        self.assertIn("&lt;script&gt;", out)
        self.assertIn('<a href="/nn-tab/">tool</a>', out)
        self.assertNotIn('href="javascript', out)


class FaqValidate(unittest.TestCase):
    def setUp(self):
        self.c = copy.deepcopy(load_content(ROOT))
        self.c["faq"] = {"about": [{"q": "Who is he?", "a": "A developer."}], "tools": {}}

    def assertRejects(self, pattern):
        with self.assertRaisesRegex(ContentError, pattern):
            validate(self.c)

    def test_faq_loaded(self):
        faq = load_content(ROOT)["faq"]
        self.assertIn("about", faq)
        self.assertIn("tools", faq)

    def test_faq_entry_needs_q_and_a(self):
        self.c["faq"]["about"] = [{"q": "Hi?"}]
        self.assertRejects(r"faq\.about\[0\]\.a")

    def test_faq_text_rules(self):
        self.c["faq"]["about"][0]["a"] = "A <b>bold</b> answer."
        self.assertRejects(r"faq\.about\[0\]\.a: HTML")

    def test_faq_answer_word_limit(self):
        self.c["faq"]["about"][0]["a"] = " ".join(["word"] * 80)
        validate(self.c)
        self.c["faq"]["about"][0]["a"] = " ".join(["word"] * 81)
        self.assertRejects("80 words")

    def test_faq_duplicate_question(self):
        self.c["faq"]["tools"]["nn-tab"] = [{"q": "Is it free?", "a": "Yes."}, {"q": "is it FREE?", "a": "Yes."}]
        self.assertRejects(r"faq\.tools\.nn-tab\[1\]\.q: .*twice")

    def test_faq_tools_must_be_lists(self):
        self.c["faq"]["tools"]["nn-tab"] = "x"
        self.assertRejects(r"faq\.tools\.nn-tab")

    def test_faq_missing(self):
        del self.c["faq"]
        self.assertRejects("faq")


def a_service(sid="ai-seo"):
    return {"id": sid, "name": "AI SEO", "short": "Get mentioned by AI assistants.", "problem": "A problem.",
            "work": "What I do.", "result": "What you get."}


class ServicesValidate(unittest.TestCase):
    def setUp(self):
        self.c = copy.deepcopy(load_content(ROOT))
        self.c["services"] = {
            "badges": ["AEO focus"],
            "intro": {"heading": "What I do", "text": "I help."},
            "shift": {"heading": "Search has changed", "text": "People ask AI now."},
            "groups": [{"id": "ai-search", "heading": "AI answers", "summary": "Why it matters.",
                        "services": [a_service()]}],
            "steps": [{"title": "Free audit", "text": "A."}, {"title": "Plan", "text": "B."},
                      {"title": "Fixes", "text": "C."}],
            "case_study": {"heading": "This site", "text": "Text.", "points": ["One point."]},
            "audit": {"heading": "Get a free SEO audit", "lead": "Tell me your website.", "points": ["One."]},
            "reviews": [], "faq": []}
        self.s = self.c["services"]

    def assertRejects(self, pattern):
        with self.assertRaisesRegex(ContentError, pattern):
            validate(self.c)

    def test_services_loaded(self):
        services = load_content(ROOT)["services"]
        self.assertIn("groups", services)
        self.assertIn("reviews", services)

    def test_sample_setup_is_valid(self):
        validate(self.c)

    def test_intro_and_group_summary_needed(self):
        del self.s["groups"][0]["summary"]
        self.assertRejects(r"services\.groups\[0\]\.summary")
        del self.s["intro"]
        self.assertRejects(r"services\.intro")

    def test_service_needs_short(self):
        del self.s["groups"][0]["services"][0]["short"]
        self.assertRejects(r"services\.groups\[0\]\.services\[0\]\.short")

    def test_three_steps(self):
        self.s["steps"].pop()
        self.assertRejects(r"services\.steps: .*3")

    def test_case_study_points_list(self):
        self.s["case_study"]["points"] = "x"
        self.assertRejects(r"services\.case_study\.points")

    def test_audit_points_list(self):
        self.s["audit"]["points"] = "x"
        self.assertRejects(r"services\.audit\.points")

    def test_service_needs_result(self):
        del self.s["groups"][0]["services"][0]["result"]
        self.assertRejects(r"services\.groups\[0\]\.services\[0\]\.result")

    def test_duplicate_id(self):
        self.s["groups"].append({"id": "speed", "heading": "Speed", "summary": "Fast.", "services": [a_service()]})
        self.assertRejects("twice")

    def test_id_cannot_take_a_page_id(self):
        # "audit" would steal the jump target of both "Get a free audit" buttons
        self.s["groups"][0]["services"][0]["id"] = "audit"
        self.assertRejects("used by the page")
        self.s["groups"][0]["services"][0]["id"] = "ai-seo"
        self.s["groups"][0]["id"] = "faq"          # its heading would get the id faq-title
        self.assertRejects("used by the page")

    def test_id_must_be_slug(self):
        self.s["groups"][0]["services"][0]["id"] = "Chat GPT"
        self.assertRejects(r"services\.groups\[0\]\.services\[0\]\.id")

    def test_sample_review_refused(self):
        review = {"name": "Client name", "field": "Shop", "project": "Audit", "quote": "Great."}
        self.s["reviews"] = [review]
        self.assertRejects("sample")
        review.update(name="Real Person", quote="Lorem ipsum dolor.")
        self.assertRejects("sample")

    def test_real_review_mentioning_sample_accepted(self):
        self.s["reviews"] = [{"name": "Real Person", "field": "Shop", "project": "Audit",
                              "quote": "He sent me a sample report before we started."}]
        validate(self.c)

    def test_sample_name_refused(self):
        self.s["reviews"] = [{"name": "Sample Client", "field": "Shop", "project": "Audit", "quote": "Great."}]
        self.assertRejects("sample")

    def test_review_source_must_be_safe_link(self):
        self.s["reviews"] = [{"name": "Real Person", "field": "Shop", "project": "Audit", "quote": "Great.",
                              "source": "javascript:x"}]
        self.assertRejects(r"services\.reviews\[0\]\.source")

    def test_html_refused(self):
        self.s["shift"]["text"] = "A <b>lead</b>."
        self.assertRejects(r"services\.shift\.text: HTML")


class ServicesContent(unittest.TestCase):
    """The live Services copy: AEO/GEO first, honest, and each AI card saying something of its own."""
    GROUPS = {"ai-search": ["ai-seo", "google-ai-overviews", "chatgpt-seo", "gemini-seo", "copilot-seo"],
              "site-health": ["website-audit", "technical-seo"],
              "speed": ["page-speed", "core-web-vitals"],
              "pages": ["keyword-research", "on-page-seo"],
              "links": ["link-building"]}

    def setUp(self):
        self.s = load_content(ROOT)["services"]
        self.cards = [c for g in self.s["groups"] for c in g["services"]]

    def all_text(self):
        parts = [*self.s["badges"], *self.s["intro"].values(), *(g["summary"] for g in self.s["groups"]),
                 self.s["shift"]["heading"], self.s["shift"]["text"],
                 self.s["case_study"]["heading"], self.s["case_study"]["text"], *self.s["case_study"]["points"],
                 self.s["audit"]["heading"], self.s["audit"]["lead"], *self.s["audit"]["points"]]
        parts += [x for step in self.s["steps"] for x in (step["title"], step["text"])]
        for g in self.s["groups"]:
            parts += [g["heading"]]
        for c in self.cards:
            parts += [c["name"], c["short"], c["problem"], c["work"], c["result"]]
        for f in self.s["faq"]:
            parts += [f["q"], f["a"]]
        return parts

    def test_groups_and_services_in_order(self):
        self.assertEqual({g["id"]: [c["id"] for c in g["services"]] for g in self.s["groups"]}, self.GROUPS)
        self.assertEqual([g["id"] for g in self.s["groups"]], list(self.GROUPS))

    def test_no_reviews_until_real_ones(self):
        self.assertEqual(self.s["reviews"], [])

    def test_card_length(self):
        for c in self.cards:
            n = word_count(" ".join((c["problem"], c["work"], c["result"])))
            self.assertTrue(45 <= n <= 110, f"{c['id']}: {n} words")

    def test_ai_cards_do_not_repeat_each_other(self):
        seen = {}
        for c in self.s["groups"][0]["services"]:
            for part in ("problem", "work", "result"):
                for sentence in re.split(r"(?<=[.!?])\s+", c[part]):
                    key = sentence.strip().lower()
                    if key:
                        self.assertNotIn(key, seen, f"{c['id']} repeats {seen.get(key)}: {sentence}")
                        seen[key] = c["id"]

    def test_no_puffery(self):
        headings = [g["heading"] for g in self.s["groups"]] + [c["name"] for c in self.cards]
        for h in headings:
            self.assertNotIn("expert", h.lower(), h)
        for text in self.all_text():
            self.assertNotIn("guarantee", text.lower().replace("guaranteed?", ""), text)
            self.assertNotIn("#1", text)

    def test_no_placeholder_left(self):
        for text in self.all_text():
            self.assertNotIn("placeholder", text.lower(), text)

    def test_aeo_and_geo_explained(self):
        faq = " ".join(f["q"] + " " + f["a"] for f in self.s["faq"])
        self.assertIn("AEO", faq)
        self.assertIn("GEO", faq)

    def test_short_lines_are_short(self):
        for c in self.cards:
            self.assertTrue(4 <= word_count(c["short"]) <= 14, f"{c['id']}: {c['short']}")

    def test_case_study_points_stay_true(self):
        # only tool pages, About and Services carry questions, so "every page" would overclaim
        first = self.s["case_study"]["points"][0]
        self.assertIn("every tool page", first)

    def test_three_badges_four_points(self):
        self.assertEqual(len(self.s["badges"]), 3)
        self.assertEqual(len(self.s["case_study"]["points"]), 4)
        self.assertEqual(len(self.s["audit"]["points"]), 3)

    def test_faq_size(self):
        self.assertTrue(4 <= len(self.s["faq"]) <= 6)

    def card(self, sid):
        return next(c for c in self.cards if c["id"] == sid)

    def test_ai_overviews_claims_no_special_markup(self):
        # Google: AI Overviews need no special markup; FAQ rich results are limited to gov/health sites
        self.assertNotIn("markup", " ".join(self.card("google-ai-overviews").values()).lower())

    def test_no_outcome_promises_on_cards(self):
        self.assertNotIn("Passing scores", self.card("core-web-vitals")["result"])
        self.assertNotIn("wherever", self.card("gemini-seo")["result"])

    def test_gemini_business_profile_only_for_local(self):
        self.assertIn("if you serve customers locally", self.card("gemini-seo")["work"])

    def test_chatgpt_names_its_crawler(self):
        self.assertIn("OAI-SearchBot", self.card("chatgpt-seo")["work"])

    def test_case_study_does_not_count_a_client(self):
        self.assertNotIn("first client", self.s["case_study"]["text"])


class AboutFaq(unittest.TestCase):
    """The questions about Mogdho Paul: written in the third person so search and AI tools can quote them."""
    def setUp(self):
        self.about = load_content(ROOT)["faq"]["about"]

    def test_about_faq_size(self):
        self.assertTrue(6 <= len(self.about) <= 8, len(self.about))

    def test_about_faq_first_answer(self):
        first = self.about[0]
        self.assertEqual(first["q"], "Who is Mogdho Paul?")
        sentence = first["a"].split(". ")[0]
        self.assertTrue(sentence.startswith("Mogdho Paul is"), sentence)
        self.assertIn("Bangladesh", sentence)

    def test_about_faq_uses_tool_page_names(self):
        built = next(i["a"] for i in self.about if i["q"] == "What has Mogdho Paul built?")
        self.assertIsNone(re.search(r"How Many Time\b", built), "the app is called How Many Times")
        self.assertIn("(/currency-converter/)", built)

    def test_about_faq_third_person(self):
        for item in self.about:
            words = LINK.sub(r"\1", item["a"])  # only the words people read, not link addresses like wa.me
            self.assertIsNone(re.search(r"\bI\b|\bI'm\b|\b[Mm]y\b|\b[Mm]e\b", words), item["q"])


class Validate(unittest.TestCase):
    def setUp(self):
        self.c = copy.deepcopy(load_content(ROOT))

    def assertRejects(self, field):
        with self.assertRaisesRegex(ContentError, field):
            validate(self.c)

    def test_repo_content_valid(self):
        validate(self.c)

    def test_banned_spelling(self):
        self.c["site"]["home"]["text"] = "Mogdha says hi"
        self.assertRejects(r"site\.home\.text")

    def test_bengali(self):
        self.c["site"]["about"]["sections"][0]["text"] = "প্যারিস"
        self.assertRejects(r"site\.about\.sections\[0\]\.text")

    def test_identity_must_name_owner(self):
        self.c["site"]["identity"] = "A developer from Bangladesh who builds small web tools."
        self.assertRejects(r"site\.identity")

    def test_identity_no_video_role(self):
        self.c["site"]["identity"] = "Mogdho Paul is a video editor from Bangladesh."
        self.assertRejects(r"site\.identity")

    def test_emoji_rejected(self):
        self.c["site"]["home"]["lead"] = "Hello \U0001F600"
        self.assertRejects(r"site\.home\.lead")

    def test_ai_assisted_rejected(self):
        self.c["projects"][0]["description"] = "An AI-Assisted tool."
        self.assertRejects(r"projects\[0\]\.description")

    def test_typed_html_rejected(self):
        self.c["site"]["about"]["lead"] = "I am <b>bold</b>."
        self.assertRejects(r"site\.about\.lead")

    def test_less_than_sign_allowed(self):
        self.c["site"]["about"]["lead"] = "Pages load in < 1 second, 3<4."
        validate(self.c)

    def test_featured_must_be_three(self):
        for p in self.c["projects"]:
            p["featured"] = False
        self.c["projects"][0]["featured"] = True
        self.c["projects"][1]["featured"] = True
        self.assertRejects("featured")

    def test_bad_profile_url(self):
        self.c["site"]["profiles"][0]["url"] = "ftp://x"
        self.assertRejects(r"site\.profiles\[0\]\.url")

    def test_bad_photo_date(self):
        self.c["photos"] = [{"id": "a", "place": None, "date": "14/05/2025", "src": "/photos/img/a-1200.webp",
                             "thumb": "/photos/img/a-600.webp", "width": 1200, "height": 900}]
        self.assertRejects(r"photos\[0\]\.date")

    def test_photo_paths_inside_img(self):
        self.c["photos"] = [{"id": "a", "place": None, "date": "2025-05-14", "src": "/photos/img/../../x.webp",
                             "thumb": "/photos/img/a-600.webp", "width": 1200, "height": 900}]
        self.assertRejects(r"photos\[0\]\.src")

    def test_skills_checked_like_text(self):
        self.c["site"]["skills"]["tools"] = [{"name": "Premiere Pro", "icon": None}, {"name": "<b>x</b>", "icon": None}]
        self.assertRejects(r"site\.skills\.tools\[1\]\.name")

    def test_skills_must_be_lists(self):
        self.c["site"]["skills"]["stack"] = "JavaScript, Python"
        self.assertRejects(r"site\.skills\.stack")

    def test_skill_needs_name_and_icon(self):
        self.c["site"]["skills"]["stack"] = ["JavaScript"]
        self.assertRejects(r"site\.skills\.stack\[0\]")

    def test_skill_icon_id_shape(self):
        for bad in ("python", "../x:y", "a:b/c", "A:b"):
            self.c["site"]["skills"]["stack"] = [{"name": "X", "icon": bad}]
            self.assertRejects(r"site\.skills\.stack\[0\]\.icon")

    def _photo(self, **extra):
        return {"id": "a", "place": None, "date": "2025-05-14", "src": "/photos/img/a-1200.webp",
                "thumb": "/photos/img/a-600.webp", "width": 1200, "height": 900, **extra}

    def test_photo_focus_accepted(self):
        self.c["photos"] = [self._photo(focus={"x": 0, "y": 100})]
        validate(self.c)

    def test_photo_focus_out_of_range(self):
        for bad in ({"x": 101, "y": 50}, {"x": "50", "y": 50}, {"x": 50}, {"x": 50, "y": 50, "z": 1}, "50% 50%"):
            self.c["photos"] = [self._photo(focus=bad)]
            self.assertRejects(r"photos\[0\]\.focus")

    def test_missing_field(self):
        del self.c["projects"][0]["url"]
        self.assertRejects(r"projects\[0\]\.url")

    def test_project_name_not_banned(self):
        self.c["projects"][2]["name"] = "Mugdho tool"
        self.assertRejects(r"projects\[2\]\.name")

    def test_identity_fits_google_description(self):
        self.c["site"]["identity"] = "Mogdho Paul " + "builds things. " * 12
        self.assertRejects(r"site\.identity.*160")

    def test_bad_group(self):
        self.c["projects"][2]["group"] = "linux"
        self.assertRejects(r"projects\[2\]\.group")


if __name__ == "__main__":
    unittest.main()
