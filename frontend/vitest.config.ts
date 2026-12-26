import {defineConfig} from 'vitest/config';
import {svelte} from '@sveltejs/vite-plugin-svelte';
import {svelteTesting} from '@testing-library/svelte/vite';
import path from 'path';
import {lucideIcons} from './scripts/vitest-lucide-icons.mjs';

export default defineConfig({
    // I due plugin servono solo ai *component test*: senza di loro un `.svelte`
    // importato da un test è un file di testo. Sono innocui per i test puramente
    // TS — trasformano solo i `.svelte` — quindi non serve una seconda config.
    // `svelteTesting` aggiunge la condizione di risoluzione `browser` (Svelte 5
    // in Node risolverebbe la build server, che non produce DOM) e lo smontaggio
    // automatico dei componenti fra un test e l'altro.
    // `lucideIcons` (Vitest only): an `import {X} from 'lucide-svelte'` would compile every icon of the package, once per
    // test file (about 8 s of the 10 s a hook has). The plugin loads just the icons each file names.
    plugins: [lucideIcons({root: __dirname}), svelte(), svelteTesting()],
    // The static demo switch (vite.config.ts), off as in every normal build: the (app) layout reads it as it loads.
    define: {__LF_DEMO__: 'false'},
    test: {
        include: ['src/**/*.test.ts'],
        // The `@embedpdf/*` packages are direct dependencies (package.json), so Vitest externalizes them and Node would load
        // their `.wasm?url` and `.ttf` imports as modules. Inlined, Vite resolves them as asset URLs, as the build does.
        server: {deps: {inline: [/@embedpdf\//]}},
        // The translation catalogue (src/lib/i18n/<lang>.json) is generated from its sources and not tracked:
        // generate it once before any test imports or reads it.
        globalSetup: ['./scripts/i18n-catalog-build.mjs'],
        // A request that no test stands in for fails at once, instead of leaving for a server that is not there.
        setupFiles: ['./src/__tests__/noNetwork.ts'],
        // A hook that loads a component also compiles what it imports. Measured and with the machine full, that took more
        // than Vitest's own limits, 10 s for a hook and 5 s for a test, and seven files lost 165 tests (25/12/2026). Only a
        // measured run has more time: elsewhere Vitest's limits stay.
        hookTimeout: process.env.COVERAGE_JS === '1' ? 60_000 : 10_000,
        testTimeout: process.env.COVERAGE_JS === '1' ? 30_000 : 5_000,
        // L'ambiente resta `node` per i ~190 test esistenti, che non toccano il DOM
        // e in jsdom pagherebbero l'avvio senza guadagnarci nulla. I component test
        // lo chiedono file per file con `// @vitest-environment jsdom` in testa.
        coverage: {
            // Acceso da ./dev.py test --coverage js|all, che esporta COVERAGE_JS=1.
            // I sottoprocessi lo ereditano, quindi non serve toccare le 8
            // invocazioni di vitest sparse nel runner.
            enabled: process.env.COVERAGE_JS === '1',
            // Per estensione, non `src/**`: quel glob prendeva anche i file che
            // non sono codice — l'istanbul provider ha provato a strumentare un
            // `.DS_Store` e la corsa è morta con un SyntaxError su dati binari.
            include: ['src/**/*.{js,ts,svelte}'],
            exclude: ['src/**/*.test.ts', 'src/**/__tests__/**', 'src/**/__mocks__/**', 'src/app.d.ts'],
            // `istanbul` invece del provider V8, e la ragione è misurabile: su un
            // componente con un solo `{#if}` esercitato da entrambi i lati, V8
            // riporta un branch map **vuoto** mentre istanbul riporta i due rami.
            // Il compilatore Svelte trasforma il markup condizionale in closure che
            // V8 non riconosce come decisioni, quindi ogni `{#if}` dell'app era
            // fuori dal conto e solo i blocchi `<script>` venivano misurati.
            //
            // Vale anche per il denominatore condiviso con gli E2E: quelli girano su
            // un build strumentato dallo stesso istanbul (`COVERAGE_INSTRUMENT=1` in
            // vite.config.ts), quindi le due misure ora parlano delle stesse
            // posizioni invece di due compilazioni diverse dello stesso file.
            provider: 'istanbul',
            // Il formato di scambio con il livello E2E. Ogni invocazione di
            // vitest scrive in una cartella propria perché il runner lo lancia
            // una volta per categoria: con una cartella condivisa l'ultima corsa
            // cancellerebbe le precedenti. `frontend/scripts/js-coverage-report.js`
            // le riunisce poi in un report solo.
            reporter: ['json'],
            // Scrive anche quando un test è rosso: senza questo Vitest 4 non produce
            // nessuna coverage per la run, e un solo test rosso nascondeva quella di
            // tutto il gruppo (il registro del runner non distingue «niente» da «rosso»).
            reportOnFailure: true,
            // La cartella la sceglie il runner (`LF_VITEST_COVERAGE_DIR`, relativa a
            // `frontend/`: `coverage-js/unit/<categoria>-<n>`), così sa dove cercarla. Una
            // chiamata diretta a vitest, che nessuno ha nominato, ne ha una datata.
            reportsDirectory: process.env.LF_VITEST_COVERAGE_DIR ?? `coverage-js/unit/${Date.now().toString(36)}-${process.pid}`,
        },
    },
    resolve: {
        alias: {
            $lib: path.resolve(__dirname, 'src/lib'),
            $test: path.resolve(__dirname, 'src/__tests__'),
            '$app/navigation': path.resolve(__dirname, 'src/__mocks__/$app/navigation.ts'),
            '$app/environment': path.resolve(__dirname, 'src/__mocks__/$app/environment.ts'),
            '$app/stores': path.resolve(__dirname, 'src/__mocks__/$app/stores.ts'),
            // `echarts/core` is the whole library in the tests, so that `vi.mock('echarts', …)` still reaches the app's
            // charts (src/__mocks__/echartsCore.ts).
            'echarts/core': path.resolve(__dirname, 'src/__mocks__/echartsCore.ts'),
        },
    },
});
