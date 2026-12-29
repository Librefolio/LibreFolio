/**
 * The static demo in a browser, with no backend: `demo-site/` behind a plain file server
 * (`node scripts/demo/make.mjs --make` writes it). `./dev.py mkdocs demo` runs this at its end.
 */
import {defineConfig, devices} from '@playwright/test';
import {DEMO_PREFIX} from './scripts/demo/build.mjs';

const PORT = process.env.LF_DEMO_PORT || process.env.TEST_PORT || '6041';
const ORIGIN = `http://127.0.0.1:${PORT}`;
process.env.LF_DEMO_ORIGIN = ORIGIN;

export default defineConfig({
    testDir: './e2e',
    testMatch: 'demo-site.spec.ts',
    outputDir: 'test-results/demo-site',
    fullyParallel: true,
    workers: 2,
    reporter: 'list',
    timeout: 120_000,
    expect: {timeout: 15_000},
    use: {baseURL: ORIGIN, screenshot: 'only-on-failure', reducedMotion: 'reduce'},
    projects: [
        {name: 'desktop', use: {...devices['Desktop Chrome'], viewport: {width: 1280, height: 720}}},
        {name: 'mobile', use: {...devices['iPhone 14 Pro Max'], browserName: 'chromium'}},
    ],
    webServer: {command: 'node scripts/demo/make.mjs --serve', env: {LF_DEMO_PORT: PORT}, url: `${ORIGIN}${DEMO_PREFIX}/demo/recording.json`, reuseExistingServer: false, timeout: 30_000},
});
