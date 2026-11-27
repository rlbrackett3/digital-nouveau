// @ts-check

import mdx from '@astrojs/mdx';
import sitemap from '@astrojs/sitemap';
import { defineConfig } from 'astro/config';

// https://astro.build/config
export default defineConfig({
	// canonical URL = live host; cutover completed 2026-11-27 (Hover CNAME blog → sites.getforge.io)
	site: 'https://blog.digitalnouveau.com',
	integrations: [mdx(), sitemap()],
});
