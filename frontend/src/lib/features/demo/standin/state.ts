/** `$app/state` in the static demo (`navigation.ts`, beside this file). */
import * as kit from '$app/state';
import {appNavigation, appPage} from './moved';

export * from '$app/state';

export const page: typeof kit.page = appPage(kit.page);
export const navigating: typeof kit.navigating = appNavigation(kit.navigating);
