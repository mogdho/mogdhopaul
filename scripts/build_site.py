"""Build the public pages from content/*.json and templates/.

Usage:  python -m scripts.build_site
Writes the main pages (home, about, projects, photos), the currency converter, one page per tool
in TOOLS (alwaysnumlock/index.html and so on, from templates/tools/), the blog (blog/index.html and
one page per post in content/posts.json) and sitemap.xml. Removes images in photos/img/ and
skill-icons/ that nothing uses and pages of deleted posts. If the content breaks a site rule,
nothing is written.
"""
import argparse
import hashlib
import html
import json
import re
import shutil
import sys
from datetime import date
from pathlib import Path
from string import Template

from scripts.ai_facts import AI_FACTS
from scripts.content import (IDENTITY_BANNED, LINK, TOPICS, ContentError, inline, load_content, render_article,
                             render_text, word_count)
from scripts.render_photos import MONTHS, alt_text, render_items

ROOT = Path(__file__).resolve().parent.parent
SITE = "https://mogdhopaul.com"
PAGES = {"index.html": "home", "about/index.html": "about",
         "projects/index.html": "projects", "services/index.html": "services", "photos/index.html": "photos",
         "currency-converter/index.html": "converter", "blog/index.html": "blog"}
NAV = [("/", "Home"), ("/about/", "About"), ("/photos/", "Photos"), ("/projects/", "Projects"),
       ("/services/", "Services")]
MORE = [("/blog/", "Blog"), ("/currency-converter/", "Currency converter")]  # the "More" dropdown at the end of the menu
STRIP_COUNT = 3  # newest photos on the home page; all of them are on the Photos page
PORTRAIT_FILES = ("mogdhopaul.webp", "mogdhopaul.jpeg")  # replaced by the admin's Profile photo
AUTHOR = {"@type": "Person", "name": "Mogdho Paul", "url": f"{SITE}/"}  # for structured data
FREE = {"@type": "Offer", "price": "0", "priceCurrency": "USD"}
e = html.escape

# Tools with their own page at /<slug>/: Windows apps, Chrome extensions and a web app. The page body
# is templates/tools/<slug>.html. Download buttons point at the newest GitHub release, so a new
# release needs no site change.
TOOLS = {
    "quickocr": {
        "name": "QuickOCR",
        "repo": "https://github.com/mogdho/QuickOCR",
        "lead": "Copy text from anything on your screen: photos, videos, PDFs and apps, in Bangla, English, "
                "Hindi and more. Double-tap Right Alt, drag over the text, and it’s copied.",
        "title": "Copy Text From Any Image or Screen on Windows – QuickOCR | Mogdho Paul",
        "description": "Copy text from photos, videos, PDFs and apps on Windows, even in Bangla and Hindi. Double-tap Right Alt and drag. Free app by Mogdho Paul.",
        "short": "Copy text from any photo, video or app, even in Bangla.",
    },
    "deskwidget": {
        "name": "Desk Widgets",
        "repo": "https://github.com/mogdho/deskwidget",
        "file": "DeskWidgets.exe",
        "screenshot": "/deskwidget/img/desktop.webp",
        "lead": "Beautiful widgets for your Windows desktop: clocks, a calendar, weather, world times, "
                "a quick control panel, a photo and a daily quote. Light on memory, nothing to install.",
        "title": "Free Desktop Widgets for Windows 11 & 10 – Desk Widgets | Mogdho Paul",
        "description": "Clocks, calendar, weather, world times and a Wi-Fi, Bluetooth and sound panel on your Windows desktop. Free, light and private. By Mogdho Paul.",
        "short": "Clocks, weather, a calendar and more on your Windows desktop.",
    },
    "alwaysnumlock": {
        "name": "AlwaysNumLock",
        "repo": "https://github.com/mogdho/AlwaysNumLock",
        "lead": "Keeps Num Lock on, always. Your number pad types numbers, every time, even after sleep.",
        "title": "Keep Num Lock On in Windows 11 & 10 – AlwaysNumLock | Mogdho Paul",
        "description": "Num Lock keeps turning off? AlwaysNumLock, a free Windows 11 and 10 app by Mogdho Paul, keeps it on after sleep, restart and the lock screen.",
        "short": "Keeps Num Lock on in Windows, even after sleep and the lock screen.",
    },
    "capslock-copypaste": {
        "name": "Capslock-CopyPaste",
        "repo": "https://github.com/mogdho/Capslock-CopyPaste",
        "lead": "Turns the Caps Lock key into copy and paste. Tap once to copy, tap twice to paste.",
        "title": "Caps Lock as Copy & Paste on Windows – Capslock-CopyPaste | Mogdho Paul",
        "description": "Turn Caps Lock into copy and paste on Windows: tap once to copy, twice to paste. Free app by Mogdho Paul that works with text, pictures and files.",
        "short": "Tap Caps Lock once to copy, twice to paste.",
    },
    "copilot2gemini": {
        "name": "Copilot2Gemini",
        "repo": "https://github.com/mogdho/Copilot2Gemini",
        "lead": "Makes the Copilot key open Google Gemini instead. Or ChatGPT, Claude, any assistant you like.",
        "title": "Remap the Copilot Key to Gemini – Copilot2Gemini | Mogdho Paul",
        "description": "Make the Copilot key on your Windows laptop open Google Gemini, ChatGPT or Claude instead. Free app by Mogdho Paul, nothing to set up.",
        "short": "Makes the Copilot key open Gemini, ChatGPT or Claude.",
    },
    "nn-tab": {
        "kind": "chrome",
        "name": "NN-tab",
        "repo": "https://github.com/mogdho/NN-tab",
        "file": "NN-tab.zip",
        "screenshot": "/nn-tab/img/dashboard-light.webp",
        "lead": "A calm new tab page for Chrome: a clock, your bookmarks, a few notes and a quote. Nothing else.",
        "title": "Minimal New Tab Page for Chrome – NN-tab | Mogdho Paul",
        "description": "A minimal new tab page for Chrome with a clock, bookmarks, notes and a quote. Free, private extension by Mogdho Paul: nothing leaves your computer.",
        "short": "A calm new tab page for Chrome: clock, bookmarks, notes.",
    },
    "yt-mini-pip": {
        "kind": "chrome",
        "name": "yt-mini-PIP",
        "repo": "https://github.com/mogdho/yt-mini-PIP",
        # The release file name carries its version; rename it here when a new version comes out.
        "file": "yt-mini-pip-v1.1.zip",
        "discontinued": True,  # keeps its page, but other pages don't point to it
        "lead": "Your YouTube video keeps playing in a small floating window when you switch tabs, "
                "and slides back when you return.",
        "title": "Auto Picture-in-Picture for YouTube – yt-mini-PIP | Mogdho Paul",
        "description": "Pop a YouTube video into picture-in-picture automatically when you switch tabs or apps, and back when you return. Free Chrome extension by Mogdho Paul.",
        "short": "Pops YouTube into a floating window when you switch tabs.",
    },
    "ytmodify": {
        "kind": "chrome",
        "name": "ytModify",
        "repo": "https://github.com/mogdho/ytModify-extension",
        "file": "ytModify.zip",
        "screenshot": "/ytmodify/img/popup.webp",
        "lead": "Makes YouTube nicer to watch: a soft glow around the video, auto pop-out, "
                "the quality you want and a bigger player.",
        "title": "YouTube Ambient Light, Auto PiP & Quality – ytModify | Mogdho Paul",
        "description": "Ambient light, auto picture-in-picture, fixed video quality and a bigger player for YouTube. Free Chrome extension by Mogdho Paul.",
        "short": "Ambient glow, auto pop-out and fixed quality for YouTube.",
    },
    "how-many-time": {
        "kind": "web",
        "name": "How Many Times",
        "repo": "https://github.com/mogdho/how-many-time",
        "app": "https://mogdho.github.io/how-many-time/",
        "screenshot": "/how-many-time/img/dashboard.webp",
        "lead": "A private, one-tap counter for the habit you’re trying to cut down on. "
                "Tap once each time it happens, and see honestly how you’re doing.",
        "title": "Private Habit Tracker, No Sign-Up – How Many Times | Mogdho Paul",
        "description": "A private habit tracker: tap one button each time you slip and see your month and week at a glance. Free, works offline, no sign-up. By Mogdho Paul.",
        "short": "A private one-tap tracker for a habit you’re cutting down.",
    },
}


def _register_tools():
    """Fill in the defaults (a Windows app downloading <name>.exe) and add each tool's page."""
    for slug, tool in TOOLS.items():
        tool.setdefault("kind", "windows")
        if tool["kind"] != "web":
            tool.setdefault("file", f"{tool['name']}.exe")
        PAGES[f"{slug}/index.html"] = f"tool:{slug}"


