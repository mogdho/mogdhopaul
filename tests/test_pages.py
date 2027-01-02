import html
import json
import re
import unittest

from scripts.build_site import TOOLS, download_url, llms_txt, posts_newest_first, project_href
from scripts.content import load_content
from tests.helpers import PAGES, ROOT, jpeg_size, parse

# Expected values come from content/*.json, so edits made in the admin still pass.
# Checks pinned to today's wording live in test_content_snapshot.py (skipped on GitHub).
_SITE = json.loads((ROOT / "content" / "site.json").read_text(encoding="utf-8"))
_PROJECTS = json.loads((ROOT / "content" / "projects.json").read_text(encoding="utf-8"))
IDENTITY = _SITE["identity"]
SAME_AS = [p["url"] for p in _SITE["profiles"]]
CONTACT = [f"mailto:{_SITE['contact']['email']}", _SITE["contact"]["whatsapp"]]
BANNED = ("Mugdho", "Mogdha", "AI-Assisted")
URLS = {"home": "/", "about": "/about/", "projects": "/projects/", "services": "/services/", "photos": "/photos/",
        "quickocr": "/quickocr/", "deskwidget": "/deskwidget/", "alwaysnumlock": "/alwaysnumlock/", "capslock-copypaste": "/capslock-copypaste/",
        "copilot2gemini": "/copilot2gemini/", "nn-tab": "/nn-tab/",
        "ytmodify": "/ytmodify/", "how-many-time": "/how-many-time/",
        "converter": "/currency-converter/", "blog": "/blog/"}
_POSTS = json.loads((ROOT / "content" / "posts.json").read_text(encoding="utf-8"))
if _POSTS:
    URLS["post"] = f"/blog/{_POSTS[0]['slug']}/"
NAV_URLS = ("/", "/about/", "/photos/", "/projects/", "/services/")
NEWSLETTER_ACTION = "https://assets.mailerlite.com/jsonp/2766333/forms/203146168597743038/subscribe"
POPUP_ACTION = "https://assets.mailerlite.com/jsonp/2766333/forms/203507418593756671/subscribe"
POPUP_PAGES = {"projects", "converter", "post", *TOOLS}
MORSE = "-- --- --. -.. .... --- / .--. .- ..- .-.."


_FAQ = json.loads((ROOT / "content" / "faq.json").read_text(encoding="utf-8"))


class FaqRules:
    """A page with questions: one FAQ section, and the same questions, in order, as FAQPage data."""
    min_questions = 4

    def test_faq_matches_structured_data(self):
        self.assertEqual(self.p.html.count('<section class="faq"'), 1)
        section = re.search(r'<section class="faq".*?</section>', self.p.html, re.S).group(0)
        shown = [html.unescape(s) for s in re.findall(r"<summary>(.*?)</summary>", section, re.S)]
        self.assertGreaterEqual(len(shown), self.min_questions)
        blocks = [d for d in self.p.jsonld if d.get("@type") == "FAQPage"]
        self.assertEqual(len(blocks), 1)
        self.assertEqual([q["name"] for q in blocks[0]["mainEntity"]], shown)


class EveryToolHasFaq(unittest.TestCase):
    def test_every_tool_has_faq(self):
        for key in [*TOOLS, "currency-converter"]:
            self.assertTrue(4 <= len(_FAQ["tools"].get(key, [])) <= 6, key)

    def test_windows_remove_answers_say_where(self):
        # Quoted on its own by search or an AI, a removal answer must say where the menu is.
        for key, tool in TOOLS.items():
            if tool["kind"] != "windows":
                continue
            remove = [i["a"] for i in _FAQ["tools"][key] if i["q"].startswith("How do I remove")]
            self.assertEqual(len(remove), 1, key)
            self.assertIn("by the clock", remove[0], key)

    def test_nn_tab_privacy_claims_no_more_than_sources(self):
        privacy = next(i["a"] for i in _FAQ["tools"]["nn-tab"] if "private" in i["q"])
        self.assertNotIn("Only Sharper icons", privacy)


