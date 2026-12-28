/** What the recorder takes out of an answer (`scripts/demo/scrub.mjs`). An image is loaded by the page itself, never through the demo's `fetch`: an address left in would reach the static site. */
import {expect, it} from 'vitest';
import {scrub} from '../../../../scripts/demo/scrub.mjs';

const BROKERS = '/api/v1/brokers';

it('leaves no address of the instance, whatever the field is called', () => {
    const served = '/api/v1/icons/aHR0cHM6Ly9leGFtcGxlLmNvbQ.c2lnbmF0dXJl';
    const broker = {id: 1, name: 'Broker', icon_url: served, portal_icon_url: served, written_tomorrow: '/api/v1/uploads/file/7', logos: [served], by_code: {a: served}};
    expect(scrub(BROKERS, {items: [broker]})).toEqual({items: [{id: 1, name: 'Broker', icon_url: null, portal_icon_url: null, written_tomorrow: null, logos: [null], by_code: {a: null}}]});
});

it('leaves no icon, portal or picture of another site', () => {
    const outside = 'https://example.com/favicon.ico';
    expect(scrub(BROKERS, {items: [{icon_url: outside, portal_url: outside, avatar_url: outside}]})).toEqual({items: [{icon_url: null, portal_url: null, avatar_url: null}]});
});

it('changes nothing else, the recording it was given included', () => {
    const answer = {items: [{name: 'About /api/ and icons', guide: '/mkdocs/en/', amount: '10.00', count: 0, closed: false, note: null, icon_url: 'x'}]};
    const before = structuredClone(answer);
    expect(scrub(BROKERS, answer)).toEqual({items: [{...answer.items[0], icon_url: null}]});
    expect(answer).toEqual(before);
});

it('the visitor has a neutral name, and looks at the administration', () => {
    const user = {id: 1, username: 'someone', email: 'someone@example.org', is_superuser: false, is_active: true};
    expect(scrub('/api/v1/auth/users/me/deletion-preview', {username: 'someone', brokers_deleted: [], transfers_unpaired: 0})).toEqual({username: 'Demo', brokers_deleted: [], transfers_unpaired: 0});
    expect(scrub('/api/v1/auth/me', {user})).toEqual({user: {...user, username: 'Demo', email: 'demo@example.com', is_superuser: true}});
});