_register_tools()

# What changes between a Windows app, a Chrome extension and a web app page.
KINDS = {
    "windows": {"kicker": "Free for Windows", "note": "Free · Windows 10 and 11 · Nothing to install",
                "os": "Windows 10, Windows 11", "category": "UtilitiesApplication"},
    "chrome": {"kicker": "Free for Chrome", "note": "Free · Chrome, Edge and Brave · No account",
               "os": "Google Chrome", "category": "BrowserApplication"},
    "web": {"kicker": "Free app", "note": "Free · Any phone or computer · No sign-up",
            "os": "Any", "category": "LifestyleApplication"},
}


def download_url(tool):
    """Where the button goes. Downloads link straight to the file in the newest release, so the browser
    downloads it without opening GitHub; a web app links to the app itself."""
    if tool["kind"] == "web":
        return tool["app"]
    return f"{tool['repo']}/releases/latest/download/{tool['file']}"


def project_href(project):
    """A project with its own page on this site links there; the others link to GitHub."""
    url = project["url"].rstrip("/").lower()
    for slug, tool in TOOLS.items():
        if url in (tool["repo"].lower(), tool.get("app", "").rstrip("/").lower()):
            return f"/{slug}/"
    return project["url"]


def _indent(block, spaces):
    pad = " " * spaces
    return "\n".join(pad + line if line else line for line in block.splitlines())


def _template(name):
    return Template((ROOT / "templates" / f"{name}.html").read_text(encoding="utf-8"))


def _version(*names):
    """Version tag from the files' bytes. The site sits behind a cache that keeps files for hours,
    so every link to a file that changes carries this tag: new contents, new address."""
    h, found = hashlib.sha256(), False
    for name in names:
        if (ROOT / name).exists():
            h.update((ROOT / name).read_bytes())
            found = True
    return f"?v={h.hexdigest()[:10]}" if found else ""


def _portrait_version():
    return _version(*PORTRAIT_FILES)


ADMIN_MODULES = ("core.js", "github.js", "images.js")
ADMIN_ASSETS = re.compile(r"(  <!-- assets: written by scripts/build_site.py -->\n).*?(  <!-- /assets -->)", re.S)


def _admin_page():
    """admin/index.html with versioned links. The import map makes app.js load versioned copies of the
    modules it imports, so a cached old module is never mixed with a new one."""
    path = ROOT / "admin" / "index.html"
    if not path.exists():
        return None
    imports = {f"/admin/{m}": f"/admin/{m}{_version(f'admin/{m}')}" for m in ADMIN_MODULES}
    assets = (
        f'  <link rel="stylesheet" href="/style.css{_version("style.css")}">\n'
        f'  <link rel="stylesheet" href="/admin/admin.css{_version("admin/admin.css")}">\n'
        f'  <script src="/script.js{_version("script.js")}"></script>\n'
        f'  <script type="importmap">{json.dumps({"imports": imports})}</script>\n'
        f'  <script type="module" src="/admin/app.js{_version("admin/app.js")}"></script>\n'
    )
    page = path.read_text(encoding="utf-8")
    if not ADMIN_ASSETS.search(page):
        raise ContentError("admin/index.html: the assets markers are missing")
    return ADMIN_ASSETS.sub(lambda m: m.group(1) + assets + m.group(2), page)


def _jsonld(data):
    text = json.dumps(data, indent=2, ensure_ascii=False).replace("</", "<\\/")
    return f'\n  <script type="application/ld+json">\n{_indent(text, 2)}\n  </script>\n'


def _project_items(projects, indent, home):
    items = []
    for p in projects:
        text = (p["home_blurb"] or p["description"]) if home else p["description"]
        items.append(
            '<li class="project">\n'
            f'  <h3><a href="{e(project_href(p))}">{e(p["name"])}</a></h3>\n'
            f'  <p>{inline(text)}</p>\n'
            f'  <span class="project__lang">{e(p["language"])}</span>\n'
            '</li>'
        )
    return _indent("\n".join(items), indent)


SKILL_LABELS = (("stack", "Tech stack"), ("tools", "Tools"))
# Skill icons: single-colour icons from the Iconify library, saved by the admin into skill-icons/.
SKILL_ICON_DIR = "skill-icons"
DEFAULT_SKILL_ICONS = {"stack": "tabler:code", "tools": "tabler:tools"}  # for skills without their own icon


def skill_icon_path(icon_id):
    prefix, name = icon_id.split(":")
    return f"{SKILL_ICON_DIR}/{prefix}--{name}.svg"


def skill_mark(name):
    """Initials, shown only when no icon file can be found."""
    words = [w for w in name.replace("&", " ").split() if w[0].isalnum()]
    if len(words) > 1:
        return "".join(w[0] for w in words[:3]).upper()
    return (words[0] if words else name)[:2].capitalize()


def _skill_item(item, group):
    for icon_id in (item["icon"], DEFAULT_SKILL_ICONS[group]):
        if icon_id and (ROOT / skill_icon_path(icon_id)).exists():
            inner = f'<span class="skill__icon" style="--icon: url(/{skill_icon_path(icon_id)})"></span>'
            break
    else:
        inner = e(skill_mark(item["name"]))
    return (f'<li class="skill"><span class="skill__stamp" aria-hidden="true">{inner}</span>'
            f'<span class="skill__name">{e(item["name"])}</span></li>')


def _skills(skills):
    """Home page skills: one row per group, each skill as an ink stamp. Empty groups are left out."""
    rows = []
    for key, label in SKILL_LABELS:
        if skills[key]:
            items = "".join(_skill_item(item, key) for item in skills[key])
            rows.append(f'  <div class="skills__row">\n    <dt>{label}</dt>\n'
                        f'    <dd><ul class="skills__items">{items}</ul></dd>\n  </div>')
    if not rows:
        return ""
    return _indent(
        '<section aria-labelledby="skills-title">\n'
        '  <h2 id="skills-title">Skills</h2>\n'
        '  <dl class="skills">\n' + "\n".join(_indent(r, 2) for r in rows) + '\n  </dl>\n'
        '</section>', 4) + "\n"


def newest_first(photos):
    """Newest date first; photos with the same date: the one uploaded last first (uploads are added at the end)."""
    return [p for _, p in sorted(enumerate(photos), key=lambda ip: (ip[1]["date"], ip[0]), reverse=True)]


DOWNLOAD_ICON = ('<svg class="button__icon" viewBox="0 0 24 24" width="20" height="20" aria-hidden="true" '
                 'focusable="false"><path d="M12 4v11m0 0-4.5-4.5M12 15l4.5-4.5M5 19.5h14" fill="none" '
                 'stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>')


OPEN_ICON = ('<svg class="button__icon" viewBox="0 0 24 24" width="20" height="20" aria-hidden="true" '
             'focusable="false"><path d="M8 16 17 7m0 0H9.5M17 7v7.5" fill="none" stroke="currentColor" '
             'stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>')


def download_button(tool, extra_class=""):
    """The tool's main button: download the file, or open the app for a web app."""
    if tool["kind"] == "web":
        return f'<a class="button{extra_class}" href="{e(download_url(tool))}">{OPEN_ICON}Open the app</a>'
    return (f'<a class="button{extra_class}" href="{e(download_url(tool))}" download>'
            f'{DOWNLOAD_ICON}Download {e(tool["name"])}</a>')