class CommonPageRules:
    page_key = None

    def setUp(self):
        self.p = parse(PAGES[self.page_key])

    def test_title_has_name(self):
        self.assertIn("Mogdho Paul", self.p.title)

    def test_title_meta_no_video_role(self):
        for s in (self.p.title, self.p.meta["description"]):
            self.assertNotRegex(s.lower(), "video editor|motion designer")

    def test_title_fits_in_google(self):
        # Google shows about 70 characters of a title; past that it cuts the end, where the name is.
        self.assertLessEqual(len(self.p.title), 75)

    def test_meta_description(self):
        d = self.p.meta["description"]
        self.assertIn("Mogdho Paul", d)
        self.assertLessEqual(len(d), 160)

    def test_canonical(self):
        self.assertIn(("canonical", f"https://mogdhopaul.com{URLS[self.page_key]}"), self.p.links)

    def test_og_twitter(self):
        for k in ("og:title", "og:description", "og:url", "og:image", "twitter:card"):
            self.assertIn(k, self.p.meta)

    def test_share_card_is_the_pages_own(self):
        # link previews are 1200x630: each page has its own card, not a cropped portrait
        m = self.p.meta
        image = m["og:image"].split("?")[0]
        self.assertEqual(image, m["og:url"] + "og.jpg")
        self.assertEqual(m["twitter:image"], m["og:image"])
        size = jpeg_size(ROOT / image.removeprefix("https://mogdhopaul.com/"))
        self.assertEqual(size, (1200, 630))
        self.assertEqual((m["og:image:width"], m["og:image:height"]), ("1200", "630"))
        self.assertEqual(m["og:image:type"], "image/jpeg")
        self.assertTrue(m["og:image:alt"].strip())
        self.assertEqual(m["twitter:image:alt"], m["og:image:alt"])

    def test_one_h1(self):
        self.assertEqual(self.p.h1_count, 1)

    def test_analytics(self):
        self.assertIn("G-LDY4Z5D7MW", self.p.html)

    def test_banned_strings(self):
        for b in BANNED:
            self.assertNotIn(b, self.p.html)
        self.assertIsNone(re.search(r"[ঀ-৿]", self.p.html))
        self.assertNotIn("Bucharest", self.p.title + self.p.meta["description"] + json.dumps(self.p.jsonld))

    def test_no_emoji(self):
        self.assertIsNone(re.search(r"[\U0001F300-\U0001FAFF☀-➿]", self.p.html))

    def test_footer_links(self):
        for u in SAME_AS + CONTACT:
            self.assertIn(u, self.p.hrefs)

    def test_footer_newsletter_form(self):
        footer = self.p.html.split('<footer class="site-footer">', 1)[1]
        self.assertIn(f'action="{NEWSLETTER_ACTION}"', footer)
        self.assertRegex(footer, r'<input[^>]*type="email"[^>]*name="fields\[email\]"[^>]*required')
        self.assertIn('<label class="visually-hidden" for="nl-email">', footer)
        self.assertIn('aria-live="polite"', footer)

    def test_newsletter_popup_only_on_articles_and_projects(self):
        has_popup = "data-newsletter-popup" in self.p.html
        self.assertEqual(has_popup, self.page_key in POPUP_PAGES, self.page_key)
        if has_popup:
            self.assertIn(f'action="{POPUP_ACTION}"', self.p.html)
            self.assertIn('<label class="visually-hidden" for="nlp-email">', self.p.html)

    def test_theme_toggle_in_menu(self):
        nav = self.p.html.split('<nav class="site-nav"', 1)[1].split("</nav>", 1)[0]
        self.assertIn("data-theme-toggle", nav)
        for word in (">Dark</span>", ">Light</span>"):  # the pill says what a tap switches to
            self.assertIn(word, nav)
        self.assertIn('<meta name="theme-color" content="#0072ce">', self.p.html.lower())
        # the label says what a tap does, so the button must not also claim to be "pressed"
        self.assertNotIn("aria-pressed", nav)

    def test_nav(self):
        for u in NAV_URLS:
            self.assertIn(u, self.p.hrefs)

    def test_more_menu_has_blog_and_converter(self):
        self.assertIn('<summary><span>More</span></summary>', self.p.html)
        menu = self.p.html[self.p.html.index('class="site-nav__menu"'):]
        menu = menu[:menu.index("</ul>")]
        self.assertLess(menu.index('href="/blog/"'), menu.index('href="/currency-converter/"'))

    def test_images_have_alt_and_size(self):
        for img in self.p.imgs:
            if img["src"].startswith("/social-icons/"):
                self.assertEqual(img.get("alt"), "", img)  # its name is written right below it
            else:
                self.assertTrue(img.get("alt"), img)
            self.assertIn("width", img)
            self.assertIn("height", img)


class HomePage(CommonPageRules, unittest.TestCase):
    page_key = "home"

    def test_identity_line(self):
        self.assertIn(IDENTITY, self.p.text)

    def test_person_jsonld(self):
        person = next(d for d in self.p.jsonld if d.get("@type") == "Person")
        self.assertEqual(person["name"], "Mogdho Paul")
        self.assertEqual(person["sameAs"], SAME_AS)
        self.assertEqual(person["description"], IDENTITY)
        self.assertEqual(person["nationality"]["name"], "Bangladesh")
        self.assertEqual(person["url"], "https://mogdhopaul.com/")
        self.assertNotIn("alternateName", person)

    def test_website_jsonld_names_the_site(self):
        # Google takes the site name shown above a result from the home page's WebSite data
        site = next(d for d in self.p.jsonld if d.get("@type") == "WebSite")
        self.assertEqual(site["name"], "Mogdho Paul")
        self.assertEqual(site["alternateName"], "mogdhopaul.com")
        self.assertEqual(site["url"], "https://mogdhopaul.com/")

    def test_video_section(self):
        self.assertIn('id="video-title"', self.p.html)
        self.assertIn("video editing", self.p.text.lower())

    def test_fiverr_gigs_after_projects(self):
        h = self.p.html
        self.assertLess(h.index('id="projects-title"'), h.index('id="gigs-title"'))
        self.assertEqual(h.count('class="gig"'), 2)
        for link in re.findall(r'href="(https://www\.fiverr\.com/[^"]+)"', h):
            self.assertNotIn("?", link)  # no tracking parts

    def test_gigs_and_audiobooks_are_carousels_on_phones(self):
        self.assertEqual(self.p.html.count('<div class="pair"><ul class="gigs">'), 2)
        self.assertEqual(self.p.html.count("</ul></div>\n    </section>"), 2)

    def test_audiobooks_after_gigs(self):
        h = self.p.html
        self.assertLess(h.index('id="gigs-title"'), h.index('id="youtube-title"'))
        box = h[h.index('id="youtube-title"'):]
        box = box[:box.index("</section>")]
        self.assertEqual(box.count('class="gig gig--video"'), 2)
        self.assertEqual(box.count("AI voices"), 2)  # the voices are clones, so each card says so
        for f in re.findall(r"/youtube/[\w-]+\.webp", box):
            self.assertTrue((ROOT / f[1:]).exists(), f)

    def test_morse_name(self):
        self.assertIn(MORSE, self.p.text)

    def test_photo_carousel_has_every_photo_without_frame_or_stamp(self):
        photos = json.loads((ROOT / "content" / "photos.json").read_text(encoding="utf-8"))
        start = self.p.html.index('class="carousel"')
        box = self.p.html[start:self.p.html.index("</section>", start)]
        self.assertEqual(box.count('class="carousel__item"'), len(photos))
        for p in photos:
            self.assertIn(f'href="/photos/#photo-{p["id"]}"', box)
        self.assertNotIn("photo__label", self.p.html)
        self.assertNotIn("<figure", box)
        if len(photos) > 1:
            self.assertIn('aria-label="Previous photo"', box)
            self.assertIn('aria-label="Next photo"', box)
        self.assertRegex(box, r'<script defer src="/carousel\.js\?v=[0-9a-f]{10}">')

    def test_newest_three_posts(self):
        if not _POSTS:
            self.skipTest("no blog posts")
        html = self.p.html
        section = html[html.index('id="blog-title"'):html.index("</section>", html.index('id="blog-title"'))]
        links = list(dict.fromkeys(re.findall(r'href="(/blog/[^"]+/)"', section)))
        self.assertEqual(links, [f"/blog/{p['slug']}/" for p in posts_newest_first(_POSTS)[:3]])
        self.assertIn('href="/blog/">All articles</a>', section)


