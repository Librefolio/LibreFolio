/**
 * What the public demo shows in place of what the test database says (`scripts/demo/showcase.mjs`): no test name, no
 * supplier of prices or rates, and not one number changed. The texts are read from the seed itself, so a new test name
 * or description in it turns these red.
 */
import {readdirSync, readFileSync} from 'node:fs';
import {describe, expect, it} from 'vitest';
import {schemas} from '$lib/api/generated';
import {KEPT_SOURCES, KEPT_TAGS, leftovers, showcase, SUPPLIERS} from '../../../../scripts/demo/showcase.mjs';

const repository = (path: string) => new URL(`../../../../../${path}`, import.meta.url);
/** The seed is two files: the rows made for the tests, and the year of operations of the user «Demo». */
const [seed, year] = ['populate_mock_data.py', 'demo_year.py'].map((file) => readFileSync(repository(`backend/test_scripts/test_db/${file}`), 'utf8'));
const written = `${seed}\n${year}`;

/** Every literal the seed gives a name, a description or a note. */
const seeded = (key: string) => [...written.matchAll(new RegExp(`(?<![\\w])${key}"?\\s*[=:]\\s*"((?:[^"\\\\]|\\\\.)*)"`, 'g'))].map((found) => found[1]);
const NAMES = [...seeded('display_name'), ...seeded('name')];
const TEXTS = [...seeded('description'), ...seeded('short_description'), ...seeded('notes')];
const SEEDED_TAGS = [...written.matchAll(/(?<![\w])tags="([^"]*)"/g), ...seed.matchAll(/auto_tags\.append\("([^"]*)"\)/g)].flatMap((found) => found[1].split(','));

const clean = <T>(value: T): T => showcase(value) as T;

