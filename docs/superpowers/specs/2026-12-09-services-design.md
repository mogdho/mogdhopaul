# Services page: design

Date: 2026-12-09 · Status: draft, waiting for approval · Builds on branch `feat/faq`

## Why

Mogdho is building a freelance SEO career and has hands-on experience with all twelve services below.
The site has no page that says what he offers or how to hire him. A Services page turns visitors (and
people who find him through Google or an AI assistant) into enquiries.

The emphasis is **AEO and GEO**: getting a business found, quoted and recommended inside AI answers
(Google AI Overviews, ChatGPT, Gemini, Copilot), not only in the ten blue links.

Success: a visitor understands in under a minute what Mogdho can fix, believes him, and messages him.

## Goals

- A new page at `/services/` listing twelve services in five groups, AEO/GEO first.
- The menu becomes Home · About · Photos · Projects · **Services**, with Blog moved into "More" (above
  Currency converter).
- Each service has its own anchor (`/services/#chatgpt-seo`) and its own data entry, so it can later
  graduate to its own page without rewriting (approach C).
- A case study of mogdhopaul.com itself as proof of the AEO/GEO work.
- A reviews section that shows **only real reviews** and stays hidden while there are none.
- An FAQ on the page, reusing the FAQ section and `FAQPage` markup.
- A contact section at the end: WhatsApp and email, like the footer.

## Non-goals

- A page per service (later, per service, when it has its own proof).
- Prices or packages on the page.
- Editing services or reviews in the admin panel.
- A booking calendar or contact form.

## Anti-goals (failure even if it "works")

- **Fake reviews.** No invented clients, quotes, prices or dates on the live site, ever. Sample cards
  may exist only for local design checks, and a test blocks sample text from any built page.
- **Copied copy.** The pasted text and screenshots come from another consultant's site. The page is
  written fresh, in Mogdho's first-person voice, and shares no sentences with that material.
- **Agency puffery.** No "guaranteed #1 rankings", no invented results or client numbers, no "expert"
  in every heading. Claims stay to what the work is and what the client gets.
- **Four near-identical AI cards.** AI Overviews, ChatGPT, Gemini and Copilot each say something
  specific to that assistant, or they are merged.
- **Breaking the passport look** (`docs/design.md`).

## Constraints and facts

- Pages are built by `scripts/build_site.py` from `content/*.json`; `PAGES`, `NAV` and `MORE` are at
  `scripts/build_site.py:28-32`. The menu is built by `_nav()`.
