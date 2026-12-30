/** `$app/navigation` in the static demo: SvelteKit works with the addresses of the site, the app with its own (`demoAddress.ts`). */
import * as kit from '$app/navigation';
import type {AfterNavigate, BeforeNavigate, OnNavigate} from '@sveltejs/kit';
import {toSite} from '../demoAddress';
import {appNavigation} from './moved';

export * from '$app/navigation';

export const goto: typeof kit.goto = (address, options) => kit.goto(toSite(address), options);
export const preloadCode: typeof kit.preloadCode = (address) => kit.preloadCode(toSite(address));
export const preloadData: typeof kit.preloadData = (address) => kit.preloadData(toSite(address));
export const pushState: typeof kit.pushState = (address, state) => kit.pushState(toSite(address), state);
export const replaceState: typeof kit.replaceState = (address, state) => kit.replaceState(toSite(address), state);
export const afterNavigate: typeof kit.afterNavigate = (heard) => kit.afterNavigate((navigation: AfterNavigate) => heard(appNavigation(navigation)));
export const beforeNavigate: typeof kit.beforeNavigate = (heard) => kit.beforeNavigate((navigation: BeforeNavigate) => heard(appNavigation(navigation)));
export const onNavigate: typeof kit.onNavigate = (heard) => kit.onNavigate((navigation: OnNavigate) => heard(appNavigation(navigation)));
