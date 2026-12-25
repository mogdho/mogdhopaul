// Astro builds every page as static HTML; React only loads where a component asks for it (islands).
import { defineConfig } from 'astro/config';
import react from '@astrojs/react';

export default defineConfig({
  site: 'https://mogdhopaul.com',
  integrations: [react()],
  trailingSlash: 'always',
  build: { format: 'directory' },
});