def _cover(page, site, v="", posts=None):
    if page.startswith("post:"):
        post = next(p for p in posts if p["slug"] == page[5:])
        return _indent(
            '<div class="cover__body">\n'
            '  <div>\n'
            '    <p class="cover__kicker"><a href="/blog/">Blog</a>'
            f'<span aria-hidden="true"> / </span>{TOPICS[post["topic"]]}</p>\n'
            f'    <h1 class="cover__name cover__name--post">{e(post["title"])}</h1>\n'
            '    <p class="byline"><span>By <a href="/about/">Mogdho Paul</a></span>'
            f'<time datetime="{post["date"]}">{_long_date(post["date"])}</time>'
            f'<span>{reading_minutes(post)} min read</span></p>\n'
            '  </div>\n'
            '</div>', 6)
    if page.startswith("tool:"):
        tool = TOOLS[page[5:]]
        return _indent(
            '<div class="cover__body">\n'
            '  <div>\n'
            '    <p class="cover__kicker"><a href="/projects/">Projects</a>'
            f'<span aria-hidden="true"> / </span>{KINDS[tool["kind"]]["kicker"]}</p>\n'
            f'    <h1 class="cover__name">{e(tool["name"])}</h1>\n'
            f'    <p class="cover__lead">{e(tool["lead"])}</p>\n'
            '    <div class="download">\n'
            f'      {download_button(tool, " button--cover")}\n'
            f'      <p class="download__note">{KINDS[tool["kind"]]["note"]}</p>\n'
            '    </div>\n'
            '  </div>\n'
            '</div>', 6)
    if page == "home":
        return _indent(
            '<div class="cover__body cover__body--home">\n'
            '  <div class="cover__text">\n'
            '    <h1 class="cover__name">Mogdho Paul</h1>\n'
            f'    <p class="cover__lead">{e(site["identity"])}</p>\n'
            '  </div>\n'
            '  <figure class="passport-photo">\n'
            '    <picture>\n'
            f'      <source srcset="/mogdhopaul.webp{v}" type="image/webp">\n'
            f'      <img src="/mogdhopaul.jpeg{v}" alt="Portrait of Mogdho Paul" '
            'width="480" height="600" fetchpriority="high">\n'
            '    </picture>\n'
            '  </figure>\n'
            '</div>', 6)
    heading, lead = {
        "about": ("About Mogdho Paul", inline(site["about"]["lead"])),
        "projects": ("Projects by Mogdho Paul",
                     "Small tools I built because something annoyed me enough. Each one is free and on GitHub."),
        "blog": ("Blog",
                 "Short, plain fixes for everyday annoyances on Windows, in Chrome and with sending money home. "
                 "Written by Mogdho Paul."),
        "converter": ("Leu and euro to taka",
                      "See what you send from Romania or Europe and what arrives in Bangladesh, with the 2.5% "
                      "government incentive added."),
        "photos": ("Travel photos",
                   "Places I've been, stamped with where and when. Taken by Mogdho Paul, newest first. "
                   'More on <a href="https://www.instagram.com/mogdhopaul/">my Instagram</a>.'),
    }[page]
    return _indent(
        '<div class="cover__body">\n'
        '  <div>\n'
        f'    <h1 class="cover__name">{heading}</h1>\n'
        f'    <p class="cover__lead">{lead}</p>\n'
        '  </div>\n'
        '</div>', 6)


def _breadcrumbs(trail):
    """Home › ... trail for search results, from [(name, path), ...] after Home."""
    items = [("Home", "/")] + trail
    return {"@context": "https://schema.org", "@type": "BreadcrumbList",
            "itemListElement": [{"@type": "ListItem", "position": i, "name": name, "item": f"{SITE}{path}"}
                                for i, (name, path) in enumerate(items, 1)]}


# The converter is listed with the tools in each page's "More free tools" section.
CONVERTER = {"name": "Currency converter", "path": "/currency-converter/", "label": "Web tool",
             "short": "Leu or euro to taka, with the 2.5% incentive added."}
KIND_LABELS = {"windows": "Windows app", "chrome": "Chrome extension", "web": "Web app"}


def _related(current):
    """"More free tools" at the end of each tool page and the converter: links between them help
    visitors find the next tool and help search engines find and rank every page. Discontinued tools
    keep their own page but aren't promoted here."""
    entries = [(t["name"], f"/{s}/", KIND_LABELS[t["kind"]], t["short"])
               for s, t in TOOLS.items() if not t.get("discontinued")]
    entries.append((CONVERTER["name"], CONVERTER["path"], CONVERTER["label"], CONVERTER["short"]))
    items = "\n".join(
        '      <li class="project">\n'
        f'        <h3><a href="{path}">{e(name)}</a></h3>\n'
        f'        <p>{e(short)}</p>\n'
        f'        <span class="project__lang">{label}</span>\n'
        '      </li>'
        for name, path, label, short in entries if path != current)
    return ('\n\n    <section aria-labelledby="more-tools-title" class="related">\n'
            '      <h2 id="more-tools-title">More free tools by Mogdho Paul</h2>\n'
            '      <ul class="project-list">\n'
            f'{items}\n'
            '      </ul>\n'
            '      <p class="muted more-link"><a href="/projects/">All projects</a></p>\n'
            '    </section>\n')


# ---------- blog ----------
WORDS_PER_MINUTE = 200
MORE_POSTS = 3  # other articles listed at the end of a post


def posts_newest_first(posts):
    """Newest date first; same date: the one added last first."""
    return [p for _, p in sorted(enumerate(posts), key=lambda ip: (ip[1]["date"], ip[0]), reverse=True)]


def _short_date(iso):
    d = date.fromisoformat(iso)
    return f"{d.day} {MONTHS[d.month - 1][:3]} {d.year}"


def _long_date(iso):
    d = date.fromisoformat(iso)
    return f"{d.day} {MONTHS[d.month - 1]} {d.year}"


def reading_minutes(post):
    words = word_count(" ".join((post["answer"], post["body"])))
    return max(1, round(words / WORDS_PER_MINUTE))


def _post_tool(post):
    """The page a post is about, as (name, path, label, short), or None."""
    slug = post.get("tool") or ""
    if slug == CONVERTER["path"].strip("/"):
        return CONVERTER["name"], CONVERTER["path"], CONVERTER["label"], CONVERTER["short"]
    if slug in TOOLS:
        t = TOOLS[slug]
        return t["name"], f"/{slug}/", KIND_LABELS[t["kind"]], t["short"]
    return None


def _check_post_tools(posts):
    for i, post in enumerate(posts):
        if post.get("tool") and _post_tool(post) is None:
            raise ContentError(f"posts[{i}].tool: there is no tool page called {post['tool']!r}")


def _post_items(posts):
    """The blog page's list: each post with its date pressed as a stamp."""
    items = []
    for i, p in enumerate(posts_newest_first(posts)):
        thumb = _post_cover(p, "thumb.webp")
        # The thumbnail repeats the title link, so it's skipped by keyboard and screen readers.
        pic = (f'  <a class="post__thumb" href="/blog/{p["slug"]}/" tabindex="-1" aria-hidden="true">'
               f'<img src="{thumb}" alt="{e(p["title"])}" width="480" height="252"'
               f'{"" if i < 2 else " loading=" + chr(34) + "lazy" + chr(34)} decoding="async"></a>\n') if thumb else ""
        items.append(
            f'<li class="post{" post--thumb" if thumb else ""}" data-topic="{p["topic"]}">\n'
            f'  <time class="post__date" datetime="{p["date"]}">{_short_date(p["date"])}</time>\n'
            + pic +
            '  <div>\n'
            f'    <h2><a href="/blog/{p["slug"]}/">{e(p["title"])}</a></h2>\n'
            f'    <p>{e(p["summary"])}</p>\n'
            f'    <p class="post__meta">{TOPICS[p["topic"]]} · {reading_minutes(p)} min read</p>\n'
            '  </div>\n'
            '</li>')
    return _indent("\n".join(items), 6)


def _topic_chips(posts):
    """Filter buttons for the topics that have posts; script.js makes them work. Hidden with one topic."""
    used = [k for k in TOPICS if any(p["topic"] == k for p in posts)]
    if len(used) < 2:
        return ""
    chips = ['<li><button type="button" data-topic="" aria-pressed="true">All</button></li>']
    chips += [f'<li><button type="button" data-topic="{k}" aria-pressed="false">{TOPICS[k]}</button></li>'
              for k in used]
    return ('    <ul class="chips" data-topic-filter aria-label="Show articles about" hidden>\n'
            + "\n".join(f"      {c}" for c in chips) + "\n    </ul>\n")


def _tool_card(post):
    tool = _post_tool(post)
    if not tool:
        return ""
    name, path, label, short = tool
    action = "Open the converter" if path == CONVERTER["path"] else f"Get {name}"
    # A fix for an annoyance (apps and extensions); a web tool is simply something to try.
    kicker = "Try it" if label in ("Web app", CONVERTER["label"]) else "The one-click fix"
    return ('<aside class="toolcard" aria-label="The tool for this">\n'
            f'  <div><p class="toolcard__kicker">{kicker} · {label}</p>\n'
            f'  <p class="toolcard__name">{e(name)}</p>\n'
            f'  <p>{e(short)}</p></div>\n'
            f'  <a class="button" href="{path}">{e(action)}</a>\n'
            '</aside>')


def _article_body(post):
    """The post's text, with the tool card placed just before its second heading (or at the end)."""
    body = render_article(post["body"])
    card = _tool_card(post)
    heads = [m.start() for m in re.finditer(r"<h2 ", body)]
    if card and len(heads) >= 2:
        return body[:heads[1]] + card + "\n" + body[heads[1]:]
    return body + ("\n" + card if card else "")


