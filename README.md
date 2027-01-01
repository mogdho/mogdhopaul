<div align="center">

<img src="favicon.png" width="72" alt="MP logo">

# mogdhopaul.com

**The personal site of Mogdho Paul**, a developer and SEO specialist from Bangladesh,<br>
designed like a passport notebook: a sky-blue cover, cloudy-white visa paper, blue entry stamps and red buttons.

[**Visit the site →**](https://mogdhopaul.com) &nbsp;·&nbsp; [Design](docs/design.md) &nbsp;·&nbsp; [Admin guide](docs/admin-guide.md)

<br>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/readme/home-dark.jpg">
  <img src="docs/readme/home-light.jpg" width="900" alt="The home page of mogdhopaul.com: the name Mogdho Paul on a sky-blue cover, a passport-style profile photo, and travel photos printed with ink stamps">
</picture>

<sub>The screenshot follows your GitHub theme. On the site itself, light is the default and the toggle in the menu switches to dark.</sub>

</div>

<br>

## Design

The whole site borrows from one object, a passport. The header and footer are the **cover**, the
page behind the content is the **visa paper**, photos are plain **tiles**, three in a row,
and the footer ends with a real **passport code line**.

### Colour palette

Three colours carry the site: **Sky Blue** for the cover, **Cloudy White** for the paper and
**Amber Red** for every button. The full rules are in [docs/design.md](docs/design.md).

<img src="docs/readme/palette.png" width="100%" alt="Colour palette in light and dark mode: sky-blue cover, cloudy-white paper, print, navy ink, soft ink, stamp blue and amber-red buttons">

| | Role | Light | | Dark |
|:-:|:--|:--|:-:|:--|
| <img src="docs/readme/swatches/0072ce.svg" width="44"> | **Cover**: header and footer band | `#0072CE` | <img src="docs/readme/swatches/0a3a66.svg" width="44"> | `#0A3A66` |
| <img src="docs/readme/swatches/fdfdfe.svg" width="44"> | **Text on the cover** | `#FDFDFE` | <img src="docs/readme/swatches/f1f6fb.svg" width="44"> | `#F1F6FB` |
| <img src="docs/readme/swatches/eef7ff.svg" width="44"> | **Soft text on the cover**: menu links | `#EEF7FF` | <img src="docs/readme/swatches/b5cce2.svg" width="44"> | `#B5CCE2` |
| <img src="docs/readme/swatches/fdfdfe.svg" width="44"> | **Paper**: page background | `#FDFDFE` | <img src="docs/readme/swatches/0b1626.svg" width="44"> | `#0B1626` |
| <img src="docs/readme/swatches/eef4fa.svg" width="44"> | **Deep paper**: note boxes, image placeholders | `#EEF4FA` | <img src="docs/readme/swatches/101f33.svg" width="44"> | `#101F33` |
| <img src="docs/readme/swatches/ffffff.svg" width="44"> | **Print**: photo cards | `#FFFFFF` | <img src="docs/readme/swatches/fdfdfe.svg" width="44"> | `#FDFDFE` |
| <img src="docs/readme/swatches/0b2545.svg" width="44"> | **Ink**: main text | `#0B2545` | <img src="docs/readme/swatches/e8eef5.svg" width="44"> | `#E8EEF5` |
| <img src="docs/readme/swatches/44546a.svg" width="44"> | **Soft ink**: secondary text | `#44546A` | <img src="docs/readme/swatches/a9b7c8.svg" width="44"> | `#A9B7C8` |
| <img src="docs/readme/swatches/d5dfea.svg" width="44"> | **Rule**: divider lines | `#D5DFEA` | <img src="docs/readme/swatches/22344a.svg" width="44"> | `#22344A` |
| <img src="docs/readme/swatches/0070c9.svg" width="44"> | **Stamp blue**: links, stamps, skill badges | `#0070C9` | <img src="docs/readme/swatches/4db8ff.svg" width="44"> | `#4DB8FF` |
| <img src="docs/readme/swatches/de230d.svg" width="44"> | **Amber red**: every button, and the logo underline | `#DE230D` | <img src="docs/readme/swatches/de230d.svg" width="44"> | `#DE230D` |

Prints stay light paper in both themes, like real photographs. Light is always the default; dark is
chosen with the toggle at the end of the menu and remembered on that device.

### Typography

<img src="docs/readme/type.png" width="100%" alt="Type specimen: Young Serif for the name and headings, Schibsted Grotesk for body text, Share Tech Mono for stamps and the passport line">

| Typeface | Used for | Sizes |
|:--|:--|:--|
| [**Young Serif**](https://fonts.google.com/specimen/Young+Serif) | The name, headings, project and skill group names | Name 52–96 px · sections 28–42 px · small headings ≈ 21 px |
| [**Schibsted Grotesk**](https://fonts.google.com/specimen/Schibsted+Grotesk) | Body text, menu, buttons (regular to bold, plus italic) | Body 17 px |
| [**Share Tech Mono**](https://fonts.google.com/specimen/Share+Tech+Mono) | Date stamps, skill names, the passport line and Morse code | 12–26 px |

All three are free Google Fonts, served from this site (`fonts/`) rather than from Google.
Sizes that say "52–96 px" grow smoothly with the screen width.

### Layout and spacing

| | |
|:--|:--|
| **Content width** | At most 72 rem (≈ 1150 px); paragraphs stop at 66 characters per line |
| **Side margins** | 16 px on phones, growing to 40 px on wide screens |
| **Spacing scale** | 4 · 8 · 12 · 16 · 24 · 32 · 48 · 72 · 112 px — every gap uses one of these |
| **Breakpoint** | 48 rem (768 px): one column below, wider grids above |

### Details

- **Photos** sit side by side in a 4:5 grid, three in a row, with nothing written on them; tapping one opens it whole.
- **Skills** are round double-ring entry stamps, pressed slightly crooked, holding single-colour icons.
- **Profile photo** sits on the cover like a passport photo, tilted −1.5°.
- **Logo** is “MP” in Share Tech Mono, cloudy white on sky blue, with an amber-red underline.
- **Motion** is kept small: a few small loops (skill logos, the photo arrows on phones), and nothing moves for visitors who ask for reduced motion.

<br>

## How it works

```mermaid
flowchart LR
  A["Admin page<br>/admin/"] -- "save: one commit" --> B["content/*.json<br>+ photos"]
  B --> C["GitHub Actions<br>build + tests"]
  C -- "tests pass" --> D["Rebuilt pages<br>committed"]
  D --> E["GitHub Pages<br>mogdhopaul.com"]
  C -. "tests fail" .-> F["Site keeps its<br>last good version"]
```

- **Content** lives in four files: `content/site.json` (text, links, skills), `content/projects.json`, `content/photos.json` and `content/posts.json` (blog articles).
- **The admin** (`/admin/`) edits them in the browser and saves straight to this repository with a GitHub key. Photos are resized and stripped of location data on the device before upload. See the [admin guide](docs/admin-guide.md).
- **The build** (`scripts/build_site.py`) turns content and `templates/` into the pages: home, about, projects, photos, the blog and its articles, the currency converter and one page per tool (AlwaysNumLock, NN-tab, How Many Times and the rest; listed in `TOOLS` in the build script). Links to files that change carry a content hash (`style.css?v=…`), so the hosting cache never serves an old copy. Edit `style.css`; the build writes `style.min.css`, the smaller copy that the pages load. `scripts/photo_sizes.py` adds 450 and 800 pixel copies of new travel photos. The photo marked `"first_on_home": true` in `content/photos.json` always opens the home page's carousel.
- **Blog images** (`scripts/post_images.py`) draw each post's cover card with headless Chrome, only for new or renamed posts; the online build runs it before building the pages.
- **The tests** check content rules, page structure, SEO basics and style rules before anything goes live.

### Project layout

```
content/        site text, projects and photo list (edited by the admin)
templates/      page templates the build fills in (tools/ holds one per tool page)
scripts/        the build: content checks, page rendering, photo markup
admin/          the browser admin (no server)
photos/img/     travel photos, resized by the admin
skill-icons/    single-colour skill icons saved by the admin
fonts/          self-hosted web fonts
tests/          Python and JavaScript tests
docs/           admin guide and these README images
currency-converter/  the converter's script (its page is built like the others)
<tool>/         built tool pages, e.g. alwaysnumlock/, nn-tab/, how-many-time/, with their images
blog/           built blog pages (written in the admin; sitemap.xml is built too)
```

### Run it locally

```bash
python -m scripts.build_site                 # rebuild the pages from content/
python -m unittest discover -s tests -t .    # Python tests
node --test "tests/js/*.test.mjs"            # admin logic tests
python -m http.server                        # then open http://localhost:8000
```

Open `http://localhost:8000/admin/?demo` to try the admin with your local content; demo mode never saves.

<br>

<div align="center">
<sub><code>P&lt;BGDPAUL&lt;&lt;MOGDHO&lt;&lt;&lt;&lt;&lt;&lt;&lt;&lt;&lt;&lt;&lt;&lt;&lt;&lt;&lt;&lt;&lt;&lt;&lt;&lt;&lt;&lt;&lt;&lt;&lt;&lt;&lt;</code></sub>
</div>
