import { defineConfig } from 'astro/config';

// Replace `site` with the final domain once it is connected on Netlify.
export default defineConfig({
  site: 'https://niravmachinesindia.com',
  trailingSlash: 'always',
  build: { format: 'directory', inlineStylesheets: 'auto' },
  compressHTML: true,
  // 'class' lets a parent's scoped styles reach the root element of child components it passes a class to.
  scopedStyleStrategy: 'class',
  prefetch: { prefetchAll: false, defaultStrategy: 'hover' },
});
