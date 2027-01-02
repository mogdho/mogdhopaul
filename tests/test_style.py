import re
import unittest

from tests.helpers import ROOT


class StyleRules(unittest.TestCase):
    def setUp(self):
        self.css = (ROOT / "style.css").read_text(encoding="utf-8")
        self.js = (ROOT / "script.js").read_text(encoding="utf-8")

    def test_no_gradients_and_glass_only_in_the_phone_bar(self):
        for bad in ("linear-gradient", "radial-gradient", "conic-gradient", "background-clip: text"):
            self.assertNotIn(bad, self.css)
        # one piece of frosted glass: the bar that stays at the top on phones
        glass = [line for line in self.css.splitlines() if "backdrop-filter" in line]
        self.assertEqual(len(glass), 1)
        self.assertIn(".site-header.is-stuck", glass[0])

    def test_only_the_skill_logos_and_the_swipe_hint_move_without_end(self):
        # and only for readers who have not asked for less motion
        loops = [line.strip() for line in self.css.splitlines() if "infinite" in line]
        self.assertEqual([line.split(" {")[0] for line in loops], [".live *", ".skills .skill__icon",
                                                                 "html.js .carousel:not(.is-used) .carousel__arrow"])
        calm = self.css.index("@media (prefers-reduced-motion: no-preference)")
        self.assertLess(calm, self.css.index(loops[0]))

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
        # Services v2: short tiles, the "search has changed" panes, steps, check marks and the audit form,
        # coloured only through theme variables
        rules = re.findall(r"([^{}]*\.(?:service|review|case-study|shift|pane|checks|audit|badges)[^{}]*)"
                           r"\{([^}]*)\}", self.css)
        selectors = {" ".join(sel.split()) for sel, _ in rules}
        for sel in (".service", ".service h3", ".service__label", ".service__short", ".service-group--lead .service-grid",
                    ".shift__panes", ".pane", ".service-steps", ".checks", ".audit", ".audit__form input, .audit__form textarea", ".badges",
                    ".review"):
            self.assertIn(sel, selectors)
        for _, body in rules:
            self.assertIsNone(re.search(r"#[0-9a-fA-F]{3,6}\b", body))
        self.assertNotIn("#ai-search", self.css)  # style by class, not by a content id
        self.assertNotIn(".contact-cta", self.css)  # v1 contact box is gone
        # one column on phones; grids only widen from the 48rem breakpoint up
        grid = re.search(r"(?<![\w-])\.service-grid \{([^}]*)\}", self.css).group(1)
        self.assertNotIn("repeat(", grid)
        wide = re.search(r"@media \(min-width: 48rem\) \{\s*\.service-grid \{.*?\n\}", self.css, re.S).group(0)
        for sel in (".shift__panes", ".service-steps", ".audit", ".service-group--lead .service-grid"):
            self.assertIn(sel, wide)

    def test_audit_fields_visible_and_colours_fall_back(self):
        # field borders strong enough to see (3:1), not the faint rule colour
        fields = re.search(r"\.audit__form input,\s*\.audit__form textarea \{([^}]*)\}", self.css).group(1)
        self.assertIn("border: 1px solid var(--ink-soft)", fields)
        # every color-mix() has a plain colour on the line before, for browsers without it
        for m in re.finditer(r"\n(\s*)background: color-mix\(", self.css):
            before = self.css[:m.start()].rsplit("\n", 1)[1]
            self.assertIn("background: var(", before)
        # real reviews keep their quote marks
        self.assertIn(".review blockquote p::before", self.css)

    def test_opening_one_tile_does_not_stretch_its_neighbours(self):
        grid = re.search(r"(?m)^\.service-grid \{([^}]*)\}", self.css).group(1)
        self.assertIn("align-items: start", grid)

    def test_newsletter_fits_phone_width(self):
        # the footer form's column may shrink below the email field's natural width, or the
        # Subscribe button pushes the page wider than a 390px phone
        for sel in (r"\.newsletter", r"\.newsletter__form"):
            base = re.search(r"(?m)^" + sel + r" \{([^}]*)\}", self.css).group(1)
            self.assertIn("grid-template-columns: minmax(0, 1fr)", base, sel)

    def test_audit_form_makes_no_reply_time_promise(self):
        self.assertNotIn("two days", self.js)

    def test_audit_form_sent_in_place(self):
        # like the newsletter: post FormData to the form's action, keep the fields if it fails
        block = self.js[self.js.index("[data-audit-form]"):]
        block = block[:block.index("});\n});") + 7]
        self.assertIn("fetch(form.action", block)
        self.assertIn("new FormData(form)", block)
        self.assertIn("form.reset()", block)
        self.assertLess(block.index("form.reset()"), block.index(".catch("))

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
