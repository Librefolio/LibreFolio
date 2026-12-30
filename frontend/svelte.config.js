import adapter from '@sveltejs/adapter-static';
import {vitePreprocess} from '@sveltejs/vite-plugin-svelte';

console.log('[DEBUG] loaded svelte.config.js', import.meta.url);

// The static demo (`./dev.py front build --demo`): its own folder, its script in the pages. Any other build is untouched.
const demo = process.env.LF_DEMO === '1' ? await import('./scripts/demo/build.mjs') : null;
const output = demo ? 'build-demo' : 'build';

// Use static adapter to generate static files that FastAPI can serve
const staticAdapter = adapter({
    pages: output,
    assets: output,
    fallback: '200.html', // SPA fallback for dynamic routes
    precompress: false,
    strict: false, // Allow pages that cannot be prerendered
});

/** @type {import('@sveltejs/kit').Config} */
const config = {
    // Consult https://svelte.dev/docs/kit/integrations
    // for more information about preprocessors
    preprocess: vitePreprocess({script: true}),

    kit: {
        adapter: demo ? demo.demoAdapter(staticAdapter, output) : staticAdapter,
        alias: {
            // Test-only harness (see src/__tests__/component.ts). Declared here
            // rather than in tsconfig because SvelteKit regenerates
            // .svelte-kit/tsconfig.json from this map: adding it by hand there
            // would be overwritten on the next sync, and svelte-check would go
            // back to reporting "cannot find module '$test/component'".
            $test: 'src/__tests__',
        },
        paths: {
            // Empty base means use relative paths from current URL
            base: demo ? demo.DEMO_PREFIX : '',
        },
        // The page has files written without the base, as `/favicon.png`: the demo's are moved after the build (`demoPage`).
        ...(demo ? {prerender: {handleHttpError: 'ignore'}} : {}),
    },
};

export default config;