describe('the seed, as the demo shows it', () => {
    it('is read: names, texts and tags are found', () => {
        expect(NAMES).toContain('Hidden Admin Broker');
        expect(NAMES).toContain('Test KRW Stock');
        expect(TEXTS).toContain('2:1 forward split (test marker)');
        expect(SEEDED_TAGS).toContain('wac-test');
    });

    it('is read in both its files: the year writes a name, texts and tags where they are looked for', () => {
        expect(NAMES).toContain('Harbourlane Savings');
        expect(TEXTS).toEqual(expect.arrayContaining(['Monthly savings', 'Order commission', 'Tax withheld on the interest', 'Trimmed: it weighed too much']));
        expect([...year.matchAll(/(?<![\w])tags="([^"]*)"/g)].length).toBeGreaterThan(10);
    });

    it('needs no change where a person could have written it: the year reads the same in the demo', () => {
        const words = [...year.matchAll(/(?<![\w])(?:description|name)"?\s*[=:]\s*"([^"]*)"/g)].map((found) => found[1]);
        expect(words.length).toBeGreaterThan(25);
        expect(words.map((description) => clean({broker_id: 1, quantity: '1', description}).description)).toEqual(words);
        expect(words.map((display_name) => clean({display_name}).display_name)).toEqual(words);
    });

    it('has no test name left in any name', () => {
        const names = NAMES.map((name) => clean({display_name: name}).display_name);
        expect(names.filter((name) => /\btest\b|hidden|\b20\d\d\b|\bFb\d\d\b/i.test(name))).toEqual([]);
        expect(leftovers(names)).toEqual([]);
    });

    /** The two records of an answer whose description a user writes. */
    const transaction = (description: string) => ({broker_id: 1, quantity: '1', description});
    const broker = (description: string) => ({allow_cash_overdraft: false, description});

    it('has no test text and no supplier left in any description or note', () => {
        const texts = [
            ...seeded('description').map((description) => clean(transaction(description)).description),
            ...seeded('description').map((description) => clean(broker(description)).description),
            // An asset's description reaches an answer as a value of its profile.
            ...seeded('short_description').map((value) => clean({value}).value),
            ...seeded('notes').map((notes) => clean({notes}).notes),
        ].filter((one): one is string => one !== null);
        expect(texts.filter((one) => /\btest\b|fixture|scenario pair|hidden|asset-attached|\bbackend\b|^\[|\bmaturing 20\d\d|\bFeb 20\d\d/i.test(one))).toEqual([]);
        expect(texts.filter((one) => /\b(OWNER|EDITOR|VIEWER)\b/.test(one))).toEqual([]);
        expect(leftovers(texts)).toEqual([]);
        expect(texts).toContain('2:1 forward split');
    });

    it('empties a description a user wrote that speaks of a test', () => {
        const spoken = [
            '[Asym-a] AAPL IB ↔ Directa (OWNER↔EDITOR=full)',
            '[balance-safe] Auto-prefund after market repricing',
            'Apple dividend (admin-only broker, hidden from e2e_test_user)',
            'AAPL custody fee (asset-attached, feeds lot cost allocation)',
            'Withdrawal on EDITOR broker',
            'Partner discoverable by backend',
            'AAPL Directa EUR - WAC FX test',
        ];
        for (const description of spoken) {
            expect(clean(transaction(description)).description).toBeNull();
            expect(clean(broker(description)).description).toBeNull();
        }
        expect(clean(transaction('The owner of the account pays the fee')).description).toBe('The owner of the account pays the fee');
    });

    it('leaves what the app and its plugins say of themselves', () => {
        const itself = {
            scenarios: [{id: 'shock', kind: 'hypothetical', name: 'Shock', description: 'A stress test of the portfolio', defaults: {}}],
            params: [{key: 'selector', type: 'string', label: 'Selector', description: 'Press «Test» to try it, hidden fields included'}],
            brokers: [{code: 'broker_x', description: 'Reads the test export of the bank'}],
        };
        expect(clean(itself)).toEqual(itself);
    });

    it('empties only where the schema takes an empty description', () => {
        type Shape = Record<string, {safeParse: (input: unknown) => {success: boolean}}>;
        const written = Object.entries(schemas as unknown as Record<string, {shape?: Shape}>).filter(([, {shape}]) => shape?.description && ((shape.broker_id && shape.quantity) || shape.allow_cash_overdraft));
        expect(written.map(([name]) => name)).toEqual(expect.arrayContaining(['TXReadItem', 'BRReadItem']));
        expect(written.filter(([, {shape}]) => !shape!.description.safeParse(null).success).map(([name]) => name)).toEqual([]);
    });

    it('cuts only the aside from a note', () => {
        expect(clean({notes: '2:1 forward split (test marker)'})).toEqual({notes: '2:1 forward split'});
        expect(clean({notes: 'Recent dividend (test event picker)'})).toEqual({notes: 'Recent dividend'});
        expect(clean({notes: 'Quarterly dividend (second payment)'})).toEqual({notes: 'Quarterly dividend (second payment)'});
    });

    it('keeps only the tags a person could have written', () => {
        const allowed = ['core', 'fees', 'giroconto', 'long-term', 'rebalance', 'review', 'speculative'];
        expect([...KEPT_TAGS].sort()).toEqual(allowed);
        expect(clean({tags: SEEDED_TAGS}).tags.filter((tag) => !allowed.includes(tag))).toEqual([]);
        expect(clean({tags: ['access-test', 'rebalance', 'something-new']})).toEqual({tags: ['rebalance']});
        expect(clean({tags: ['wac-test']})).toEqual({tags: []});
        expect(clean({tags: 'balance-safe,core'})).toEqual({tags: 'core'});
        expect(clean({tags: 'delete-safe'})).toEqual({tags: null});
        // A new test tag of the seed goes anyway; this says so in `leftovers` too, for wherever it is not a `tags` field.
        expect(SEEDED_TAGS.filter((tag) => !KEPT_TAGS.has(tag) && leftovers({value: tag}).length === 0)).toEqual([]);
    });
});

describe('the exchange routes of the seed', () => {
    it('are one per pair: two would read the same under «Simulated»', () => {
        const from = seed.slice(seed.indexOf('def populate_fx_currency_pair_sources'));
        const body = from.slice(0, from.indexOf('\ndef ', 1));
        const pairs = [...body.matchAll(/^\s*\("([A-Z]{3})", "([A-Z]{3})", \[/gm), ...body.matchAll(/base="([A-Z]{3})",\s*quote="([A-Z]{3})"/g)].map((found) => `${found[1]}/${found[2]}`);
        expect(pairs.length).toBeGreaterThan(20);
        expect(pairs.filter((pair, index) => pairs.indexOf(pair) !== index)).toEqual([]);
    });
});

describe('the suppliers', () => {
    /** The code each installed plugin answers with: a new one must be hidden, or kept on purpose. */
    const plugins = ['asset_source_providers', 'fx_providers', 'enricher_providers'].flatMap((family) => {
        const folder = `backend/app/services/${family}`;
        const files = readdirSync(repository(folder), {recursive: true, encoding: 'utf8'}).filter((file) => file.endsWith('.py') && file.includes('/'));
        return files.map((file) => ({plugin: `${family}/${file.split('/')[0]}`, source: readFileSync(repository(`${folder}/${file}`), 'utf8')}));
    });
    const codesIn = (source: string) => [...source.matchAll(/def (?:provider_)?code\(self\)[^:]*:\s*(?:"""(?:(?!""")[\s\S])*"""\s*)?return "([^"]+)"|^    code = "([^"]+)"/gm)].map((found) => found[1] ?? found[2]);
    const codes = plugins.flatMap(({source}) => codesIn(source));

    it('have a code this test can read, in every plugin folder', () => {
        const silent = [...new Set(plugins.map(({plugin}) => plugin))].filter((plugin) => !plugins.some((one) => one.plugin === plugin && codesIn(one.source).length > 0));
        expect(silent).toEqual([]);
    });

    it('are all hidden or kept on purpose', () => {
        expect(codes).toEqual(expect.arrayContaining(['yfinance', 'justetf', 'ECB', 'MANUAL', 'scheduled_investment', 'esma']));
        expect(codes.filter((code) => !SUPPLIERS.has(code) && !KEPT_SOURCES.has(code))).toEqual([]);
    });

    it('read «Simulated» in every field that names a source', () => {
        const answer = {
            provider_code: 'yfinance',
            source_plugin_key: 'manual_seed',
            source: 'justetf',
            previous_source: 'borsa_italiana',
            providers_used: ['ECB', 'MOCKFX', 'FED'],
            chain_steps: [{from: 'EUR', to: 'KRW', provider: 'MOCKFX_FAIL'}],
        };
        expect(clean(answer)).toEqual({
            provider_code: 'Simulated',
            source_plugin_key: 'Simulated',
            source: 'Simulated',
            previous_source: 'Simulated',
            providers_used: ['Simulated'],
            chain_steps: [{from: 'EUR', to: 'KRW', provider: 'Simulated'}],
        });
    });

    it('hide inside the two composed forms', () => {
        expect(clean({source: 'provider:justetf', provider_used: 'CHAIN:ECB+BOE'})).toEqual({source: 'provider:Simulated', provider_used: 'CHAIN:Simulated+Simulated'});
    });

    it('keep what is not a supplier', () => {
        const answer = [{source: 'MANUAL'}, {source: 'user'}, {source: 'legacy'}, {provider_code: 'scheduled_investment'}, {source: 'db:last_known'}, {valuation_source: 'MARKET_PRICE'}, {provider_code: null}];
        expect(clean(answer)).toEqual(answer);
    });

    it('leave alone the same letters elsewhere: BDI is also Burundi, SNB a ticker', () => {
        const answer = {country_codes: ['BDI'], identifier_ticker: 'SNB', currency: 'EUR'};
        expect(clean(answer)).toEqual(answer);
    });

    it('lose their place on a profile: no asset says which supplier it is read from', () => {
        const bound = {enrichers: {config: {justetf: {identifier_type: 'ISIN', identifier: 'IE000BI8OT95'}}, state: {justetf: {status: 'ok'}}}};
        expect(clean(bound)).toEqual({enrichers: null});
    });

    it('stay in the catalogue of the installed plugins, without logos, and the test plugins leave it', () => {
        const catalogue = {
            providers: [
                {code: 'justetf', name: 'JustETF', description: 'Prices from JustETF', icon_url: 'https://www.justetf.com/favicon.ico'},
                {code: 'ECB', name: 'European Central Bank', icon_url: '/api/v1/icons/abc.def'},
                {code: 'mockprov', name: 'Mock provider'},
            ],
            enrichers: [{code: 'borsa_italiana', name: 'Borsa Italiana', icon_url: null}, {code: 'mockenrich'}],
            default_order: {STOCK: ['justetf', 'mockenrich', 'coingecko'], BOND: ['borsa_italiana']},
        };
        const out = clean(catalogue);
        expect(out.providers.map((one) => [one.code, one.name, one.icon_url])).toEqual([
            ['justetf', 'JustETF', null],
            ['ECB', 'European Central Bank', null],
        ]);
        expect(out.enrichers.map((one) => one.code)).toEqual(['borsa_italiana']);
        expect(out.default_order).toEqual({STOCK: ['justetf', 'coingecko'], BOND: ['borsa_italiana']});
        expect(leftovers(out)).toEqual([]);
        expect(leftovers({justetf: {status: 'ok'}})).toHaveLength(1);
    });

    it('stay in the list of their settings and in the one of the libraries, where the test plugins have no place', () => {
        const label_key = 'pluginSettings.asset.borsa_italiana.label.preferred_language';
        const settings = clean({
            plugins: [
                {plugin_code: 'borsa_italiana', plugin_name: 'Borsa Italiana', fields: [{label_key}]},
                {plugin_code: 'mockprov', plugin_name: 'Mock'},
            ],
        });
        expect(settings.plugins).toEqual([{plugin_code: 'borsa_italiana', plugin_name: 'Borsa Italiana', fields: [{label_key}]}]);
        expect(leftovers(settings)).toEqual([]);
        expect(leftovers({backend_dependencies: [{name: 'Yfinance'}]})).toEqual([]);
        expect(leftovers({dependencies: [{name: 'Yfinance'}]})).toHaveLength(1);
    });

    it("have «Simulated» listed among the asset providers, or an asset's form would show none", () => {
        const listed = [
            {code: 'yfinance', name: 'Yahoo Finance', description: 'Market prices', supports_search: true, tier: 'community'},
            {code: 'mockprov', name: 'Mock', description: 'Mock', supports_search: true, tier: 'community'},
        ];
        const out = clean(listed);
        expect(out.map((one) => one.code)).toEqual(['yfinance', 'Simulated']);
        expect(schemas.FAProviderInfo.safeParse(out[1]).success).toBe(true);
        expect(clean(out)).toEqual(out);
        // The enrichers' and the exchange rates' catalogues price no asset.
        expect(clean([{code: 'justetf', supports_search: true}]).map((one) => one.code)).toEqual(['justetf']);
        expect(clean([{code: 'ECB', base_currencies: ['EUR']}]).map((one) => one.code)).toEqual(['ECB']);
    });
});

describe('addresses and logos', () => {
    it('are emptied, whoever they belong to', () => {
        const fields = {user_url: 'https://investor.apple.com', provider_url: 'https://example.org/x', portal_url: 'https://www.degiro.com', portal_icon_url: '/api/v1/icons/a.b', icon_url: '/icons/x.png', avatar_url: '/api/v1/uploads/file/1'};
        expect(clean(fields)).toEqual({user_url: null, provider_url: null, portal_url: null, portal_icon_url: null, icon_url: null, avatar_url: null});
        expect(clean({docs_url: '/mkdocs/user/fx/providers/ecb/', icon_url: null})).toEqual({docs_url: '/mkdocs/user/fx/providers/ecb/', icon_url: null});
    });

    it("of this instance go too, under any name: they carry a supplier's site inside", () => {
        expect(clean({icon: '/api/v1/icons/aHR0cHM.sig', logo: '/api/v1/icons/aHR0cHM.sig'})).toEqual({icon: null, logo: null});
        expect(clean({icon: '📈'})).toEqual({icon: '📈'});
        expect(leftovers({logo: '/api/v1/icons/aHR0cHM.sig'})).toHaveLength(1);
    });

    it("in a supplier's parameters or in any identifier are replaced like an identifier", () => {
        const out = clean({identifier_other: 'https://some.example.org/quote', provider_params: {url: 'https://some.example.org/quote', current_css_selector: '.value', nested: [{history_url: 'https://other.example.org/h'}]}});
        const stand = /^https:\/\/example\.com\/[0-9a-f]{8}$/;
        expect(out.identifier_other).toMatch(stand);
        expect(out.provider_params.url).toBe(out.identifier_other);
        expect(out.provider_params.nested[0].history_url).toMatch(stand);
        expect(out.provider_params.current_css_selector).toBe('.value');
        expect(clean(out)).toEqual(out);
    });

    it('lead nowhere outside: a link to another site goes, the guide stays', () => {
        const links = {help_url: 'https://registers.esma.europa.eu/x', provider_help_url: '/mkdocs/user/assets/providers/justetf/', support_url: 'mailto:help@example.org', terms_url: 'https://example.org/tos', page_urls: {justetf: 'https://www.justetf.com/x'}};
        expect(clean(links)).toEqual({help_url: null, provider_help_url: '/mkdocs/user/assets/providers/justetf/', support_url: 'mailto:help@example.org', terms_url: null, page_urls: {}});
        expect(leftovers({docs_url: 'https://example.org/page'})).toHaveLength(1);
        expect(leftovers({$schema: 'https://json-schema.org/draft/2020-12/schema'}), 'the catalogue of the Tools carries it').toEqual([]);
        expect(leftovers({$schema: 'https://example.org/schema'})).toHaveLength(1);
        expect(leftovers({text: 'See https://example.org/page'})).toHaveLength(1);
    });

    it('used as identifiers stay one per asset, and say nothing', () => {
        const assignments = [{identifier: 'https://www.kitco.com/charts/livegold.html'}, {identifier: 'https://www.borsaitaliana.it/borsa/obbligazioni/mot/btp/scheda/IT0005634800.html'}, {identifier: 'IE000BI8OT95'}];
        const out = clean(assignments).map((one) => one.identifier);
        expect(out[0]).toMatch(/^https:\/\/example\.com\/[0-9a-f]{8}$/);
        expect(out[1]).toMatch(/^https:\/\/example\.com\/[0-9a-f]{8}$/);
        expect(out[0]).not.toBe(out[1]);
        expect(out[2]).toBe('IE000BI8OT95');
        expect(clean(clean(assignments))).toEqual(clean(assignments));
    });
});

describe('the answers still parse', () => {
    // Every field the demo rewrites, against the schema the app checks each answer with.
    it.each([
        ['TXReadItem', 'description', null],
        ['TXReadItem', 'tags', []],
        ['BRReadItem', 'description', null],
        ['BRReadItem', 'portal_url', null],
        ['BRReadItem', 'portal_icon_url', null],
        ['BRReadItem', 'icon_url', null],
        ['FAinfoResponse', 'user_url', null],
        ['FAinfoResponse', 'icon_url', null],
        ['FAinfoResponse', 'identifier', 'https://example.com/0'],
        ['FAinfoResponse', 'provider_code', 'Simulated'],
        ['FAEnricherInfo', 'icon', null],
        ['FAAssetMetadataResponse', 'enrichers', null],
        ['FAProviderAssignmentReadItem', 'provider_code', 'Simulated'],
        ['FAProviderAssignmentReadItem', 'provider_url', null],
        ['FAPricePoint', 'source_plugin_key', 'Simulated'],
    ] as const)('%s.%s accepts %j', (schema, field, value) => {
        // Every schema listed is an object schema; some are declared as a plain `ZodType`, which hides `shape`.
        const {shape} = schemas[schema] as unknown as {shape: Record<string, {safeParse: (input: unknown) => {success: boolean}}>};
        expect(shape[field]?.safeParse(value).success).toBe(true);
    });
});

describe('the test users', () => {
    it('take ordinary names and addresses', () => {
        const users = [
            {username: 'e2e_test_admin', email: 'e2eadmin@test.example.com'},
            {username: 'e2e_test_user', email: 'e2e@test.example.com'},
            {username: 'e2e_user_alice', email: 'alice@test.example.com'},
            {user_name: 'e2e_test_user2', email: 'e2e2@test.example.com'},
        ];
        expect(clean(users)).toEqual([
            {username: 'Charlie', email: 'charlie@example.com'},
            {username: 'Alex', email: 'alex@example.com'},
            {username: 'Alice', email: 'alice@example.com'},
            {user_name: 'Robin', email: 'robin@example.com'},
        ]);
    });

    /** Every account of the test database: those of the tests, and the user «Demo» of the year of operations. */
    const seeded = () => [...`${seed}\n${year}`.matchAll(/(?:\("(e2e_[a-z0-9_]+)", |DEMO_USER = \{"username": )"([^"]+)"(?:, "email": "([^"]+)")?/g)].map((found) => (found[1] ? {username: found[1], email: found[2]} : {username: found[2], email: found[3]}));

    it('covers every user of the seed', () => {
        const users = seeded();
        expect(users.length).toBeGreaterThan(5);
        expect(users).toContainEqual({username: 'Demo', email: 'demo@test.example.com'});
        expect(leftovers(clean(users))).toEqual([]);
    });

    it('gives each one a name and an address of its own, and keeps «Demo» for the user of that name', () => {
        const users = clean(seeded());
        expect(users).toContainEqual({username: 'Demo', email: 'demo@example.com'});
        expect(users.filter(({username}) => username === 'Demo')).toHaveLength(1);
        for (const field of ['username', 'email'] as const) expect(new Set(users.map((user) => user[field])).size, field).toBe(users.length);
    });
});

describe('only the words change', () => {
    const answer = {
        as_of: '2026-12-22',
        items: [
            {asset_id: 7, asset_name: 'Test KRW Stock', broker_name: 'Hidden Admin Broker', quantity: '10.000000', weight: 0.25, date: '2028-01-15', broker_id: 1, description: '[wac-test] BUY AAPL 10@150', tags: ['wac-test'], source: 'yfinance'},
            {asset_id: 2, asset_name: 'BTP Italia 2028', value: '10956.03', description: 'Transfer BTC Coinbase ↔ IB', tags: ['rebalance']},
        ],
        by_name: {'BTP Più Sc Fb33 EUR': 1},
        message: 'Missing rate for Test KRW Stock',
    };

    it('renames a name wherever it stands, a sentence and a key included', () => {
        const out = clean(answer);
        expect(out.items.map((one) => one.asset_name)).toEqual(['Korea Tech Stock', 'BTP Italia']);
        expect(out.items[0].broker_name).toBe('Personal Account');
        expect(out.by_name).toEqual({'BTP Più': 1});
        expect(out.message).toBe('Missing rate for Korea Tech Stock');
    });

    it('changes no number, no date and no order', () => {
        const figures = (value: unknown): unknown[] => (value !== null && typeof value === 'object' ? Object.values(value).flatMap(figures) : typeof value === 'number' || /^-?\d+(\.\d+)?$|^\d{4}-\d{2}-\d{2}/.test(String(value)) ? [value] : []);
        expect(figures(clean(answer))).toEqual(figures(answer));
        expect(Object.keys(clean(answer))).toEqual(Object.keys(answer));
        expect(clean(answer).items.map((one) => Object.keys(one))).toEqual(answer.items.map((one) => Object.keys(one)));
    });

    it('leaves its input alone, and a second pass changes nothing', () => {
        const copy = structuredClone(answer);
        const once = clean(answer);
        expect(answer).toEqual(copy);
        expect(clean(once)).toEqual(once);
    });

    it('takes no fingerprint for a word of the tests: its digits may read e2e by chance', () => {
        const chance = ['532f773fa3eb630ac556928c61e2ee58dbb8a80fe8620d7f4880fa4c2f7ae2e9', '917bc946-1b80-4e2e-8aa8-d5a6c055587a', 'fx:EUR/USD:2027-02-11:aae2e0f1b2c3'];
        expect(leftovers({chance})).toEqual([]);
        expect(leftovers({value: ['e2e', 'e2e_user_abcdefabcdef', 'e2eadmin']})).toHaveLength(3);
    });

    it('says what is left, with where it is', () => {
        expect(leftovers({items: [{note: 'seen by e2e_test_user'}]})).toEqual([expect.stringContaining('items.0.note')]);
        expect(leftovers({provider: 'ECB'})).toEqual([expect.stringContaining('provider')]);
        expect(leftovers(clean(answer))).toEqual([]);
    });
});