def _more_posts(post, posts):
    others = [p for p in posts_newest_first(posts) if p["slug"] != post["slug"]][:MORE_POSTS]
    if not others:
        return ""
    items = "\n".join(f'        <li><a href="/blog/{p["slug"]}/">{e(p["title"])}</a></li>' for p in others)
    return ('    <section aria-labelledby="more-posts-title" class="more-posts">\n'
            '      <h2 id="more-posts-title">More from the blog</h2>\n'
            f'      <ul>\n{items}\n      </ul>\n'
            '    </section>\n')


HOME_POSTS = 3  # newest articles on the home page


def _home_posts(posts):
    """Home page: the newest articles as small cards. Nothing when there are no posts yet."""
    newest = posts_newest_first(posts)[:HOME_POSTS]
    if not newest:
        return ""
    cards = []
    for p in newest:
        thumb = _post_cover(p, "thumb.webp")
        # the title sits right next to it in the same link, so screen readers skip the picture
        pic = (f'          <img src="{thumb}" alt="{e(p["title"])}" aria-hidden="true" width="480" height="252" '
               'loading="lazy" decoding="async">\n' if thumb else "")
        cards.append(
            '        <li class="home-post">\n'
            f'          <a href="/blog/{p["slug"]}/">\n'
            + ("  " + pic if pic else "") +
            f'            <span class="home-post__title">{e(p["title"])}</span>\n'
            '          </a>\n'
            f'          <p class="post__meta"><time datetime="{p["date"]}">{_short_date(p["date"])}</time>'
            f' · {TOPICS[p["topic"]]} · {reading_minutes(p)} min read</p>\n'
            '        </li>')
    return ('    <section aria-labelledby="blog-title">\n'
            '      <div class="section-head">\n'
            '        <h2 id="blog-title">From the blog</h2>\n'
            '        <a href="/blog/">All articles</a>\n'
            '      </div>\n'
            '      <ul class="home-posts">\n' + "\n".join(cards) + '\n      </ul>\n'
            '    </section>\n\n')


def _from_the_blog(slug, posts):
    """On a tool page: articles about that tool."""
    mine = [p for p in posts_newest_first(posts) if p.get("tool") == slug]
    if not mine:
        return ""
    items = "\n".join(f'        <li><a href="/blog/{p["slug"]}/">{e(p["title"])}</a></li>' for p in mine)
    return ('\n\n    <section aria-labelledby="from-blog-title" class="more-posts">\n'
            '      <h2 id="from-blog-title">From the blog</h2>\n'
            f'      <ul>\n{items}\n      </ul>\n'
            '    </section>')


FAQ_CONVERTER_KEY = "currency-converter"
FAQ_HEADINGS = {"about": "Questions about Mogdho Paul"}


def _faq_items(content, page):
    """The questions for a page (content/faq.json): the About page, a tool page or the converter."""
    if page == "services":
        return content["services"]["faq"]
    faq = content.get("faq") or {}
    if page == "about":
        return faq.get("about", [])
    key = page[5:] if page.startswith("tool:") else FAQ_CONVERTER_KEY if page == "converter" else None
    return faq.get("tools", {}).get(key, []) if key else []


def _profile_link(profile):
    """A footer profile link: a round icon that opens out to show the name (icons/<label>.svg when there is one)."""
    icon = f"icons/{profile['label'].lower()}.svg"
    mark = (f'<span class="profile-links__icon" style="--icon: url(/{icon}{_version(icon)})" aria-hidden="true"></span>'
            if (ROOT / icon).exists() else "")
    return (f'<li><a href="{e(profile["url"])}" rel="me">{mark}'
            f'<span class="profile-links__name">{e(profile["label"])}</span></a></li>')


def _check_faq_tools(faq):
    for key in faq.get("tools", {}):
        if key not in TOOLS and key != FAQ_CONVERTER_KEY:
            raise ContentError(f"faq.tools: there is no tool page called {key!r}")


def faq_section(items, heading="Questions"):
    """Questions that fold open (<details>), so they work without JavaScript."""
    if not items:
        return ""
    entries = "\n".join(
        '      <details class="faq__item">\n'
        f'        <summary>{e(item["q"], quote=False)}</summary>\n'
        f'        <div class="faq__answer">\n{_indent(render_text(item["a"]), 10)}\n        </div>\n'
        '      </details>' for item in items)
    return ('\n\n    <section class="faq" aria-labelledby="faq-title">\n'
            f'      <h2 id="faq-title">{e(heading, quote=False)}</h2>\n{entries}\n'
            '    </section>')


def plain_text(text):
    """Content text as plain words for structured data: links keep only their words, **bold**, _em_ and
    `code` lose their marks, and paragraphs join into one line."""
    text = LINK.sub(r"\1", text)
    text = re.sub(r"\*\*(.+?)\*\*|`([^`]+)`|(?<!\w)_(.+?)_(?!\w)", lambda m: next(g for g in m.groups() if g), text)
    return " ".join(p.strip() for p in re.split(r"\n\s*\n", text) if p.strip())


def faq_jsonld(items):
    """The same questions as structured data, with plain-text answers."""
    if not items:
        return None
    return {"@context": "https://schema.org", "@type": "FAQPage",
            "mainEntity": [{"@type": "Question", "name": item["q"],
                            "acceptedAnswer": {"@type": "Answer", "text": plain_text(item["a"])}} for item in items]}


SERVICE_PARTS = (("problem", "The problem"), ("work", "What I do"), ("result", "What you get"))


WEB3FORMS_URL = "https://api.web3forms.com/submit"
WEB3FORMS_KEY = "14347dd3-ecd3-4ba4-a9f7-9bee6e5f161b"  # public by design: it only lets forms send to Mogdho's inbox
AUDIT_CTA_AFTER = 2  # the "Get a free audit" button sits under the second group
CHECK_ICON = ('<svg class="checks__icon" viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" '
              'stroke-width="3" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">'
              '<path d="M4 12l5 5L20 6"/></svg>')


def _service_tiles(group):
    """Each service as a tile: its name and one line, with the full story folded under "How I do it"."""
    tiles = []
    for s in group["services"]:
        parts = "\n".join(f'      <p><span class="service__label">{label}<span class="visually-hidden">:</span></span> '
                          f'{inline(s[key])}</p>'
                          for key, label in SERVICE_PARTS)
        tiles.append(f'  <article class="service" id="{s["id"]}">\n'
                     f'    <h3>{e(s["name"], quote=False)}</h3>\n'
                     f'    <p class="service__short">{inline(s["short"])}</p>\n'
                     '    <details class="service__more">\n'
                     '      <summary>How I do it</summary>\n'
                     f'{parts}\n'
                     '    </details>\n'
                     '  </article>')
    return "\n".join(tiles)


def _service_groups(services):
    sections = []
    for n, g in enumerate(services["groups"], 1):
        lead = n == 1
        tag = '<span class="service-group__tag">Main focus</span>' if lead else ""
        cta = ('\n  <p class="service-group__cta"><a class="button" href="#audit">Get a free audit</a></p>'
               if n == AUDIT_CTA_AFTER else "")
        sections.append(
            f'<section class="service-group{" service-group--lead" if lead else ""}" id="{g["id"]}" '
            f'aria-labelledby="{g["id"]}-title">\n'
            f'  <div class="service-group__head"><span class="service-group__num" aria-hidden="true">{n:02d}</span>'
            f'<h2 id="{g["id"]}-title">{e(g["heading"], quote=False)}</h2>{tag}</div>\n'
            f'  <div class="service-grid">\n{_indent(_service_tiles(g), 2)}\n  </div>{cta}\n'
            '</section>')
    return _indent("\n\n".join(sections), 4)