class AboutPage(FaqRules, CommonPageRules, unittest.TestCase):
    page_key = "about"

    def test_sections_listed(self):
        for sec in _SITE["about"]["sections"]:
            self.assertIn(sec["heading"], self.p.text)

    def test_jsonld(self):
        page = next(d for d in self.p.jsonld if d.get("@type") in ("AboutPage", "ProfilePage"))
        self.assertEqual(page["mainEntity"]["name"], "Mogdho Paul")

    def test_story_photos(self):
        photos = [p for s in _SITE["about"]["sections"] for p in s.get("photos", [])]
        page = next(d for d in self.p.jsonld if d.get("@type") == "ProfilePage")
        self.assertEqual(len(page["image"]), len(photos))
        for p in photos:
            self.assertIn("Mogdho Paul", p["alt"])
            self.assertIn(f">{p['caption']}</figcaption>", self.p.html)
            for width in (600, p["width"]):
                path = ROOT / "about" / "img" / f"{p['file']}-{width}.webp"
                self.assertTrue(path.is_file(), path)
                self.assertLess(path.stat().st_size, 250_000, path)


class ProjectsPage(CommonPageRules, unittest.TestCase):
    page_key = "projects"

    def test_projects_listed(self):
        for project in _PROJECTS:
            self.assertIn(project["name"], self.p.text)
            self.assertIn(project_href(project), self.p.hrefs)

    def test_title_and_description_lead_with_projects(self):
        # the page's name comes first, as on About and Photos, so Google can use it as a sitelink
        self.assertEqual(self.p.title, "Projects by Mogdho Paul")
        self.assertTrue(self.p.meta["description"].startswith("Projects by Mogdho Paul"))

    def test_structured_data_lists_every_project(self):
        page = next(d for d in self.p.jsonld if d.get("@type") == "CollectionPage")
        self.assertEqual(page["url"], "https://mogdhopaul.com/projects/")
        items = page["mainEntity"]["itemListElement"]
        self.assertEqual([i["position"] for i in items], list(range(1, len(_PROJECTS) + 1)))
        self.assertEqual({i["name"] for i in items}, {p["name"] for p in _PROJECTS})
        for i in items:
            self.assertTrue(i["url"].startswith("https://"), i["url"])
        crumbs = next(d for d in self.p.jsonld if d.get("@type") == "BreadcrumbList")
        self.assertEqual(crumbs["itemListElement"][-1]["name"], "Projects")

    def test_phone_buttons_match_the_sections(self):
        for group in ("windows", "extensions", "browser"):
            count = sum(p["group"] == group for p in _PROJECTS)
            self.assertRegex(self.p.html, rf'<button type="button" data-group="{group}"[^>]*>[^<]+<span>{count}</span>')
            self.assertIn(f'<section class="shelf" data-group="{group}">', self.p.html)

    def test_extensions_have_their_own_section(self):
        html = self.p.html
        section = html[html.index("<h2>Chrome extensions</h2>"):html.index("<h2>Browser web apps</h2>")]
        for project in _PROJECTS:
            self.assertEqual(project["group"] == "extensions", f'>{project["name"]}</a>' in section, project["name"])


