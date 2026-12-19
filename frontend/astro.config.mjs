// @ts-check
import { defineConfig } from 'astro/config';

import node from '@astrojs/node';
import react from '@astrojs/react';
import tailwindcss from '@tailwindcss/vite';

// Every page renders on request: an app shows data that changes. A page without data may set
// `export const prerender = true` and is then built once, as a file.
export default defineConfig({
  output: 'server',
  adapter: node({ mode: 'standalone' }),
  integrations: [react()],
  server: { host: true, port: 3000 },
  vite: {
    plugins: [tailwindcss()],
    // Only `astro build` bundles every dependency: the runtime image has no node_modules.
    // In `astro dev` a full bundle fails with "require is not defined".
    ssr: process.argv.includes('build') ? { noExternal: true } : {},
    server: { allowedHosts: true },
  },
});
