"""Site content (content/*.json): loading, validation, and turning text into safe HTML.

Text fields are plain paragraphs (blank line = new paragraph) with one link syntax:
[link text](address), where the address is https://, http://, mailto: or a site path (/photos/).
Everything else, including any HTML, is escaped and shown as plain text.
Blog articles (content/posts.json) also allow ## headings, lists, **bold** and `keys`: see render_article.
"""
import html
import json
import re
import unicodedata
from datetime import date
from pathlib import Path

BANNED_NAMES = ("mugdho", "mogdha")
GROUPS = ("windows", "extensions", "browser")
SKILL_GROUPS = ("stack", "tools")
ICON_ID = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*:[a-z0-9]+(-[a-z0-9]+)*$")  # an Iconify icon, saved in skill-icons/
FEATURED_COUNT = 3
LINK = re.compile(r"\[([^\]\n]+)\]\(([^)\s]+)\)")
IMG_PATH = re.compile(r"^/photos/img/[a-z0-9-]+\.(webp|jpg)$")
EMOJI = re.compile("[\U0001F300-\U0001FAFF☀-➿]")
HTML_TAG = re.compile(r"</?[a-z!]", re.I)
BANNED_PHRASES = ("ai-assisted",)
IDENTITY_NAME = "Mogdho Paul"
IDENTITY_BANNED = re.compile(r"video editor|motion designer|bucharest", re.I)
# Blog: topics a post can have, its address (lowercase words joined by -), and the summary length
# that fits in a Google result together with " By Mogdho Paul."
TOPICS = {"windows": "Windows", "chrome": "Chrome", "money": "Money", "automation": "Automation", "seo": "SEO", "other": "Life"}
SLUG = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
SUMMARY_MAX = 140
FAQ_ANSWER_MAX_WORDS = 80
SEO_TITLE_MAX = 56  # plus " | Mogdho Paul" = 70, about what Google shows


class ContentError(ValueError):
    pass


def is_allowed_url(url):
    return bool(re.match(r"^(https?://[^\s\"'<>]+|mailto:[^\s\"'<>]+|/[^\s\"'<>]*)$", url or ""))


def inline(text):
    """Escape text, then turn allowed [text](address) links into <a> tags."""
    def link(m):
        label, url = m.group(1), html.unescape(m.group(2))
        if not is_allowed_url(url):
            return m.group(0)
        return f'<a href="{html.escape(url, quote=True)}">{label}</a>'
    escaped = html.escape(text, quote=False).replace('"', "&quot;")
    return LINK.sub(link, escaped)


def render_text(text):
    paras = [p.strip() for p in re.split(r"\n\s*\n", text or "") if p.strip()]
    return "\n".join(f"<p>{inline(p)}</p>" for p in paras)


def _rich(text):
    """inline(), plus **bold** and `Key` (drawn as a keycap)."""
    out = inline(text)
    out = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", out)
    return re.sub(r"`([^`\n]+)`", r"<kbd>\1</kbd>", out)