class ToolPageRules(FaqRules, CommonPageRules):
    def test_download_goes_straight_to_the_file(self):
        # The button downloads the newest release's file; no stop on the GitHub page.
        tool = TOOLS[self.page_key]
        url = download_url(tool)
        if tool["kind"] == "web":  # a web app opens the app itself
            self.assertTrue(url.startswith("https://"))
            self.assertGreaterEqual(self.p.hrefs.count(url), 2)
            self.assertIn("Open the app", self.p.text)
            return
        self.assertRegex(url, r"^https://github\.com/mogdho/[\w-]+/releases/latest/download/[\w.-]+\.(exe|zip)$")
        self.assertGreaterEqual(self.p.hrefs.count(url), 2)  # top of the page and at the end
        self.assertIn(f'href="{url}" download', self.p.html)

    def test_links_to_other_tools(self):
        # Pages that link to each other get found and ranked; discontinued tools aren't promoted.
        for slug, tool in TOOLS.items():
            if slug != self.page_key and not tool.get("discontinued"):
                self.assertIn(f"/{slug}/", self.p.hrefs)
        self.assertIn("/currency-converter/", self.p.hrefs)

    def test_search_title_and_breadcrumbs(self):
        tool = TOOLS[self.page_key]
        self.assertIn(tool["name"], self.p.title)
        self.assertLessEqual(len(self.p.meta["description"]), 155)
        crumbs = next(d for d in self.p.jsonld if d.get("@type") == "BreadcrumbList")
        self.assertEqual([i["name"] for i in crumbs["itemListElement"]], ["Home", "Projects", tool["name"]])

    def test_own_share_image(self):
        self.assertTrue(self.p.meta["og:image"].startswith(f"https://mogdhopaul.com/{self.page_key}/og.jpg?v="))
        self.assertEqual(self.p.meta["og:image"], self.p.meta["twitter:image"])

    def test_links_source(self):
        self.assertIn(TOOLS[self.page_key]["repo"], self.p.hrefs)

    def test_software_jsonld(self):
        app = next(d for d in self.p.jsonld if d.get("@type") == "SoftwareApplication")
        self.assertEqual(app["name"], TOOLS[self.page_key]["name"])
        self.assertEqual(app["author"]["name"], "Mogdho Paul")

    def test_setup_steps(self):
        self.assertIn('class="steps"', self.p.html)
        if TOOLS[self.page_key]["kind"] == "windows":
            self.assertIn("Start with Windows", self.p.text)
        elif TOOLS[self.page_key]["kind"] == "web":
            self.assertIn("Add to Home Screen", self.p.text)
        else:
            for words in ("Extract All", "chrome://extensions", "Developer mode", "Load unpacked"):
                self.assertIn(words, self.p.text)
            self.assertIn(TOOLS[self.page_key]["file"].removesuffix(".zip"), self.p.text)

    def test_no_dev_talk(self):
        # Pages are for everyday users: no script files, code or install-a-runtime steps.
        for word in ("AutoHotkey", ".ahk", "script", "registry", "taskschd", "admin rights"):
            self.assertNotIn(word.lower(), self.p.text.lower())

    def test_ask_your_ai_box(self):
        # every live tool page has prompts to paste into an AI, right above its set-up steps;
        # Windows apps also get one for AI agents, browser tools can't be set up without a click
        tool, html = TOOLS[self.page_key], self.p.html
        if tool.get("discontinued"):
            self.assertNotIn("data-ask-ai", html)
            return
        self.assertIn("Ask your AI", self.p.text)
        self.assertEqual(html.count('class="ask-ai__prompt"'), 2 if tool["kind"] == "windows" else 1)
        self.assertIn(download_url(tool), self.p.text)
        after_box = html[html.index('id="ai-title"') + 1:]
        self.assertIn('<h2 id="setup-title"', after_box[:after_box.index("<h2 ") + 30])


class QuickOCRPage(ToolPageRules, unittest.TestCase):
    page_key = "quickocr"

    def test_privacy_warning(self):
        # the selected area goes to Google Gemini, so the page has to say so and warn about private data
        self.assertIn("Gemini", self.p.text)
        self.assertIn("passwords", self.p.text)

    def test_ask_your_ai(self):
        # a prompt to paste into any AI chat, and one for AI agents that set the app up
        html, text = self.p.html, self.p.text
        self.assertIn("Ask your AI", text)
        self.assertEqual(html.count('class="ask-ai__prompt"'), 2)
        self.assertIn(download_url(TOOLS["quickocr"]), text)   # the official file, in the prompt itself
        self.assertIn("6.5 MB", text)                              # measured, so the AI doesn't guess
        self.assertIn("before you run", text)                      # the agent asks first
        self.assertIn("Never ask for", text)                       # and keeps away from the Gemini key

    def test_own_shortcut(self):
        # since v2.0.0 the shortcut can be changed, for keyboards without Right Alt
        self.assertIn("Change shortcut", self.p.text)


class DeskWidgetsPage(ToolPageRules, unittest.TestCase):
    page_key = "deskwidget"

    def test_shows_the_widgets(self):
        self.assertIn('src="/deskwidget/img/desktop.webp"', self.p.html)
        for widget in ("World Times", "At a Glance", "Control Panel", "Photo Card", "Focus Timer"):
            self.assertIn(widget, self.p.text)


class AlwaysNumLockPage(ToolPageRules, unittest.TestCase):
    page_key = "alwaysnumlock"


class CapslockCopyPastePage(ToolPageRules, unittest.TestCase):
    page_key = "capslock-copypaste"


class Copilot2GeminiPage(ToolPageRules, unittest.TestCase):
    page_key = "copilot2gemini"


class NNTabPage(ToolPageRules, unittest.TestCase):
    page_key = "nn-tab"

    def test_screenshot_follows_the_site_theme(self):
        # the site ignores the computer's dark mode, so the screenshot must follow the toggle instead
        self.assertNotIn("prefers-color-scheme", self.p.html)
        self.assertIn("only-dark", self.p.html)


