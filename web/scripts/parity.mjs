// Parity check: every page Astro builds (web/dist) must say the same as today's page (repo root).
// Compares the text and tags after decoding HTML entities and collapsing whitespace, so only
// formatting may differ. Exits 1 and lists the first difference for each page that differs.
import { readFileSync, existsSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const web = dirname(dirname(fileURLToPath(import.meta.url)));
const root = dirname(web);
const pages = JSON.parse(readFileSync(join(web, 'src/data/pages.json'), 'utf8'));
const decode = (s) => s.replace(/&(#x?[0-9a-f]+|amp|lt|gt|quot|apos);/gi, (m, c) => {
  const named = { amp: '&', lt: '<', gt: '>', quot: '"', apos: "'" }[c.toLowerCase()];
  if (named) return named;
  return String.fromCodePoint(c[1].toLowerCase() === 'x' ? parseInt(c.slice(2), 16) : parseInt(c.slice(1), 10));
});
// the menu is now the React Tubelight Navbar on purpose, so the <nav> is left out of the comparison
// Astro adds each component's styles and loader scripts; those are left out too
const norm = (s) => decode(s).replace(/<style>[\s\S]*?<\/style>/g, '').replace(/<script type="module"[\s\S]*?<\/script>/g, '').replace(/<nav class="site-nav"[\s\S]*?<\/nav>/, '<nav>').replace(/<!DOCTYPE html>/i, '').replace(/>\s+</g, '><').replace(/\s+/g, ' ')
  .replace(/\s*\/>/g, '>').trim();
let bad = 0;
for (const rel of Object.keys(pages)) {
  const built = join(web, 'dist', rel), today = join(root, rel);
  if (!existsSync(built)) { console.log(`MISSING ${rel}`); bad++; continue; }
  const a = norm(readFileSync(today, 'utf8')), b = norm(readFileSync(built, 'utf8'));
  if (a === b) continue;
  let i = 0; while (a[i] === b[i]) i++;
  console.log(`DIFFERS ${rel}\n  today: …${a.slice(Math.max(0, i - 60), i + 80)}\n  astro: …${b.slice(Math.max(0, i - 60), i + 80)}`);
  bad++;
}
console.log(bad ? `${bad} of ${Object.keys(pages).length} pages differ` : `All ${Object.keys(pages).length} pages match`);
process.exit(bad ? 1 : 0);
