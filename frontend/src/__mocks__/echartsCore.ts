/**
 * `echarts/core` as the Vitest tests see it (the alias in `vitest.config.ts`): the whole library, `'echarts'`.
 *
 * The app's `lib/components/charts/echarts.ts` imports `echarts/core` and registers the parts the charts draw with
 * `echarts.use`. Many tests stand a fake in for the library with `vi.mock('echarts', …)` — an `init` alone, say — and a
 * mock of `'echarts'` does not reach `'echarts/core'`. Through this module it does: every test keeps mocking `'echarts'`
 * as before. A fake has no `use`: registering on it does nothing, since a fake draws nothing.
 *
 * A consequence: in Vitest every series and component is registered, so a part that `echarts.ts` forgot to register
 * is not seen here. The gallery and the E2E are that check.
 */
import * as library from 'echarts';

export * from 'echarts';

/** The library's `use`, or nothing for a fake ECharts that has none. */
export const use: typeof library.use = (...parts) => ('use' in library && typeof library.use === 'function' ? library.use(...parts) : undefined);