class YtModifyPage(ToolPageRules, unittest.TestCase):
    page_key = "ytmodify"


class HowManyTimesPage(ToolPageRules, unittest.TestCase):
    page_key = "how-many-time"


_SERVICES = json.loads((ROOT / "content" / "services.json").read_text(encoding="utf-8"))


class ServicesPage(FaqRules, CommonPageRules, unittest.TestCase):
    page_key = "services"
    min_questions = 1

    def service_ids(self):
        return [s["id"] for g in _SERVICES["groups"] for s in g["services"]]

    def test_every_service_has_one_anchor(self):
        for sid in self.service_ids():
            self.assertEqual(self.p.html.count(f'id="{sid}"'), 1, sid)

    def test_ai_answers_group_first(self):
        first = re.search(r'<section class="service-group[^"]*" id="([a-z0-9-]+)"', self.p.html).group(1)
        self.assertEqual(first, "ai-search")

    def test_contact_has_whatsapp_and_email(self):
        self.assertIn(_SITE["contact"]["whatsapp"], self.p.hrefs)
        self.assertIn(f"mailto:{_SITE['contact']['email']}", self.p.hrefs)

    def test_service_markup_lists_every_service(self):
        # Service (not ProfessionalService, a local-business type where provider isn't allowed)
        self.assertFalse(any(d.get("@type") == "ProfessionalService" for d in self.p.jsonld))
        block = next(d for d in self.p.jsonld if d.get("@type") == "Service")
        offers = block["hasOfferCatalog"]["itemListElement"]
        self.assertEqual([o["itemOffered"]["url"] for o in offers],
                         [f"https://mogdhopaul.com/services/#{sid}" for sid in self.service_ids()])
        self.assertEqual(block["provider"]["@type"], "Person")
        works = [s["work"] for g in _SERVICES["groups"] for s in g["services"]]
        self.assertEqual([o["itemOffered"]["description"] for o in offers], works)

    def test_card_labels_read_with_a_pause(self):
        self.assertIn('The problem<span class="visually-hidden">:</span>', self.p.html)

    def test_two_audit_buttons_cover_and_after_group_two(self):
        buttons = [m.start() for m in re.finditer(r'<a class="button" href="#audit"', self.p.html)]
        self.assertEqual(len(buttons), 2)
        self.assertLess(buttons[0], self.p.html.index('<main'))
        self.assertLess(self.p.html.index('id="site-health"'), buttons[1])
        self.assertLess(buttons[1], self.p.html.index('id="speed"'))

    def test_tiles_show_short_line_and_fold_details(self):
        for g in _SERVICES["groups"]:
            for s in g["services"]:
                tile = re.search(rf'<article class="service" id="{s["id"]}">(.*?)</article>', self.p.html, re.S).group(1)
                self.assertIn(html.escape(s["short"], quote=False), tile)
                details = re.search(r"<details.*?</details>", tile, re.S).group(0)
                for label in ("The problem", "What I do"):
                    self.assertIn(label, details)
                self.assertIn(f"<b>What you get:</b> {html.escape(s['result'], quote=False)}", tile.split("<details")[0])

    def test_intro_says_who_and_links_every_group(self):
        self.assertIn(">SEO services by <span>Mogdho Paul</span></h1>", self.p.html)
        # the tags stand under the introduction, so the clouds in the header stay in sight
        self.assertNotIn('class="badges"', self.p.html.split("<main")[0])
        self.assertIn('class="badges"', self.p.html.split("<main")[1])
        intro = self.p.html[self.p.html.index('class="services-intro"'):self.p.html.index('class="shift"')]
        self.assertIn("Mogdho Paul", intro)
        for g in _SERVICES["groups"]:
            self.assertIn(f'href="#{g["id"]}"', intro)

    def test_first_group_marked_main_focus(self):
        self.assertIn('class="service-group service-group--lead" id="ai-search"', self.p.html)
        self.assertEqual(self.p.html.count("Main focus"), 1)

    def test_steps_and_case_study_points(self):
        steps = re.search(r'<ol class="service-steps">(.*?)</ol>', self.p.html, re.S).group(1)
        self.assertEqual(steps.count("<li>"), 3)
        checks = re.search(r'<ul class="checks">(.*?)</ul>', self.p.html, re.S).group(1)
        self.assertEqual(checks.count("<li>"), 4)
        self.assertNotIn("✓", self.p.html)  # check marks are drawn, never the emoji-range character

    def test_audit_form_posts_to_web3forms(self):
        form = re.search(r'<form[^>]*data-audit-form.*?</form>', self.p.html, re.S).group(0)
        self.assertIn('action="https://api.web3forms.com/submit"', form)
        self.assertIn('method="post"', form)
        self.assertIn('name="access_key" value="14347dd3-ecd3-4ba4-a9f7-9bee6e5f161b"', form)
        for name in ("name", "email", "website"):
            field = re.search(rf'<input[^>]*name="{name}"[^>]*>', form).group(0)
            self.assertIn("required", field, name)
            field_id = re.search(r'id="([^"]+)"', field).group(1)
            self.assertIn(f'<label for="{field_id}"', form, name)
        self.assertRegex(form, r'<textarea[^>]*name="message"')
        # Web3Forms' own spam trap: a checkbox with the hidden attribute (no box that could widen the page)
        trap = re.search(r'<input[^>]*name="botcheck"[^>]*>', form).group(0)
        self.assertRegex(trap, r'\shidden[\s>]')
        self.assertNotIn("class=", trap)
        # people type "mysite.com": a text field with a URL keyboard, not type="url" that rejects it
        website = re.search(r'<input[^>]*name="website"[^>]*>', form).group(0)
        self.assertIn('type="text"', website)
        self.assertIn('inputmode="url"', website)
        # the result appears in its own line, so the privacy note stays
        status = re.search(r'<p[^>]*data-audit-status[^>]*>(.*?)</p>', form, re.S)
        self.assertRegex(status.group(0), r'aria-live="polite"')
        self.assertEqual(status.group(1).strip(), "")
        self.assertIn("Your details are only used to reply to you.", form)
        self.assertIn('id="audit"', self.p.html)

    def test_no_review_markup(self):
        text = json.dumps(self.p.jsonld)
        self.assertNotIn('"Review"', text)
        self.assertNotIn("AggregateRating", text)