def _audit_section(services, site):
    """The free audit offer and its form. Web3Forms emails each request to Mogdho. With JavaScript, script.js
    sends it in the background (data-audit-form); without it, the form posts straight to Web3Forms."""
    audit = services["audit"]
    points = "\n".join(f"          <li>{inline(p)}</li>" for p in audit["points"])
    topics = "\n".join(f'          <label class="tag"><input type="checkbox" name="services" value="{e(s["name"])}">'
                       f'<span>{e(s["name"], quote=False)}</span></label>'
                       for g in services["groups"] for s in g["services"])
    return f'''
    <section class="audit" id="audit" aria-labelledby="audit-title">
      <div class="audit__offer">
        <h2 id="audit-title">{e(audit["heading"], quote=False)}</h2>
        <p>{inline(audit["lead"])}</p>
        <ul>
{points}
        </ul>
        <p>Prefer chatting? <a href="{e(site["contact"]["whatsapp"])}">Message me on WhatsApp</a>
          or <a href="mailto:{e(site["contact"]["email"])}">send an email</a>.</p>
      </div>
      <form class="audit__form" action="{WEB3FORMS_URL}" method="post" data-audit-form>
        <input type="hidden" name="access_key" value="{WEB3FORMS_KEY}">
        <input type="hidden" name="subject" value="New SEO audit request from mogdhopaul.com">
        <input type="hidden" name="from_name" value="mogdhopaul.com">
        <input type="checkbox" name="botcheck" hidden>
        <label for="audit-name">Your name</label>
        <input id="audit-name" type="text" name="name" autocomplete="name" required>
        <label for="audit-email">Email</label>
        <input id="audit-email" type="email" name="email" autocomplete="email" required>
        <label for="audit-website">Website address</label>
        <input id="audit-website" type="text" name="website" placeholder="yoursite.com" inputmode="url" autocomplete="url" required>
        <fieldset class="audit__topics" data-tag-picker>
          <legend>What do you need help with? <span class="audit__optional">(optional)</span></legend>
{topics}
        </fieldset>
        <label for="audit-message">Anything else? <span class="audit__optional">(optional)</span></label>
        <textarea id="audit-message" name="message" rows="3"></textarea>
        <p class="audit__actions"><button class="button" type="submit">Send my audit request</button></p>
        <div class="progress" data-audit-progress role="progressbar" aria-label="Sending" hidden><span></span></div>
        <p class="audit__status" data-audit-status aria-live="polite"></p>
        <p class="audit__note">Your details are only used to reply to you.</p>
      </form>
    </section>'''


def _reviews(reviews):
    """Real reviews only (content.py refuses sample text). Nothing at all while there are none."""
    if not reviews:
        return ""
    items = []
    for r in reviews:
        extra = " · ".join(e(r[k], quote=False) for k in ("price", "dates") if r.get(k))
        source = f' <a href="{e(r["source"])}">See it where it was posted</a>' if r.get("source") else ""
        items.append(
            '      <figure class="review">\n'
            f'        <blockquote><p>{inline(r["quote"])}</p></blockquote>\n'
            f'        <figcaption><strong>{e(r["name"], quote=False)}</strong> · {e(r["field"], quote=False)} · '
            f'{e(r["project"], quote=False)}{" · " + extra if extra else ""}{source}</figcaption>\n'
            '      </figure>')
    return ('\n\n    <section class="reviews" aria-labelledby="reviews-title">\n'
            '      <h2 id="reviews-title">What clients say</h2>\n' + "\n".join(items) + '\n    </section>')


def services_jsonld(services):
    """The services as an offer catalogue. A Service (not ProfessionalService, which is a local-business type
    where provider isn't allowed). No review markup: Google ignores reviews a business marks up about itself."""
    offers = [{"@type": "Offer", "itemOffered": {
                  "@type": "Service", "name": s["name"], "description": plain_text(s["work"]),
                  "url": f"{SITE}/services/#{s['id']}"}}
              for g in services["groups"] for s in g["services"]]
    return {"@context": "https://schema.org", "@type": "Service", "name": "SEO services by Mogdho Paul",
            "serviceType": "Search engine optimization", "url": f"{SITE}/services/", "provider": AUTHOR,
            "areaServed": "Worldwide",
            "hasOfferCatalog": {"@type": "OfferCatalog", "name": "SEO services", "itemListElement": offers}}


def _services_page(services, site):
    case = services["case_study"]
    return _template("services").substitute(
        shift_heading=e(services["shift"]["heading"], quote=False), shift_text=inline(services["shift"]["text"]),
        groups=_service_groups(services),
        steps="\n".join(f'      <li><b>{e(s["title"], quote=False)}</b> {inline(s["text"])}</li>'
                        for s in services["steps"]),
        case_heading=e(case["heading"], quote=False), case_text=inline(case["text"]),
        case_points="\n".join(f"        <li>{CHECK_ICON}{inline(p)}</li>" for p in case["points"]),
        reviews=_reviews(services["reviews"]), audit=_audit_section(services, site),
        faq=faq_section(services["faq"]))


def _services_cover(services):
    badges = "".join(f"<li>{e(b, quote=False)}</li>" for b in services["badges"])
    return _indent(
        '<div class="cover__body">\n'
        '  <div>\n'
        '    <h1 class="cover__name">SEO services</h1>\n'
        '    <p class="cover__lead">Get found on Google, and inside the answers people get from ChatGPT, '
        'Gemini and Copilot.</p>\n'
        '    <p class="cover__actions"><a class="button" href="#audit">Get a free SEO audit</a></p>\n'
        f'    <ul class="badges">{badges}</ul>\n'
        '  </div>\n'
        '</div>', 6)


def _post_cover(post, name="og.jpg"):
    """Path of the post's own image (made by scripts/post_images.py), or None if it hasn't been made."""
    rel = f"blog/{post['slug']}/{name}"
    return f"/{rel}{_version(rel)}" if (ROOT / rel).exists() else None


def _post_image(post, fallback):
    """A post shares its own cover image; without one, its tool's card; without that, the fallback."""
    if _post_cover(post):
        return f"{SITE}{_post_cover(post)}"
    tool = _post_tool(post)
    if tool:
        og = tool[1].strip("/") + "/og.jpg"
        if (ROOT / og).exists():
            return f"{SITE}/{og}{_version(og)}"
    return fallback


def _og_image(rel, fallback):
    """The page's own share card (<folder>/og.jpg) if it has one, otherwise the portrait."""
    og = rel.removesuffix("index.html") + "og.jpg"
    return f"{SITE}/{og}{_version(og)}" if (ROOT / og).exists() else fallback


def _og_image_details(rel, title):
    """Size and description of the share image. Cards are always 1200x630; the size lets apps show the
    preview the first time a link is shared, before they've fetched the picture."""
    if not (ROOT / (rel.removesuffix("index.html") + "og.jpg")).exists():
        return {"image_size": "", "image_alt": "Portrait of Mogdho Paul"}
    return {"image_size": "".join(f'  <meta property="og:image:{k}" content="{val}">\n' for k, val in
                                  (("type", "image/jpeg"), ("width", 1200), ("height", 630))),
            "image_alt": e(f"Share card: {title.removesuffix(' | Mogdho Paul')}")}


