/** `@sveltejs/kit` in the static demo (`navigation.ts`, beside this file): a page that sends elsewhere. */
import * as kit from '@sveltejs/kit';
import {toSite} from '../demoAddress';

export * from '@sveltejs/kit';

export const redirect: typeof kit.redirect = (status, address) => kit.redirect(status, toSite(address));