class PhotosPage(CommonPageRules, unittest.TestCase):
    page_key = "photos"

    def test_photo_grid(self):
        self.assertIn('class="photo-grid"', self.p.html)

    def test_intro_mentions_name(self):
        self.assertIn("Mogdho Paul", self.p.text)

    def test_gallery_data_for_image_search(self):
        photos = json.loads((ROOT / "content" / "photos.json").read_text(encoding="utf-8"))
        gallery = next(d for d in self.p.jsonld if d.get("@type") == "ImageGallery")
        self.assertEqual(len(gallery["image"]), len(photos))
        for img in gallery["image"]:
            self.assertEqual(img["creator"]["name"], "Mogdho Paul")
            self.assertTrue(img["contentUrl"].startswith("https://mogdhopaul.com/photos/img/"))
            self.assertIn("Mogdho Paul", img["name"])

    def test_photo_files_have_descriptive_names(self):
        photos = json.loads((ROOT / "content" / "photos.json").read_text(encoding="utf-8"))
        for p in photos:
            self.assertTrue((ROOT / p["src"].lstrip("/")).exists(), p["src"])
            self.assertTrue((ROOT / p["thumb"].lstrip("/")).exists(), p["thumb"])



class ConverterPage(FaqRules, CommonPageRules, unittest.TestCase):
    page_key = "converter"

    def test_both_currencies(self):
        for value in ('value="RON"', 'value="EUR"'):
            self.assertIn(value, self.p.html)

    def test_referral_link_is_marked(self):
        self.assertIn("https://remit.ly/2n0wkpg8", self.p.hrefs)
        self.assertIn('rel="sponsored noopener"', self.p.html)
        self.assertIn("referral link", self.p.text)

    def test_calculator_script(self):
        self.assertRegex(self.p.html, r'src="/currency-converter/converter\.js\?v=\w+"')
        js = (ROOT / "currency-converter" / "converter.js").read_text(encoding="utf-8")
        self.assertIn("INCENTIVE = 0.025", js)
        self.assertIn("2n0wkpg8", self.p.html)

    def test_explains_the_incentive(self):
        self.assertIn("2.5%", self.p.text)


class BlogPage(CommonPageRules, unittest.TestCase):
    page_key = "blog"

    def test_lists_every_post_newest_first(self):
        links = list(dict.fromkeys(h for h in self.p.hrefs if h.startswith("/blog/") and h != "/blog/"))  # thumbnail + title
        expected = [f"/blog/{p['slug']}/" for p in posts_newest_first(_POSTS)]  # same date: added last first
        self.assertEqual(links, expected)

    def test_thumbnails(self):
        for post in _POSTS:
            thumb = f"/blog/{post['slug']}/thumb.webp"
            if (ROOT / thumb.lstrip("/")).exists():
                self.assertTrue(any(i["src"].startswith(thumb) for i in self.p.imgs), post["slug"])

    def test_blog_data(self):
        blog = next(d for d in self.p.jsonld if d.get("@type") == "Blog")
        self.assertEqual(len(blog["blogPost"]), len(_POSTS))


@unittest.skipUnless(_POSTS, "no blog posts")
class PostPage(CommonPageRules, unittest.TestCase):
    page_key = "post"

    def test_more_menu_marked_current_on_post(self):
        # Blog lives in the More menu, so a post marks More as the current section
        self.assertIn('site-nav__more is-current', self.p.html)

    def setUp(self):
        super().setUp()
        self.post = _POSTS[0]

    def test_article_data(self):
        article = next(d for d in self.p.jsonld if d.get("@type") == "BlogPosting")
        self.assertEqual(article["headline"], self.post["title"])
        self.assertEqual(article["author"]["name"], "Mogdho Paul")
        self.assertEqual(article["datePublished"], self.post["date"])
        crumbs = next(d for d in self.p.jsonld if d.get("@type") == "BreadcrumbList")
        self.assertEqual([i["name"] for i in crumbs["itemListElement"]], ["Home", "Blog", self.post["title"]])
        self.assertEqual(self.p.meta["og:type"], "article")

    def test_cover_image_and_share_preview(self):
        cover = f"/blog/{self.post['slug']}/og.jpg"
        if (ROOT / cover.lstrip("/")).exists():
            img = next(i for i in self.p.imgs if i["src"].startswith(cover))
            self.assertIn(self.post["title"], img["alt"])
            self.assertTrue(self.p.meta["og:image"].startswith(f"https://mogdhopaul.com{cover}?v="))

    def test_byline_and_blog_menu(self):
        self.assertIn("By Mogdho Paul", self.p.text)
        self.assertIn('<a href="/blog/" aria-current="true">Blog</a>', self.p.html)

    def test_tool_card_links_to_tool(self):
        if self.post["tool"]:
            self.assertIn('class="toolcard"', self.p.html)
            self.assertIn(f"/{self.post['tool']}/", self.p.hrefs)

    def test_tool_page_links_back(self):
        if self.post["tool"] in TOOLS:
            tool_page = parse(ROOT / self.post["tool"] / "index.html")
            self.assertIn(f"/blog/{self.post['slug']}/", tool_page.hrefs)


