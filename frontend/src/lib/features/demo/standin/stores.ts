/** `$app/stores` in the static demo (`navigation.ts`, beside this file). */
import type {Readable} from 'svelte/store';
import * as kit from '$app/stores';
import {appNavigation, appPage} from './moved';

export * from '$app/stores';

const changed = <Told>(store: Readable<Told>, change: (now: Told) => Told): Readable<Told> => ({subscribe: (run, invalidate) => store.subscribe((now) => run(change(now)), invalidate)});

export const page: typeof kit.page = changed(kit.page, appPage);
export const navigating: typeof kit.navigating = changed(kit.navigating, (now) => (now ? appNavigation(now) : now));
