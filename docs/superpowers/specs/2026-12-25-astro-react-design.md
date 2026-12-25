# Move the site to Astro with React components: design

Date: 2026-12-25 · Status: approved in conversation ("ok" to the four-step plan)

## Why

Mogdho wants an animated site built from React components he finds (21st.dev and elsewhere), dropped
in as they are, without the site losing its speed or how well Google and AI tools read it.

## Decision

Astro, with `@astrojs/react` for components ("islands"). Every page stays static HTML; React and a
component's animation library load only where that component is used (`client:visible` / `client:idle`).

Approaches weighed: Astro + React islands (chosen), Next.js static export (more JavaScript on every
page), a plain React/Vite app (empty HTML until JavaScript runs, bad for search).

## Steps

1. **Parity.** An Astro project in `web/` builds every current page from the same `content/*.json` and
   `templates/*.html`, porting `scripts/build_site.py` (and `content.py`, `render_photos.py`, `ai_facts.py`)
   to TypeScript. A parity check compares each page `web/dist/<page>` with today's Python output and must
   match before going on. Nothing published changes in this step.
2. **Switch over.** Content rules and page tests move to the Astro build; `build.yml` builds with Astro and
   deploys `web/dist` to GitHub Pages; the Python page build is retired. The admin panel and blog
   automation keep writing the same content files.
3. **React components.** The hand-made versions of the 21st bookmarks are replaced with the original React
   components; new components can then be added directly.
4. **Speed and publish.** Measure page speed before and after; publish only on Mogdho's approval.

## Constraints

- Same addresses, same HTML for search (titles, descriptions, structured data, FAQs, llms.txt, sitemap).
- Same look; the passport design, motion layer and themes carry over.
- People who turn off animations get still pages.
- Component code copied from 21st.dev is limited to 2 a day on the free plan; Mogdho may paste code instead.

## Decision made while building step 1

Instead of retyping the Python builder in TypeScript, the Python builder hands every page's parts to
Astro as JSON (`python -m scripts.build_site --emit-parts web/src/data/pages.json`): titles, structured
data, menu, cover and page body. Astro renders the page shell (`web/src/layouts/Base.astro`, the same
as `templates/base.html`) and is where React components go. This keeps one tested source for content,
rules and search data (636 tests) and avoids retyping 2,900 lines. Sections can still move into Astro
or React one at a time later. Parity: `npm run parity` in `web/` compares every page; all 25 match.

## Left to the builder

File layout inside `web/`, how templates are filled in TypeScript, and the parity check's normalisation
(whitespace only).