# The AutoHotkey apps remove themselves from their tray menu (Uninstall <name>...).
AHK_TOOLS = ("quickocr", "alwaysnumlock", "capslock-copypaste", "copilot2gemini")


class UninstallFromTheTray(unittest.TestCase):
    def test_menu_and_removal_steps_use_uninstall(self):
        for slug in AHK_TOOLS:
            p, name = parse(PAGES[slug]), TOOLS[slug]["name"]
            item = f"Uninstall {name}..."
            menu = re.search(r'<div class="tray".*?</div>', p.html, re.S).group(0)
            self.assertIn(item, menu, slug)
            self.assertLess(menu.index(">Exit<"), menu.index(item), slug)   # last, below Exit, like the app
            removal = re.search(r'<section aria-labelledby="remove-title">.*?</section>', p.html, re.S).group(0)
            self.assertIn(item, removal, slug)

    def test_faq_and_ai_facts_use_uninstall(self):
        from scripts.ai_facts import AI_FACTS
        for slug in AHK_TOOLS:
            item = f"Uninstall {TOOLS[slug]['name']}..."
            remove = next(i["a"] for i in _FAQ["tools"][slug] if i["q"].startswith("How do I remove"))
            self.assertIn(item, remove, slug)
            self.assertTrue(any(item in fact for fact in AI_FACTS[slug]["facts"]), slug)


class YtMiniPipIsGone(unittest.TestCase):
    def test_no_page_or_list_mentions_it(self):
        self.assertFalse((ROOT / "yt-mini-pip").exists())
        for path in [*PAGES.values(), ROOT / "sitemap.xml", ROOT / "llms.txt", ROOT / "admin" / "core.js"]:
            self.assertNotIn("yt-mini-pip", path.read_text(encoding="utf-8").lower(), str(path))


class QuickNotesIsNowQuickOCR(unittest.TestCase):
    def test_old_address_redirects(self):
        old = (ROOT / "quicknotes" / "index.html").read_text(encoding="utf-8")
        self.assertIn('<meta http-equiv="refresh" content="0; url=/quickocr/">', old)
        self.assertIn('<link rel="canonical" href="https://mogdhopaul.com/quickocr/">', old)
        self.assertIn('<meta name="robots" content="noindex">', old)
        self.assertIn('href="/quickocr/"', old)    # a plain link too, for anyone the refresh doesn't move
        xml = (ROOT / "sitemap.xml").read_text(encoding="utf-8")
        self.assertNotIn("/quicknotes/", xml)

    def test_no_page_still_says_quicknotes(self):
        # only the QuickOCR page names the old app, in its FAQ, so people searching the old name find it
        for key, path in PAGES.items():
            text = path.read_text(encoding="utf-8")
            self.assertNotIn("/quicknotes/", text, key)
            if key != "quickocr":
                self.assertNotIn("QuickNotes", text, key)
        faq = [i for i in _FAQ["tools"]["quickocr"] if "QuickNotes" in i["q"]]
        self.assertEqual(len(faq), 1)
        self.assertIn("QuickNotes is now QuickOCR", faq[0]["a"])


class LlmsTxt(unittest.TestCase):
    """llms.txt: a plain summary of the site for AI tools (https://llmstxt.org)."""
    def setUp(self):
        self.txt = (ROOT / "llms.txt").read_text(encoding="utf-8")

    def test_starts_with_name_and_summary(self):
        self.assertTrue(self.txt.startswith(f"# Mogdho Paul\n\n> {IDENTITY}\n"))
        self.assertEqual(len(re.findall(r"(?m)^# ", self.txt)), 1)

    def test_lists_services_tools_and_posts(self):
        for group in _SERVICES["groups"]:
            for s in group["services"]:
                self.assertIn(f"(https://mogdhopaul.com/services/#{s['id']})", self.txt)
        for slug, tool in TOOLS.items():
            link = f"(https://mogdhopaul.com/{slug}/)"
            (self.assertNotIn if tool.get("discontinued") else self.assertIn)(link, self.txt)
        for post in _POSTS:
            self.assertIn(f"(https://mogdhopaul.com/blog/{post['slug']}/)", self.txt)

    def test_site_links_point_at_real_pages(self):
        links = re.findall(r"\]\(https://mogdhopaul\.com/([^)#]*)(?:#[^)]*)?\)", self.txt)
        self.assertTrue(links)
        for path in links:
            self.assertTrue((ROOT / path / "index.html").exists(), path)
        self.assertNotRegex(self.txt, r"\]\(/")       # an AI reads the file alone: full addresses only

    def test_contact_and_freshness(self):
        for address in CONTACT:
            self.assertIn(f"({address})", self.txt)
        self.assertEqual(self.txt, llms_txt(load_content(ROOT)))

    def test_ci_publishes_it(self):
        wf = (ROOT / ".github" / "workflows" / "build.yml").read_text(encoding="utf-8")
        self.assertIn(" llms.txt", next(line for line in wf.splitlines() if "git add -A" in line))


