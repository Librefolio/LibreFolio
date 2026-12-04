/**
 * pluginCatalogues.ts — the lists of installed plugins, read once per session (rule E1): the enrichers, the asset price
 * providers, the broker import plugins and the FX providers. What may change them while the app runs is a save of the
 * plugin settings (`configured` and its companions): `savePluginSettings` calls `invalidatePluginCatalogues()`.
 */
import {zodiosApi} from '$lib/api';

import {createReferenceCatalogue} from './referenceCatalogue';

/** `GET /assets/enrichers`: `configured` is the instance's. */
export const enricherCatalogue = createReferenceCatalogue('enrichers', () => zodiosApi.list_enrichers_api_v1_assets_enrichers_get());

/** `GET /assets/provider`: `configured` and `missing_settings` are the signed-in user's. */
export const assetProviderCatalogue = createReferenceCatalogue('assetProviders', () => zodiosApi.list_providers_api_v1_assets_provider_get());

/** `GET /brokers/import/plugins`. */
export const importPluginCatalogue = createReferenceCatalogue('importPlugins', () => zodiosApi.list_plugins_api_v1_brokers_import_plugins_get());

/** `GET /fx/providers`: «About» lists them and the route pickers build their graph from it (`currencyGraphStore`); `configured` is the signed-in user's. */
export const fxProviderCatalogue = createReferenceCatalogue('fxProviders', () => zodiosApi.list_providers_api_v1_fx_providers_get());

export function invalidatePluginCatalogues(): void {
    for (const catalogue of [enricherCatalogue, assetProviderCatalogue, importPluginCatalogue, fxProviderCatalogue]) catalogue.invalidate();
}