def _meta(page, site, v="", photos=None, posts=None):
    profiles = [p["url"] for p in site["profiles"]]
    if page.startswith("post:"):
        post = next(p for p in posts if p["slug"] == page[5:])
        url = f"{SITE}/blog/{post['slug']}/"
        article = {
            "@context": "https://schema.org", "@type": "BlogPosting", "headline": post["title"],
            "description": post["summary"], "url": url, "mainEntityOfPage": url,
            "datePublished": post["date"], "dateModified": post.get("updated") or post["date"],
            "author": AUTHOR, "publisher": AUTHOR, "inLanguage": "en",
            "articleSection": TOPICS[post["topic"]], "wordCount": word_count(post["answer"] + " " + post["body"]),
            "image": _post_image(post, f"{SITE}/mogdhopaul.jpeg{v}"),
        }
        tool = _post_tool(post)
        if tool:
            article["about"] = {"@type": "SoftwareApplication" if tool[1] != CONVERTER["path"] else "WebApplication",
                                "name": tool[0], "url": f"{SITE}{tool[1]}"}
        crumbs = _breadcrumbs([("Blog", "/blog/"), (post["title"], f"/blog/{post['slug']}/")])
        title = post.get("seo_title") or post["title"]
        return (f"{title} | Mogdho Paul", f"{post['summary']} By Mogdho Paul.", "article",
                _jsonld(article) + _jsonld(crumbs))
    if page == "blog":
        blog = {"@context": "https://schema.org", "@type": "Blog", "name": "Mogdho Paul's blog",
                "url": f"{SITE}/blog/", "author": AUTHOR, "inLanguage": "en",
                "blogPost": [{"@type": "BlogPosting", "headline": p["title"], "url": f"{SITE}/blog/{p['slug']}/",
                              "datePublished": p["date"], "author": AUTHOR} for p in posts_newest_first(posts)]}
        return ("Blog: Plain Fixes for Windows, Chrome & Money | Mogdho Paul",
                "Short how-to articles by Mogdho Paul: plain fixes for everyday annoyances on Windows and in Chrome, "
                "and for sending money home to Bangladesh.", "website",
                _jsonld(blog) + _jsonld(_breadcrumbs([("Blog", "/blog/")])))
    if page.startswith("tool:"):
        slug = page[5:]
        tool = TOOLS[slug]
        app = {
            "@context": "https://schema.org", "@type": "SoftwareApplication", "name": tool["name"],
            "url": f"{SITE}/{slug}/", "description": tool["description"],
            "operatingSystem": KINDS[tool["kind"]]["os"], "applicationCategory": KINDS[tool["kind"]]["category"],
            ("installUrl" if tool["kind"] == "web" else "downloadUrl"): download_url(tool),
            "isAccessibleForFree": True, "offers": FREE, "author": AUTHOR,
        }
        if tool.get("screenshot"):
            app["screenshot"] = f"{SITE}{tool['screenshot']}"
        crumbs = _breadcrumbs([("Projects", "/projects/"), (tool["name"], f"/{slug}/")])
        return tool["title"], tool["description"], "website", _jsonld(app) + _jsonld(crumbs)
    if page == "home":
        person = {
            "@context": "https://schema.org", "@type": "Person", "name": "Mogdho Paul",
            "url": f"{SITE}/", "image": f"{SITE}/mogdhopaul.jpeg{v}",
            "jobTitle": "Developer & SEO Specialist", "description": site["identity"],
            "nationality": {"@type": "Country", "name": "Bangladesh"},
            "homeLocation": {"@type": "Country", "name": "Bangladesh"},
            "email": f"mailto:{site['contact']['email']}",
            "knowsAbout": ["Web Development", "Search Engine Optimization", "Workflow Automation", "JavaScript",
                           "AutoHotkey", "Video Editing", "Premiere Pro", "After Effects", "Travel Photography"],
            "sameAs": profiles,
        }
        return ("Mogdho Paul — Developer & SEO Specialist from Bangladesh", site["identity"], "profile", _jsonld(person))
    if page == "about":
        about = {"@context": "https://schema.org", "@type": "ProfilePage", "url": f"{SITE}/about/",
                 "name": "About Mogdho Paul",
                 "mainEntity": {"@type": "Person", "name": "Mogdho Paul", "url": f"{SITE}/"}}
        return ("About Mogdho Paul — Developer from Bangladesh",
                "The story of Mogdho Paul: growing up in Brahmanbaria and Dhaka, learning SEO and web development, "
                "and travelling with a camera.", "profile", _jsonld(about))
    if page == "converter":
        app = {"@context": "https://schema.org", "@type": "WebApplication", "name": "Leu and euro to taka converter",
               "url": f"{SITE}/currency-converter/", "applicationCategory": "FinanceApplication",
               "operatingSystem": "Any", "isAccessibleForFree": True, "offers": FREE, "author": AUTHOR}
        crumbs = _breadcrumbs([("Currency converter", "/currency-converter/")])
        return ("RON & EUR to BDT Converter, 2.5% Incentive | Mogdho Paul",
                "Convert Romanian leu (RON) or euro (EUR) to Bangladeshi taka (BDT) at today's rate, with the 2.5% "
                "remittance incentive. Free tool by Mogdho Paul.", "website", _jsonld(app) + _jsonld(crumbs))
    if page == "services":
        return ("SEO Services: Get Found on Google and in AI Answers | Mogdho Paul",
                "SEO, AEO and GEO by Mogdho Paul: get your website found on Google and quoted in ChatGPT, Gemini, "
                "Copilot and Google AI Overviews.", "website",
                _jsonld(_breadcrumbs([("Services", "/services/")])))  # the services themselves: see build()
    if page == "projects":
        return ("Free Windows Apps, Chrome Extensions & Web Tools | Mogdho Paul",
                "Free tools by Mogdho Paul: AlwaysNumLock, Copilot2Gemini, Capslock-CopyPaste, NN-tab, ytModify, "
                "a RON and EUR to BDT converter and more.", "website", "")
    return ("Travel Photos by Mogdho Paul",
            "Travel photos by Mogdho Paul: old towns, cities and quiet places, each stamped with where and when it "
            "was taken.", "website", _jsonld(_gallery(photos or [])))


def public_place(place):
    """The place as search engines see it. Parts the site keeps out of its search data (see
    IDENTITY_BANNED, e.g. the city Mogdho Paul lives in) are left out: "Bucharest, Romania" -> "Romania"."""
    parts = [p.strip() for p in (place or "").split(",") if p.strip() and not IDENTITY_BANNED.search(p)]
    return ", ".join(parts) or None


def _gallery(photos):
    """Photos page structured data: each photo with its date, place and credit, for image search."""
    images = []
    for p in newest_first(photos):
        place = public_place(p.get("place"))
        img = {
            "@type": "ImageObject",
            "contentUrl": f"{SITE}{p['src']}", "thumbnailUrl": f"{SITE}{p['thumb']}",
            "url": f"{SITE}/photos/#photo-{p['id']}",
            "name": alt_text({**p, "place": place}), "dateCreated": p["date"],
            "width": p["width"], "height": p["height"],
            "creator": AUTHOR, "creditText": "Mogdho Paul", "copyrightNotice": "© Mogdho Paul",
        }
        if place:
            img["contentLocation"] = {"@type": "Place", "name": place}
        images.append(img)
    return {"@context": "https://schema.org", "@type": "ImageGallery", "url": f"{SITE}/photos/",
            "name": "Travel photos by Mogdho Paul", "author": AUTHOR, "image": images}


def ai_prompts(slug, tool):
    """Two prompts a visitor can paste into their own AI: one for any chat (explain it and guide me
    step by step) and one for AI agents that can set the app up on the PC. Both carry the facts, so
    a chat that can't open web pages still answers correctly. Empty when the tool has no facts yet."""
    ai = AI_FACTS.get(slug)
    if not ai or tool.get("discontinued"):
        return None
    name, page = tool["name"], f"{SITE}/{slug}/"
    link = "Open the app" if tool["kind"] == "web" else "Official download"
    facts = "\n".join(f"- {line}" for line in [
        *ai["facts"],
        f"{link}: {download_url(tool)}",
        f"Its page: {page}",
    ])
    rules = ("Use only the facts below (and its page, if you can open it). If something isn't covered, "
             "say you're not sure instead of guessing. Reply in the language I write in.")
    guide = (f"I'd like your help with {name}, a free app by Mogdho Paul. {rules}\n\n"
             f"About {name}:\n{facts}\n\n"
             "Please:\n"
             f"1. In two or three sentences, tell me what {name} does and whether it suits me. "
             "Ask what I'd mainly use it for.\n"
             "2. Then guide me through setting it up, one step at a time. Wait for me to say \"done\" "
             "before the next step.\n"
             "3. After that, answer my questions.")
    if not ai.get("agent_steps"):  # browser tools: a click in the browser is always needed
        return guide, None
    steps = "\n".join(f"{n}. {s}" for n, s in enumerate(ai["agent_steps"], 1))
    agent = (f"You are an AI agent that can run commands on my Windows PC. Please set up {name}, "
             f"a free app by Mogdho Paul, for me. {rules}\n\n"
             f"About {name}:\n{facts}\n\n"
             "Rules:\n"
             "- Show me each command and wait for my OK before you run it.\n"
             "- Download only from the official link above, nowhere else.\n"
             "- After downloading, show me the file's size and its SHA-256 hash.\n"
             "- Don't change security settings, and don't turn off SmartScreen or antivirus.\n"
             + "".join(f"- {r}\n" for r in ai.get("agent_rules", []))
             + f"\nSteps:\n{steps}")
    return guide, agent


def _ask_ai(slug, tool):
    """The "Ask your AI" section on a tool page: two tabs, each with a Copy prompt button. The prompt
    itself is folded away under "See what's in the prompt", for anyone who wants to check it first.
    Without JavaScript both panels are shown one under the other."""
    prompts = ai_prompts(slug, tool)
    if not prompts:
        return ""
    guide, agent = prompts
    panels = [("guide", "Guide me", "For any AI chat, free or paid: it explains the app and walks you through it.", guide)]
    if agent:
        panels.append(("agent", "Set it up for me", "For AI agents that can work on your PC, such as Claude Code, "
                       "Codex or Gemini CLI. It asks before every step.", agent))
    tabs = "\n".join(
        f'        <button type="button" role="tab" id="ai-tab-{key}" aria-controls="ai-{key}" '
        f'aria-selected="{"true" if i == 0 else "false"}"{"" if i == 0 else " tabindex=\"-1\""}>{label}</button>'
        for i, (key, label, _, _) in enumerate(panels))
    blocks = "\n".join(
        f'      <div class="ask-ai__panel" role="tabpanel" id="ai-{key}" aria-labelledby="ai-tab-{key}">\n'
        f'        <h3 class="ask-ai__label">{label}</h3>\n'
        f'        <p class="muted">{note}</p>\n'
        f'        <p class="ask-ai__actions"><button class="button" type="button" data-copy-prompt>Copy prompt</button>'
        f' <span class="ask-ai__status" aria-live="polite"></span></p>\n'
        '        <details class="ask-ai__peek">\n'
        '          <summary>See what’s in the prompt</summary>\n'
        f'          <pre class="ask-ai__prompt">{e(text)}</pre>\n'
        '        </details>\n'
        '      </div>'
        for key, label, note, text in panels)
    return (
        '    <section aria-labelledby="ai-title" class="ask-ai" data-ask-ai>\n'
        '      <h2 id="ai-title">Ask your AI</h2>\n'
        f'      <p>Copy this into ChatGPT, Gemini, Claude or any AI chat. It will explain {e(tool["name"])} and '
        'walk you through setting it up, one step at a time, in your own language.</p>\n'
        + (('      <div class="ask-ai__tabs" role="tablist" aria-label="Kind of AI" hidden>\n'
            f'{tabs}\n'
            '      </div>\n') if len(panels) > 1 else '')
        + f'{blocks}\n'
        '    </section>\n'
    )