class Sitemap(unittest.TestCase):
    def test_all_pages(self):
        xml = (ROOT / "sitemap.xml").read_text(encoding="utf-8")
        for u in URLS.values():
            self.assertIn(f"<loc>https://mogdhopaul.com{u}</loc>", xml)
        for post in _POSTS:
            self.assertIn(f"<loc>https://mogdhopaul.com/blog/{post['slug']}/</loc>", xml)

    def test_admin_tool_list_matches_the_site(self):
        # The admin's "Tool it's about" list mirrors the tool pages in scripts/build_site.py.
        js = (ROOT / "admin" / "core.js").read_text(encoding="utf-8")
        block = js[js.index("export const POST_TOOLS"):js.index("export const SUMMARY_MAX")]
        listed = set(re.findall(r"\['([a-z0-9-]+)', '", block))
        self.assertEqual(listed, set(TOOLS) | {"currency-converter", "services", "projects"})


class Publishing(unittest.TestCase):
    def test_tooling_not_published(self):
        cfg = (ROOT / "_config.yml").read_text(encoding="utf-8")
        for name in ("content", "templates", "scripts", "tests", "docs"):
            self.assertIn(f"- {name}", cfg)

    def test_build_publishes_every_page(self):
        # The online build only commits the folders it is told about.
        wf = (ROOT / ".github" / "workflows" / "build.yml").read_text(encoding="utf-8")
        add = next(line for line in wf.splitlines() if "git add -A" in line).split()
        for slug in TOOLS:
            self.assertIn(slug, add)

    def test_build_starts_from_latest_main(self):
        # Two saves close together: the second run must rebuild on top of the first run's pages,
        # not on its own older commit, or its push conflicts.
        wf = (ROOT / ".github" / "workflows" / "build.yml").read_text(encoding="utf-8")
        self.assertRegex(wf, r"uses: actions/checkout@v4\n\s+with:\n\s+ref: main")


class AdminPrivacy(unittest.TestCase):
    def test_robots_disallows_admin(self):
        self.assertIn("Disallow: /admin/", (ROOT / "robots.txt").read_text(encoding="utf-8"))

    def test_admin_noindex(self):
        self.assertIn('content="noindex, nofollow"', (ROOT / "admin" / "index.html").read_text(encoding="utf-8"))

    def test_admin_not_in_sitemap(self):
        self.assertNotIn("/admin", (ROOT / "sitemap.xml").read_text(encoding="utf-8"))


class LiveSky(unittest.TestCase):
    PORTRAITS = {"home": "home", "about": "about", "projects": "projects", "services": "services",
                 "blog": "blog", "photos": "blog"}

    def test_sky_loads_and_starts_on_every_page(self):
        for name, url in URLS.items():
            page = (ROOT / url.strip("/") / "index.html").read_text(encoding="utf-8")
            with self.subTest(page=name):
                head, body = page.split("</head>")
                self.assertRegex(head, r'<script defer src="/sky\.js\?v=[0-9a-f]{10}"></script>')
                self.assertIn('class="cover', body)

    def test_nothing_but_the_stylesheet_holds_back_the_first_paint(self):
        for name, url in URLS.items():
            head = (ROOT / url.strip("/") / "index.html").read_text(encoding="utf-8").split("</head>")[0]
            with self.subTest(page=name):
                for tag in re.findall(r"<script[^>]*\ssrc=[^>]*>", head):
                    self.assertIn(" defer ", tag)
                # the theme is set before the first paint, so a dark page never flashes light
                self.assertLess(head.index("localStorage.getItem('mp-theme')"), head.index("<script defer"))
                # Analytics is on every page, but waits until the page has loaded
                self.assertGreater(head.index("googletagmanager.com"), head.index("addEventListener('load'"))

    def test_back_to_top_on_every_page(self):
        for name, url in URLS.items():
            page = (ROOT / url.strip("/") / "index.html").read_text(encoding="utf-8")
            self.assertEqual(page.count('class="to-top" href="#" aria-label="Back to top"'), 1, name)

    def test_footer_cells_wait_for_the_reader(self):
        # the page only names the file; script.js loads it when the footer is near
        for name, url in URLS.items():
            page = (ROOT / url.strip("/") / "index.html").read_text(encoding="utf-8")
            with self.subTest(page=name):
                self.assertRegex(page, r'<canvas class="site-footer__cells" data-src="/cells\.js\?v=[0-9a-f]{10}" aria-hidden="true">')
                self.assertNotIn('src="/cells.js', page.replace('data-src="/cells.js', ""))

    def test_portraits_are_only_on_their_own_pages_and_exist(self):
        for name, url in URLS.items():
            page = (ROOT / url.strip("/") / "index.html").read_text(encoding="utf-8")
            files = re.findall(r"/portraits/([a-z0-9-]+\.webp)\?v=[0-9a-f]{10}", page)
            own = self.PORTRAITS.get(name)
            with self.subTest(page=name):
                middle = {f"{own}-600.webp"} if own != "blog" else set()  # the blog one is no wider than that
                self.assertEqual(set(files), {f"{own}.webp", f"{own}-400.webp"} | middle if own else set())
                for f in files:
                    self.assertTrue((ROOT / "portraits" / f).exists())


if __name__ == "__main__":
    unittest.main()
