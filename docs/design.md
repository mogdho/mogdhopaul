# Design

How mogdhopaul.com looks, and the rules to keep when changing it. The values here are the ones in
`style.css`; if the two ever disagree, fix whichever is wrong and keep them in step.

## The idea

The whole site borrows from one object, a passport.

- The header and footer are the **cover**.
- The page behind the content is the **visa paper**, with a faint 28 px security grid.
- Photos and cards are **prints**: light paper with a soft shadow, a little crooked.
- Small labels are **entry stamps**: double-ruled boxes and rings in mono type.
- The footer ends with a **passport code line**.

The palette is three colours: **Sky Blue** for the cover, **Cloudy White** for the paper and
**Amber Red** for every button. The blue and the red are a shade deeper than the originals
(`#0099FF` and `#E8250E`) so that white text on them passes the WCAG AA contrast of 4.5:1.

## Colour

### Light mode (the default)

| Token | Value | Used for |
|:--|:--|:--|
| `--cover` | `#0072CE` Sky Blue | Header and footer band |
| `--on-cover` | `#FDFDFE` Cloudy White | Text on the cover |
| `--on-cover-soft` | `#EEF7FF` | Menu links and small text on the cover |
| `--paper` | `#FDFDFE` Cloudy White | Page background |
| `--paper-deep` | `#EEF4FA` | Note boxes, image placeholders |
| `--print` | `#FFFFFF` | Photo prints and cards |
| `--ink` | `#0B2545` | Main text (navy) |
| `--ink-soft` | `#44546A` | Secondary text |
| `--rule` | `#D5DFEA` | Divider lines |
| `--stamp` | `#0070C9` | Links, stamps, step numbers, focus outlines |
| `--button` | `#DE230D` Amber Red | Every button |
| `--on-button` | `#FDFDFE` | Text on a button |

### Dark mode

| Token | Value | Used for |
|:--|:--|:--|
| `--cover` | `#0A3A66` | Header and footer band |
| `--on-cover` | `#F1F6FB` | Text on the cover |
| `--on-cover-soft` | `#B5CCE2` | Menu links and small text on the cover |
| `--paper` | `#0B1626` | Page background (night navy) |
| `--paper-deep` | `#101F33` | Note boxes, image placeholders |
| `--print` | `#FDFDFE` | Prints and cards stay light, like real photographs |
| `--ink` | `#E8EEF5` | Main text |
| `--ink-soft` | `#A9B7C8` | Secondary text |
| `--rule` | `#22344A` | Divider lines |
| `--stamp` | `#4DB8FF` | Links, stamps, step numbers |
| `--button` | `#DE230D` Amber Red | Every button (same as light) |

Things on a print (`--ink-on-print`, `--soft-on-print`, `--rule-on-print`, `--stamp-on-print`) keep
their light-mode values in both themes, because the print itself stays light.

### Colour rules

1. **Blue is for the cover, not the page.** White text on the cover blue reads at 4.8:1, enough for
   the intro line, menu and footer, but long text still always sits on paper.
2. **Red is only for buttons.** Never red text or red links, and never a red button without its
   white label. Red and blue are close in brightness; the white label is what makes a button readable
   on the cover.
3. **Links and stamps use `--stamp`** (`#0070C9`), which is 5:1 on white paper.
4. **Use the tokens.** No new hex colours in `style.css` outside the two token blocks at the top.
5. No gradients or gradient text on the site itself, and frosted glass only on the bar that stays at the top on phones (the tests check this).

Contrast of the main pairs:

| Pair | Ratio |
|:--|:--|
| Ink on paper (light) | 15.1 |
| Ink on paper (dark) | 15.6 |
| Stamp blue on paper (light) | 5.0 |
| Stamp blue on paper (dark) | 7.9 |
| White label on a red button | 4.75 |
| White on the light cover | 4.8 |
| Menu links on the light cover | 4.5 |

## Light and dark

- **Light is always the default**, whatever the visitor's device is set to.
- Dark is chosen with the **toggle pill in the menu** ("Dark" with a moon in light mode, "Light" with a sun in
  dark mode). It sets `data-theme="dark"` on `<html>`.
- The choice is remembered on that device (`localStorage`, key `mp-theme`) and applied before the
  page paints, so a dark page never flashes light.
- Without JavaScript the toggle is hidden and the site stays light.
- `style.css` must not use `prefers-color-scheme`; dark styles hang off `:root[data-theme="dark"]`.

## Typography

| Typeface | Used for | Sizes |
|:--|:--|:--|
| **Young Serif** | The name, headings, project and skill group names | Name 52–96 px, sections 28–42 px, small headings about 21 px |
| **Schibsted Grotesk** | Body text, menu, buttons (regular to bold, plus italic) | Body 17 px |
| **Share Tech Mono** | Stamps, kickers, keys, the passport line and Morse code | 12–26 px |

All three are free fonts served from `fonts/`, not from Google.

## Layout and spacing

| | |
|:--|:--|
| Content width | At most 72 rem; paragraphs stop at 66 characters per line |
| Side margins | 16 px on phones, growing to 40 px on wide screens |
| Spacing scale | 4, 8, 12, 16, 24, 32, 48, 72, 112 px (`--s1` to `--s9`); every gap uses one of these |
| Breakpoints | 40 rem (phones), 48 rem (two columns), 60 rem (footer side by side) |

## Components

- **Button**: Amber Red block, white bold label, 4 px corners, at least 44 px tall. One style
  everywhere: on paper, on the cover, in the footer, in the popup and on cards.
- **Theme toggle**: a pill with an icon and a word ("Dark" with a moon, "Light" with a sun), in the cover's text colour. At the end of the menu on wide screens; beside the name at the top right below 48 rem, where the menu takes its own row.
- **Photo tile**: 4:5, three in a row with a 3 to 4 px gap, nothing written on it; opens whole on a dark backdrop.
- **Skill stamp**: round double ring, pressed slightly crooked, holding a single-colour icon.
- **Steps**: numbered rings in `--stamp`; a note box has a 3 px `--stamp` left edge.
- **Ask your AI box, popup, tool card**: prints (light in both themes) with a red button.
- **Newsletter in the footer**: white field with navy text and a red button on the cover.
- **Logo**: "MP" in Share Tech Mono, Cloudy White on the cover blue, with an Amber Red underline.

## Images

| Image | Made by | Look |
|:--|:--|:--|
| `favicon.png` (and the large logo) | Drawn from the logo rule above | Cover blue, white MP, red underline |
| `<tool>/og.jpg` share cards | One card per tool, 1200×630 | Cover blue with a white grid, white type, a white address stamp |
| `blog/<slug>/og.jpg` and `thumb.webp` | `scripts/post_images.py` | A dark glass card over blue glows on night navy |

Changing `DESIGN` in `scripts/post_images.py` remakes every blog cover.

## Motion

Kept small: the popup slides in, and nothing moves for visitors
who ask for reduced motion.

## Voice

Plain, friendly, short sentences, British spelling, no emoji. Name buttons and menus exactly as
people see them.