def _main_block(page, content):
    site, projects, posts = content["site"], content["projects"], content["posts"]
    if page.startswith("post:"):
        post = next(p for p in posts if p["slug"] == page[5:])
        answer = (f'<div class="answer"><p class="answer__label">Short answer</p>\n<p>{inline(post["answer"])}</p></div>\n'
                  if post["answer"].strip() else "")
        cover = _post_cover(post)
        figure = (f'<figure class="post-cover"><img src="{cover}" alt="{e(post["title"])}, by Mogdho Paul" '
                  'width="1200" height="630" fetchpriority="high"></figure>\n') if cover else ""
        return _template("post").substitute(
            article=_indent(figure + answer + _article_body(post), 6), more=_more_posts(post, posts))
    if page == "blog":
        items = _post_items(posts) or '      <li class="empty-note">The first articles are on their way.</li>'
        return _template("blog").substitute(chips=_topic_chips(posts), posts=items)
    if page.startswith("tool:"):
        slug = page[5:]
        tool = TOOLS[slug]
        fields = {"button": download_button(tool), "repo": e(tool["repo"]), "name": e(tool["name"]),
                  "file": e(tool.get("file", "")), "folder": e(tool.get("file", "").removesuffix(".zip"))}
        # Chrome extensions share the same "add it to Chrome" and "update or remove" sections.
        for key in ("install", "remove"):
            fields[key] = (_template(f"tools/_chrome-{key}").substitute(fields).strip()
                           if tool["kind"] == "chrome" else "")
        fields["ai"] = _ask_ai(slug, tool)
        return (_template(f"tools/{slug}").substitute(fields).rstrip("\n") + faq_section(_faq_items(content, page))
                + _from_the_blog(slug, posts) + _related(f"/{slug}/"))
    photos = newest_first(content["photos"])
    if page == "home":
        return _template("home").substitute(
            photos=render_items(photos, STRIP_COUNT, eager=3, link="/photos/"),
            lead=inline(site["home"]["lead"]),
            intro=_indent(render_text(site["home"]["text"]), 8),
            skills=_skills(site["skills"]),
            projects=_project_items([p for p in projects if p["featured"]], 8, home=True),
            blog=_home_posts(posts),
            video=_indent(render_text(site["home"]["video"]), 8),
        )
    if page == "about":
        sections = "\n\n".join(f"<h2>{html.escape(s['heading'], quote=False)}</h2>\n{render_text(s['text'])}"
                               for s in site["about"]["sections"])
        faq = faq_section(_faq_items(content, page), FAQ_HEADINGS["about"])
        return _template("about").substitute(sections=_indent(sections, 6) + _indent(faq, 2))
    if page == "converter":
        page_html = _template("converter").substitute(js_v=_version("currency-converter/converter.js"))
        return (page_html.rstrip("\n") + faq_section(_faq_items(content, page))
                + _from_the_blog("currency-converter", posts) + _related(CONVERTER["path"]))
    if page == "services":
        return _services_page(content["services"], site)
    if page == "projects":
        return _template("projects").substitute(
            windows=_project_items([p for p in projects if p["group"] == "windows"], 6, home=False),
            extensions=_project_items([p for p in projects if p["group"] == "extensions"], 6, home=False),
            browser=_project_items([p for p in projects if p["group"] == "browser"], 6, home=False),
        )
    return _template("photos").substitute(photos=render_items(photos, None))


# The light/dark switch at the end of the menu. Light is the default; script.js shows the button,
# flips the theme and remembers the choice. Without JavaScript the button stays hidden.
THEME_TOGGLE = "\n".join([
    '<li class="site-nav__theme">',
    '  <button class="theme-toggle" type="button" data-theme-toggle '
    'aria-label="Switch to dark mode">',
    '    <svg class="theme-toggle__moon" viewBox="0 0 24 24" width="18" height="18" fill="currentColor" '
    'aria-hidden="true"><path d="M20.3 14.6A8.5 8.5 0 0 1 9.4 3.7a.7.7 0 0 0-.9-.9 9.9 9.9 0 1 0 12.7 12.7.7.7 0 0 0-.9-.9z"/></svg>',
    '    <svg class="theme-toggle__sun" viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" '
    'stroke-width="2" stroke-linecap="round" aria-hidden="true"><circle cx="12" cy="12" r="4.2" fill="currentColor"/>'
    '<path d="M12 2.5v2.2M12 19.3v2.2M2.5 12h2.2M19.3 12h2.2M5.3 5.3l1.5 1.5M17.2 17.2l1.5 1.5M5.3 18.7l1.5-1.5M17.2 6.8l1.5-1.5"/></svg>',
    '    <span class="theme-toggle__to-dark" aria-hidden="true">Dark</span>'
    '<span class="theme-toggle__to-light" aria-hidden="true">Light</span>'
    '<span class="theme-toggle__to-sage" aria-hidden="true">Sage</span>',
    '  </button>',
    '</li>'])


def _nav(path):
    """The main menu: the main pages, then a "More" dropdown. A plain <details> menu, so it opens
    without JavaScript; script.js only closes it on an outside click or Escape."""
    def current(href):
        if href == path:
            return ' aria-current="page"'
        return ' aria-current="true"' if href != "/" and path.startswith(href) else ""  # e.g. Blog on a post
    items = [f'<li><a href="{href}"{current(href)}>{label}</a></li>' for href, label in NAV]
    inside = any(current(href) for href, _ in MORE)  # e.g. a blog post, now that Blog is in More
    links = [f'      <li><a href="{href}"{current(href)}>{label}</a></li>' for href, label in MORE]
    items.append("\n".join([
        f'<li class="site-nav__more{" is-current" if inside else ""}">',
        '  <details>',
        '    <summary><span>More</span></summary>',
        '    <ul class="site-nav__menu">',
        *links,
        '    </ul>',
        '  </details>',
        '</li>']))
    items.append(THEME_TOGGLE)
    return "\n".join(items)


POPUP_FORM = "https://assets.mailerlite.com/jsonp/2766333/forms/203507418593756671/subscribe"


def _newsletter_popup(page):
    """The newsletter popup, only on articles and project pages. script.js opens it once per device."""
    if not (page.startswith(("post:", "tool:")) or page in ("projects", "converter")):
        return ""
    return f"""
  <dialog class="nl-popup" aria-labelledby="nlp-title" data-newsletter-popup>
    <div class="nl-popup__card">
      <button class="nl-popup__close" type="button" aria-label="Close" data-popup-close>&times;</button>
      <p class="nl-popup__kicker">From Mogdho &middot; weekly</p>
      <h2 id="nlp-title">The tricks I&rsquo;d tell a friend</h2>
      <p class="nl-popup__lead">Every week, the things that made my days easier: a tool, a shortcut, a money tip. Short enough for a coffee break.</p>
      <form class="newsletter__form" action="{POPUP_FORM}" method="post" data-newsletter>
        <label class="visually-hidden" for="nlp-email">Email address</label>
        <div class="newsletter__row">
          <input id="nlp-email" type="email" name="fields[email]" placeholder="you@example.com" autocomplete="email" required>
          <input type="hidden" name="ml-submit" value="1">
          <input type="hidden" name="anticsrf" value="true">
          <button class="button" type="submit">Count me in</button>
        </div>
        <p class="newsletter__note" aria-live="polite" data-newsletter-status>No spam, ever. Leave with one click.</p>
      </form>
    </div>
  </dialog>
"""


def build(root=None):
    """All pages as {relative path: html}. Raises ContentError if the content breaks a rule."""
    base = _template("base") if root is None or Path(root) == ROOT else None
    parts = page_parts(root)
    base = base or Template((Path(root) / "templates" / "base.html").read_text(encoding="utf-8"))
    return {rel: base.substitute({k: v for k, v in f.items() if not k.startswith("raw_")}) for rel, f in parts.items()}