def heading_id(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def render_article(text):
    """A blog post body as HTML. Blocks are separated by blank lines:
    "## Heading", lines starting with "- " (a list) or "1. " (a numbered list), or a paragraph.
    Inside text: **bold**, `Key` and [link](https://…). Anything else is escaped."""
    blocks = []
    for block in (b.strip() for b in re.split(r"\n\s*\n", text or "")):
        if not block:
            continue
        lines = block.splitlines()
        if block.startswith("## "):
            title = block[3:].strip()
            blocks.append(f'<h2 id="{heading_id(title)}">{_rich(title)}</h2>')
        elif all(re.match(r"- ", line) for line in lines):
            blocks.append("<ul>\n" + "\n".join(f"<li>{_rich(line[2:].strip())}</li>" for line in lines) + "\n</ul>")
        elif all(re.match(r"\d+\. ", line) for line in lines):
            items = (re.sub(r"^\d+\.\s+", "", line) for line in lines)
            blocks.append("<ol>\n" + "\n".join(f"<li>{_rich(i)}</li>" for i in items) + "\n</ol>")
        else:
            blocks.append(f"<p>{_rich(block)}</p>")
    return "\n".join(blocks)


def word_count(text):
    return len(re.findall(r"[A-Za-z0-9’']+", text or ""))


def _check_text(value, field, required=True):
    if not isinstance(value, str):
        raise ContentError(f"{field}: missing")
    if required and not value.strip():
        raise ContentError(f"{field}: must not be empty")
    for ch in value:
        if (ch.isalpha() and not unicodedata.name(ch, "").startswith("LATIN")) or (ch.isdigit() and not ch.isascii()):
            raise ContentError(f"{field}: write it in English letters")
    if any(name in value.lower() for name in BANNED_NAMES):
        raise ContentError(f"{field}: contains another spelling of the name; use Mogdho Paul")
    if EMOJI.search(value):
        raise ContentError(f"{field}: leave out emoji")
    if any(phrase in value.lower() for phrase in BANNED_PHRASES):
        raise ContentError(f'{field}: leave out "AI-Assisted"')
    if HTML_TAG.search(value):
        raise ContentError(f"{field}: HTML is not allowed; write plain text and [text](link) links")
    for m in LINK.finditer(value):
        if not is_allowed_url(m.group(2)):
            raise ContentError(f"{field}: link address {m.group(2)!r} must start with https://, mailto: or /")


def _check_url(value, field):
    if not isinstance(value, str) or not is_allowed_url(value):
        raise ContentError(f"{field}: must be a link starting with https://, mailto: or /")


def _get(obj, key, field):
    if not isinstance(obj, dict) or key not in obj:
        raise ContentError(f"{field}: missing")
    return obj[key]


def _validate_story_photo(photo, field):
    """A photo inside the About story. "after" is the paragraph it follows; the files are in about/img."""
    for key in ("caption", "alt"):
        _check_text(_get(photo, key, f"{field}.{key}"), f"{field}.{key}")
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", str(_get(photo, "file", f"{field}.file"))):
        raise ContentError(f"{field}.file: small letters, numbers and dashes only")
    for key in ("after", "width", "height"):
        value = _get(photo, key, f"{field}.{key}")
        if type(value) is not int or value < (0 if key == "after" else 1):
            raise ContentError(f"{field}.{key}: must be a whole number")


def validate(content):
    site = _get(content, "site", "site")
    _check_text(_get(site, "identity", "site.identity"), "site.identity")
    if len(site["identity"]) > 160:
        raise ContentError("site.identity: keep it under 160 characters (Google shows it as the page description)")
    if IDENTITY_NAME not in site["identity"]:
        raise ContentError(f"site.identity: must contain {IDENTITY_NAME}")
    if IDENTITY_BANNED.search(site["identity"]):
        raise ContentError("site.identity: leave out video editor, motion designer and Bucharest")
    home = _get(site, "home", "site.home")
    for key in ("lead", "text", "video"):
        _check_text(_get(home, key, f"site.home.{key}"), f"site.home.{key}")
    skills = _get(site, "skills", "site.skills")
    for key in SKILL_GROUPS:
        items = _get(skills, key, f"site.skills.{key}")
        if not isinstance(items, list):
            raise ContentError(f"site.skills.{key}: must be a list")
        for i, item in enumerate(items):
            f = f"site.skills.{key}[{i}]"
            if not isinstance(item, dict) or set(item) != {"name", "icon"}:
                raise ContentError(f"{f}: must have a name and an icon")
            _check_text(item["name"], f"{f}.name")
            if item["icon"] is not None and not ICON_ID.match(str(item["icon"])):
                raise ContentError(f"{f}.icon: must look like set:name, for example simple-icons:python")
    about = _get(site, "about", "site.about")
    _check_text(_get(about, "lead", "site.about.lead"), "site.about.lead")
    for i, sec in enumerate(_get(about, "sections", "site.about.sections")):
        for key in ("heading", "text"):
            _check_text(_get(sec, key, f"site.about.sections[{i}].{key}"), f"site.about.sections[{i}].{key}")
        for j, photo in enumerate(sec.get("photos", [])):
            _validate_story_photo(photo, f"site.about.sections[{i}].photos[{j}]")
    contact = _get(site, "contact", "site.contact")
    _check_url(_get(contact, "whatsapp", "site.contact.whatsapp"), "site.contact.whatsapp")
    email = _get(contact, "email", "site.contact.email")
    if not isinstance(email, str) or not re.match(r"^[^\s@<>\"']+@[^\s@<>\"']+\.[a-z]{2,}$", email, re.I):
        raise ContentError("site.contact.email: not an email address")
    for i, prof in enumerate(_get(site, "profiles", "site.profiles")):
        _check_text(_get(prof, "label", f"site.profiles[{i}].label"), f"site.profiles[{i}].label")
        _check_url(_get(prof, "url", f"site.profiles[{i}].url"), f"site.profiles[{i}].url")

    projects = _get(content, "projects", "projects")
    for i, p in enumerate(projects):
        f = f"projects[{i}]"
        for key in ("name", "description", "language"):
            _check_text(_get(p, key, f"{f}.{key}"), f"{f}.{key}")
        _check_text(_get(p, "home_blurb", f"{f}.home_blurb"), f"{f}.home_blurb", required=False)
        _check_url(_get(p, "url", f"{f}.url"), f"{f}.url")
        if _get(p, "group", f"{f}.group") not in GROUPS:
            raise ContentError(f"{f}.group: must be one of {', '.join(GROUPS)}")
        if not isinstance(_get(p, "featured", f"{f}.featured"), bool):
            raise ContentError(f"{f}.featured: must be true or false")
    if sum(1 for p in projects if p["featured"]) != FEATURED_COUNT:
        raise ContentError(f"projects: exactly {FEATURED_COUNT} must be featured on the home page")

    for i, ph in enumerate(_get(content, "photos", "photos")):
        f = f"photos[{i}]"
        _check_text(_get(ph, "id", f"{f}.id"), f"{f}.id")
        place = _get(ph, "place", f"{f}.place")
        if place is not None:
            _check_text(place, f"{f}.place")
        try:
            date.fromisoformat(_get(ph, "date", f"{f}.date"))
        except (TypeError, ValueError):
            raise ContentError(f"{f}.date: must look like 2025-05-14") from None
        for key in ("src", "thumb"):
            if not IMG_PATH.match(str(_get(ph, key, f"{f}.{key}"))):
                raise ContentError(f"{f}.{key}: must be an image in /photos/img/")
        for key in ("width", "height"):
            if not isinstance(_get(ph, key, f"{f}.{key}"), int) or ph[key] <= 0:
                raise ContentError(f"{f}.{key}: must be a positive number")
        if "first_on_home" in ph and not isinstance(ph["first_on_home"], bool):
            raise ContentError(f"{f}.first_on_home: must be true or false")
        if "focus" in ph and not _is_focus(ph["focus"]):
            raise ContentError(f"{f}.focus: must be x and y from 0 to 100")

    _validate_posts(content.get("posts", []))
    _validate_faq(_get(content, "faq", "faq"))
    _validate_services(_get(content, "services", "services"))


def _validate_faq_list(entries, field):
    if not isinstance(entries, list):
        raise ContentError(f"{field}: must be a list of questions")
    seen = set()
    for i, entry in enumerate(entries):
        f = f"{field}[{i}]"
        q, a = _get(entry, "q", f"{f}.q"), _get(entry, "a", f"{f}.a")
        _check_text(q, f"{f}.q")
        _check_text(a, f"{f}.a")
        if word_count(a) > FAQ_ANSWER_MAX_WORDS:
            raise ContentError(f"{f}.a: keep the answer to {FAQ_ANSWER_MAX_WORDS} words")
        if q.strip().lower() in seen:
            raise ContentError(f"{f}.q: the same question is there twice")
        seen.add(q.strip().lower())


def _validate_faq(faq):
    """content/faq.json: questions about Mogdho Paul, and questions per tool page (keys checked in build_site)."""
    _validate_faq_list(_get(faq, "about", "faq.about"), "faq.about")
    tools = _get(faq, "tools", "faq.tools")
    if not isinstance(tools, dict):
        raise ContentError("faq.tools: must map each tool page to its questions")
    for slug, entries in tools.items():
        _validate_faq_list(entries, f"faq.tools.{slug}")


# Placeholder review text must never reach the site. A real quote may still say "a sample report".
SAMPLE_WHO = re.compile(r"\bsample\b|client name|lorem|your industry", re.I)
SAMPLE_SAID = re.compile(r"lorem|sample (review|quote|text)|placeholder", re.I)


# ids the Services page already uses for its own sections (templates/services.html, build_site.py and
# the shared page chrome). A service or group with one of these would steal its jump target.
SERVICES_PAGE_IDS = {"main", "audit", "audit-title", "intro-title", "shift-title", "case-study-title", "reviews-title",
                     "faq-title", "nl-title", "nl-email", "audit-name", "audit-email", "audit-website",
                     "audit-message"}


def _check_slug(value, field, seen):
    if not isinstance(value, str) or not SLUG.match(value):
        raise ContentError(f"{field}: use lowercase letters, numbers and dashes, like chatgpt-seo")
    if value in seen:
        raise ContentError(f"{field}: the id {value!r} is used twice")
    if value in SERVICES_PAGE_IDS:
        raise ContentError(f"{field}: the id {value!r} is already used by the page; pick another")
    seen.add(value)


def _check_text_list(values, field):
    if not isinstance(values, list):
        raise ContentError(f"{field}: must be a list")
    for i, value in enumerate(values):
        _check_text(value, f"{field}[{i}]")


def _validate_services(services):
    """content/services.json: badges, the "search has changed" note, SEO services in groups, three steps,
    a case study, the free audit offer, real reviews only, and questions."""
    _check_text_list(_get(services, "badges", "services.badges"), "services.badges")
    intro = _get(services, "intro", "services.intro")
    for key in ("heading", "text"):
        _check_text(_get(intro, key, f"services.intro.{key}"), f"services.intro.{key}")
    shift = _get(services, "shift", "services.shift")
    for key in ("heading", "text"):
        _check_text(_get(shift, key, f"services.shift.{key}"), f"services.shift.{key}")
    steps = _get(services, "steps", "services.steps")
    if not isinstance(steps, list) or len(steps) != 3:
        raise ContentError("services.steps: must be a list of exactly 3 steps")
    for i, step in enumerate(steps):
        for key in ("title", "text"):
            _check_text(_get(step, key, f"services.steps[{i}].{key}"), f"services.steps[{i}].{key}")
    audit = _get(services, "audit", "services.audit")
    for key in ("heading", "lead"):
        _check_text(_get(audit, key, f"services.audit.{key}"), f"services.audit.{key}")
    _check_text_list(_get(audit, "points", "services.audit.points"), "services.audit.points")
    groups = _get(services, "groups", "services.groups")
    if not isinstance(groups, list):
        raise ContentError("services.groups: must be a list")
    ids = set()
    for g, group in enumerate(groups):
        f = f"services.groups[{g}]"
        _check_slug(_get(group, "id", f"{f}.id"), f"{f}.id", ids)
        if f"{group['id']}-title" in SERVICES_PAGE_IDS | ids:  # the group's heading gets the id <id>-title
            raise ContentError(f"{f}.id: {group['id']}-title is already used by the page; pick another")
        for key in ("heading", "summary"):
            _check_text(_get(group, key, f"{f}.{key}"), f"{f}.{key}")
        items = _get(group, "services", f"{f}.services")
        if not isinstance(items, list):
            raise ContentError(f"{f}.services: must be a list")
        for s, service in enumerate(items):
            sf = f"{f}.services[{s}]"
            _check_slug(_get(service, "id", f"{sf}.id"), f"{sf}.id", ids)
            for key in ("name", "short", "problem", "work", "result"):
                _check_text(_get(service, key, f"{sf}.{key}"), f"{sf}.{key}")
    case = _get(services, "case_study", "services.case_study")
    for key in ("heading", "text"):
        _check_text(_get(case, key, f"services.case_study.{key}"), f"services.case_study.{key}")
    _check_text_list(_get(case, "points", "services.case_study.points"), "services.case_study.points")
    reviews = _get(services, "reviews", "services.reviews")
    if not isinstance(reviews, list):
        raise ContentError("services.reviews: must be a list")
    for r, review in enumerate(reviews):
        f = f"services.reviews[{r}]"
        for key in ("name", "field", "project", "quote"):
            _check_text(_get(review, key, f"{f}.{key}"), f"{f}.{key}")
        for key in ("price", "dates"):
            if key in review:
                _check_text(review[key], f"{f}.{key}")
        if "source" in review:
            _check_url(review["source"], f"{f}.source")
        about = " ".join(str(review.get(k, "")) for k in ("name", "field", "project", "price", "dates"))
        if SAMPLE_WHO.search(about) or SAMPLE_SAID.search(review["quote"]):
            raise ContentError(f"{f}: looks like sample text; only real reviews go on the site")
    _validate_faq_list(_get(services, "faq", "services.faq"), "services.faq")


def _validate_posts(posts):
    if not isinstance(posts, list):
        raise ContentError("posts: must be a list")
    seen = set()
    for i, post in enumerate(posts):
        f = f"posts[{i}]"
        for key in ("title", "summary", "body"):
            _check_text(_get(post, key, f"{f}.{key}"), f"{f}.{key}")
        _check_text(_get(post, "answer", f"{f}.answer"), f"{f}.answer", required=False)
        seo = post.get("seo_title", "")
        _check_text(seo, f"{f}.seo_title", required=False)
        if len(seo) > SEO_TITLE_MAX:
            raise ContentError(f"{f}.seo_title: keep it under {SEO_TITLE_MAX} characters so Google shows it whole")
        if len(post["summary"]) > SUMMARY_MAX:
            raise ContentError(f"{f}.summary: keep it under {SUMMARY_MAX} characters (Google shows it under the title)")
        slug = _get(post, "slug", f"{f}.slug")
        if not isinstance(slug, str) or not SLUG.match(slug):
            raise ContentError(f"{f}.slug: use lowercase letters, numbers and dashes, like why-num-lock-turns-off")
        if slug in seen:
            raise ContentError(f"{f}.slug: another article already uses this address")
        seen.add(slug)
        try:
            date.fromisoformat(_get(post, "date", f"{f}.date"))
        except (TypeError, ValueError):
            raise ContentError(f"{f}.date: must look like 2025-05-14") from None
        if _get(post, "topic", f"{f}.topic") not in TOPICS:
            raise ContentError(f"{f}.topic: must be one of {', '.join(TOPICS)}")
        tool = _get(post, "tool", f"{f}.tool")
        if tool and not (isinstance(tool, str) and SLUG.match(tool)):
            raise ContentError(f"{f}.tool: must be one of the tool pages, or empty")


def _is_focus(focus):
    """Crop position: which part of the photo stays in the frame, as x/y percentages."""
    return (isinstance(focus, dict) and set(focus) == {"x", "y"}
            and all(type(focus[k]) is int and 0 <= focus[k] <= 100 for k in ("x", "y")))


def load_content(root):
    root = Path(root)
    content = {}
    for name in ("site", "projects", "photos", "posts", "faq", "services"):
        try:
            content[name] = json.loads((root / "content" / f"{name}.json").read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise ContentError(f"content/{name}.json: {exc}") from None
    validate(content)
    return content
