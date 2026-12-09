import re
import unittest

from tests.helpers import ROOT


class StyleRules(unittest.TestCase):
    def setUp(self):
        self.css = (ROOT / "style.css").read_text(encoding="utf-8")
        self.js = (ROOT / "script.js").read_text(encoding="utf-8")

    def test_no_gradients_glass_or_gradient_text(self):
        for bad in ("linear-gradient", "radial-gradient", "conic-gradient", "background-clip: text", "backdrop-filter"):
            self.assertNotIn(bad, self.css)

    def test_no_infinite_animation(self):
        self.assertNotIn("infinite", self.css)

    def test_reduced_motion(self):
        self.assertIn("prefers-reduced-motion: reduce", self.css)

    def test_dark_mode_only_by_the_toggle(self):
        # light is always the default; dark comes from the menu toggle (data-theme="dark"), never the OS
        self.assertIn(':root[data-theme="dark"]', self.css)
        self.assertNotIn("prefers-color-scheme", self.css)
        self.assertIn("mp-theme", self.js)

    def test_palette(self):
        # blue cover, cloudy white paper, red buttons, each deep enough for white text (4.5:1); no green left
        for colour in ("#0072ce", "#fdfdfe", "#de230d"):
            self.assertIn(colour, self.css.lower())
        self.assertNotIn("0f4d3a", self.css.lower())

    def test_fade_hidden_only_with_js(self):
        for m in re.finditer(r"([^{}]*\.fade[^{}]*)\{([^}]*)\}", self.css):
            body = m.group(2).replace(" ", "")
            if "opacity:0" in body and "opacity:0." not in body:
                self.assertIn(".js", m.group(1))

    def test_no_typing_effect(self):
        self.assertNotIn("typeRole", self.js)

    def test_js_sets_js_class(self):
        self.assertIn("classList.add('js')", self.js)

    def test_link_hover_is_instant(self):
        # Links behave like the menu: no animated underline or colour fade.
        self.assertNotIn("text-decoration-thickness 150ms", self.css)
        self.assertNotIn("text-decoration-thickness: 2px", self.css)

    def test_standalone_links_underline_only_on_hover(self):
        for sel in (".section-head a", ".profile-links a", ".project h3 a"):
            self.assertRegex(self.css, re.escape(sel) + r"[^{]*\{[^}]*text-decoration: none")

    def test_faq_styles(self):
        # FAQ: a ruled list of questions that fold open, coloured only through the theme variables
        rules = re.findall(r"([^{}]*\.faq[^{}]*)\{([^}]*)\}", self.css)
        selectors = {" ".join(sel.split()) for sel, _ in rules}
        for sel in (".faq__item", ".faq__item summary", ".faq__answer"):
            self.assertIn(sel, selectors)
        for _, body in rules:
            self.assertIsNone(re.search(r"#[0-9a-fA-F]{3,6}\b", body))
        self.assertRegex(self.css, r"\.faq__item summary::-webkit-details-marker[^{]*\{[^}]*display: none")
        self.assertRegex(self.css, r"\.faq__item summary:focus-visible")
        # the +/− marker is decoration: alt text "" keeps screen readers from reading "plus" after each question
        self.assertRegex(self.css, r'\.faq__item summary::after \{[^}]*content: "\+" / "";')
        self.assertRegex(self.css, r'\.faq__item\[open\] summary::after \{[^}]*content: "\\2212" / "";')

    def test_services_styles(self):
        # Services: print-style cards, real-only reviews and a contact box, coloured only through theme variables
        rules = re.findall(r"([^{}]*\.(?:service|review|contact-cta|case-study)[^{}]*)\{([^}]*)\}", self.css)
        selectors = {" ".join(sel.split()) for sel, _ in rules}
        for sel in (".service", ".service h3", ".service__label", ".review", ".contact-cta"):
            self.assertIn(sel, selectors)
        for _, body in rules:
            self.assertIsNone(re.search(r"#[0-9a-fA-F]{3,6}\b", body))
        # one column on phones; the grid only widens from the 48rem breakpoint up
        grid = re.search(r"(?<![\w-])\.service-grid \{([^}]*)\}", self.css).group(1)
        self.assertNotIn("repeat(", grid)
        self.assertRegex(self.css, r"@media \(min-width: 48rem\) \{\s*\.service-grid \{[^}]*repeat\(")

    def test_lone_service_card_spans_the_row(self):
        self.assertRegex(self.css, r"\.service:only-child \{\s*grid-column: 1 / -1;")

    def test_gitignore_has_claude(self):
        self.assertIn(".claude/", (ROOT / ".gitignore").read_text())


if __name__ == "__main__":
    unittest.main()


class AdminTheme(unittest.TestCase):
    def test_admin_follows_the_chosen_theme(self):
        # the admin has no toggle of its own, so it loads script.js to apply the theme chosen on the site
        self.assertIn('src="/script.js', (ROOT / "admin" / "index.html").read_text(encoding="utf-8"))