def page_parts(root=None):
    """Every page's parts, as filled into templates/base.html: {relative path: {field: value}}. The Astro
    build (web/) renders pages from these, so both builds share one source of content and rules.
    raw_title and raw_description are the same text before HTML escaping, for Astro to escape itself."""
    global ROOT
    if root is not None and Path(root) != ROOT:
        saved, ROOT = ROOT, Path(root)
        try:
            return page_parts()
        finally:
            ROOT = saved
    content = load_content(ROOT)
    site, posts = content["site"], content["posts"]
    _check_post_tools(posts)
    _check_faq_tools(content["faq"])
    profiles = _indent("\n".join(_profile_link(p) for p in site["profiles"]), 8)
    v = _portrait_version()
    portrait = f"{SITE}/mogdhopaul.jpeg{v}"
    css_v, js_v = _version("style.css"), _version("script.js")
    pages = {}
    for rel, page in {**PAGES, **post_pages(posts)}.items():
        title, description, og_type, jsonld = _meta(page, site, v, content["photos"], posts)
        if page == "services":
            jsonld = _jsonld(services_jsonld(content["services"])) + jsonld
        faq = faq_jsonld(_faq_items(content, page))
        if faq:
            jsonld += _jsonld(faq)
        path = "/" + rel.removesuffix("index.html")
        fallback = (_post_image(next(p for p in posts if p["slug"] == page[5:]), portrait)
                    if page.startswith("post:") else portrait)
        pages[rel] = dict(
            raw_title=title, raw_description=description,
            title=e(title), description=e(description), canonical=f"{SITE}{path}", og_type=og_type,
            jsonld=jsonld, cover_class="" if page == "home" else " cover--short", nav=_indent(_nav(path), 12),
            css_v=css_v, js_v=js_v, image=_og_image(rel, fallback), **_og_image_details(rel, title),
            cover=_services_cover(content["services"]) if page == "services" else _cover(page, site, v, posts),
            main=_main_block(page, content).rstrip("\n"), whatsapp=e(site["contact"]["whatsapp"]),
            email=e(site["contact"]["email"]), profiles=profiles, popup=_newsletter_popup(page),
        )
    return pages


def post_pages(posts):
    return {f"blog/{p['slug']}/index.html": f"post:{p['slug']}" for p in posts}


def llms_txt(content):
    """llms.txt: the site in plain Markdown for AI tools (https://llmstxt.org). Written from the same
    content as the pages, so it never says anything the site doesn't."""
    site, posts = content["site"], content["posts"]

    def link(name, path, note):
        return f"- [{name}]({SITE}{path}): {' '.join(plain_text(note).split())}"

    def page(name, path, key):
        return link(name, path, _meta(key, site, "", content["photos"], posts)[1])

    tools = [link(t["name"], f"/{slug}/", t["description"]) for slug, t in TOOLS.items() if not t.get("discontinued")]
    contact = site["contact"]
    sections = [
        ("Main pages", [page("About", "/about/", "about"), page("Services", "/services/", "services"),
                        page("Projects", "/projects/", "projects"), page("Blog", "/blog/", "blog"),
                        page("Photos", "/photos/", "photos")]),
        ("SEO services", [link(s["name"], f"/services/#{s['id']}", s["short"])
                          for g in content["services"]["groups"] for s in g["services"]]),
        ("Free tools", tools + [page(CONVERTER["name"], CONVERTER["path"], "converter")]),
        ("Blog posts", [link(p["title"], f"/blog/{p['slug']}/", p["summary"]) for p in posts_newest_first(posts)]),
        ("Contact and profiles", [f"- [WhatsApp]({contact['whatsapp']}): the quickest way to reach Mogdho Paul",
                                  f"- [Email](mailto:{contact['email']})",
                                  *(f"- [{p['label']}]({p['url']})" for p in site["profiles"])]),
    ]
    about = "\n\n".join(f"**{f['q']}** {plain_text(f['a'])}" for f in content["faq"]["about"])
    return "\n\n".join(["# Mogdho Paul", f"> {site['identity']}", *([about] if about else []),
                        *(f"## {name}\n\n" + "\n".join(lines) for name, lines in sections if lines)]) + "\n"


def sitemap(rels, posts):
    """sitemap.xml for every built page. Dates are given only where they are known: a post's date
    (or its update) and, for the blog page, its newest post."""
    lastmod = {f"blog/{p['slug']}/index.html": p.get("updated") or p["date"] for p in posts}
    if posts:
        lastmod["blog/index.html"] = max(lastmod.values())
    urls = []
    for rel in rels:
        loc = f"{SITE}/" + rel.removesuffix("index.html")
        when = f"\n    <lastmod>{lastmod[rel]}</lastmod>" if rel in lastmod else ""
        urls.append(f"  <url>\n    <loc>{loc}</loc>{when}\n  </url>")
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "\n".join(urls) + "\n</urlset>\n")


def stale_post_folders(root, posts):
    """Folders in blog/ left by deleted posts (only folders holding nothing but a built page)."""
    keep = {p["slug"] for p in posts}
    blog = Path(root) / "blog"
    if not blog.exists():
        return []
    return sorted(d for d in blog.iterdir() if d.is_dir() and d.name not in keep
                  and {f.name for f in d.iterdir()} <= {"index.html", "og.jpg", "thumb.webp"})


def unused_skill_icons(root, site):
    """Icon files no skill uses any more (the default icons are always kept)."""
    keep = {Path(skill_icon_path(i)).name for i in DEFAULT_SKILL_ICONS.values()}
    keep |= {Path(skill_icon_path(it["icon"])).name for g in site["skills"].values() for it in g if it["icon"]}
    folder = Path(root) / SKILL_ICON_DIR
    return sorted(p for p in folder.glob("*") if p.is_file() and p.name not in keep) if folder.exists() else []


def unused_images(root, photos):
    keep = {Path(p[k]).name for p in photos for k in ("src", "thumb")}
    img = Path(root) / "photos" / "img"
    return sorted(p for p in img.glob("*") if p.is_file() and p.name not in keep) if img.exists() else []


# Old addresses that moved: <old folder> -> new path. Each keeps a tiny page that sends visitors (and
# search engines, through the canonical link) on, so old links and bookmarks still work. Not in the sitemap.
REDIRECTS = {"quicknotes": ("/quickocr/", "QuickNotes is now QuickOCR")}


def redirect_page(new_path, note):
    url = f"{SITE}{new_path}"
    return ('<!DOCTYPE html>\n<html lang="en">\n<head>\n  <meta charset="UTF-8">\n'
            f'  <title>{e(note)} | Mogdho Paul</title>\n'
            f'  <meta http-equiv="refresh" content="0; url={new_path}">\n'
            f'  <link rel="canonical" href="{url}">\n'
            '  <meta name="robots" content="noindex">\n</head>\n<body>\n'
            f'  <p>{e(note)}. <a href="{new_path}">Go to the new page</a>.</p>\n</body>\n</html>\n')


def emit_parts(path):
    """Write every page's parts as JSON for the Astro build in web/."""
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(page_parts(), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def main(argv=None):
    ap = argparse.ArgumentParser(description="Build the site pages from content/.")
    ap.add_argument("--emit-parts", metavar="FILE", help="only write every page's parts as JSON (for web/)")
    args = ap.parse_args(argv)
    if args.emit_parts:
        try:
            emit_parts(args.emit_parts)
        except ContentError as exc:
            print(f"Content problem, nothing changed: {exc}", file=sys.stderr)
            return 1
        return 0
    try:
        pages = build(ROOT)
        content = load_content(ROOT)
        photos = content["photos"]
        admin = _admin_page()
    except ContentError as exc:
        print(f"Content problem, nothing changed: {exc}", file=sys.stderr)
        return 1
    if admin is not None:
        (ROOT / "admin" / "index.html").write_text(admin, encoding="utf-8")
    for rel, page in pages.items():
        out = ROOT / rel
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(page, encoding="utf-8")
    for old, (new_path, note) in REDIRECTS.items():
        (ROOT / old).mkdir(exist_ok=True)
        (ROOT / old / "index.html").write_text(redirect_page(new_path, note), encoding="utf-8")
    (ROOT / "sitemap.xml").write_text(sitemap(pages, content["posts"]), encoding="utf-8")
    (ROOT / "llms.txt").write_text(llms_txt(content), encoding="utf-8")
    removed = unused_images(ROOT, photos) + unused_skill_icons(ROOT, content["site"])
    for path in removed:
        path.unlink()
    gone = stale_post_folders(ROOT, content["posts"])
    for folder in gone:
        shutil.rmtree(folder)
    print(f"Built {len(pages)} pages ({len(content['posts'])} blog posts), {len(photos)} photos, "
          f"removed {len(removed)} unused image(s) and {len(gone)} deleted post(s).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