- Content text passes `_check_text` (English letters, no HTML, allowed links only, no "mogdha" spelling,
  so the email address can't be written in content; use `site.contact` in the template instead).
- The FAQ section (`faq_section`, `faq_jsonld`) from the FAQ branch is reused.
- Google ignores, and may act against, review stars a business marks up about itself. So reviews get
  **no** `Review`/`AggregateRating` markup; they are plain visible text.
- Existing tests check the menu (`NAV_URLS` in `tests/test_pages.py`) and that every page is listed in
  the sitemap; both change.

## Approaches considered

| | Approach | Trade-off |
|--|--|--|
| A | One page, a section per group | Quickest, one strong page; weaker on narrow searches like "ChatGPT SEO expert". |
| B | Hub plus 12 service pages | Each page targets its own search, but the AI pages would mostly repeat each other (thin content) and it's far more to write and maintain. |
| **C (chosen)** | A, built so each service has its own anchor and data entry, and can later move to its own page | A's cost now, B's reach later for services that earn it. |

## Decisions

### Data: `content/services.json`

```json
{
  "intro": "…",
  "groups": [
    {"id": "ai-search", "heading": "…", "lead": "…",
     "services": [{"id": "chatgpt-seo", "name": "ChatGPT SEO",
                   "problem": "…", "work": "…", "result": "…"}]}
  ],
  "case_study": {"heading": "…", "text": "…"},
  "reviews": [],
  "faq": [{"q": "…", "a": "…"}]
}
```

- `id`s are slugs, unique across the file; they become the anchors.
- A review is `{"name", "field", "project", "quote", "source"?}`. `source` is an optional link to where
  it was posted (Fiverr, Upwork, LinkedIn). Optional `price` and `dates` strings.
- Validated in `scripts/content.py` like the other files. Reviews whose `name` or `quote` contain sample
  markers (`Client name`, `Sample`, `Lorem`) are refused.

### The five groups (order fixed)

1. **Get found in AI answers (AEO/GEO)**: AI search (the overall approach), Google AI Overviews, ChatGPT,
   Gemini, Copilot. The largest section, with a short plain explanation of AEO and GEO at the top.
2. **Find what's holding the site back**: website audit, technical SEO.
3. **Make it fast**: page speed, Core Web Vitals.
4. **Pages that people and AI understand**: keyword research, on-page SEO.
5. **Earn trust**: link building.

### Page order

Cover (title "SEO services", one-line lead) → short intro in first person → the five groups → case study
→ reviews (only if any) → FAQ → contact ("Tell me about your site": WhatsApp button + email link).

### Copy rules

- First person, the site's plain voice, the same tone as the About page.
- Each service card has three short parts: the problem in the client's words, what Mogdho does, what the
  client gets. About 60–90 words per card.
- AEO and GEO are explained once, in one or two plain sentences, before the AI cards.
- The case study states only what was actually done on this site (FAQ sections with `FAQPage` markup,
  `Person` and `SoftwareApplication` structured data, a sitemap, fast static pages, answers written to
  be quoted). No ranking or traffic numbers unless Mogdho supplies them.

### Structured data

- `ProfessionalService` (or `Service` items) with `provider` = the existing `Person`, `areaServed`
  worldwide, and one `Service` per card (name, description, URL with its anchor).
- `FAQPage` from the page's FAQ, via the existing `faq_jsonld`.
- No review markup (see constraints).

### Menu

`NAV = Home, About, Photos, Projects, Services`; `MORE = Blog, Currency converter`. A blog post still
marks the "More" menu as current, as the converter does today.

### Look

Groups as sections on the paper; each service as a print-style card (as project cards are today) with a
small stamp-style label for its group. AEO/GEO group visually first and widest. Reviews as cards with a
quote, name and field, matching the screenshots' content but in the passport palette. Only existing
colours, fonts and spacing.

### Tests

- Page exists, is in the sitemap, has one H1, and is in the menu; Blog is in "More".
- Every service `id` is unique, appears as an anchor on the page and in the `Service` markup.
- AEO/GEO group comes first.
- With `reviews: []` the reviews section is absent; with one review it appears; sample markers are refused.
- No review markup in the JSON-LD.
- FAQ visible questions match `FAQPage`.
- The usual page rules (title, description, canonical, banned strings) through `CommonPageRules`.

## Revision 2: easy to scan, with a free audit form (approved from mockup v2)

Mogdho's feedback on v1: too much to read; a client won't read paragraphs. The approved mockup
(`.superpowers/mockups/services-v2.html`, button option A) replaces the page body:

1. **Cover:** H1 "SEO services", a one-line lead, a **Get a free SEO audit** button (jumps to `#audit`) and
   three badges: AEO & GEO focus · Remote, worldwide · Plain-language reports.
2. **Search has changed:** a heading, one sentence and two drawn panels: "Then: ten blue links" (grey
   bars) and "Now: one AI answer" (a question bubble and an answer list with "Your business" first).
3. **Five numbered groups** (stamp-style 01–05; the first marked "Main focus", three tiles per row on
   wide screens). Each tile: the name and a one-line `short` outcome; the problem / what I do / what you
   get text folds away under "How I do it". The group leads are dropped; AEO and GEO are explained in
   the FAQ.
4. Under group 02, a **Get a free audit** button in the site's amber red (option A), jumping to `#audit`.
5. **How it works:** three numbered steps.
6. **Case study:** one sentence and four check-mark points.
7. Reviews (unchanged: only real ones, hidden while there are none).
8. **Free SEO audit** (`#audit`): what the client gets (three points), a WhatsApp link, and a form sent
   through **Web3Forms** (access key `14347dd3-ecd3-4ba4-a9f7-9bee6e5f161b`, public by design): name,
   email, website (all required), what to improve (optional), a hidden spam trap, and a fixed subject
   line. With JavaScript it sends in the background and shows the result in place (like the newsletter);
   without it, the form posts straight to Web3Forms. A line says the details are only used to reply.
9. FAQ, as before.

The text shown before anyone clicks drops from about 1,400 words to about 250. All button colours stay
the site's amber red.

## Calls made by Claude (for Mogdho to check)

- The home page is not changed; the menu link is the way in.
- No newsletter pop-up on the Services page, so nothing gets in the way of the contact section.
- English only; the services are offered worldwide, remotely.
- Contact is WhatsApp and email only (Mogdho's answer: no Fiverr, Upwork or similar profile yet). The
  review `source` link stays optional for when one exists.
- "Expert" is not used in headings; the page title is "SEO services".

## Left to the builder

- Exact wording, within the copy rules.
- Card layout and CSS details, within `docs/design.md`.
- Function names in `build_site.py` and the template structure.
