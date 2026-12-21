// The entity directory: A#/B#/F# refs for the assets, brokers and FX pair of a snapshot.
import {pipeTable, scalar} from './tables';
import {type JsonRecord, isRecord, records} from './types';

export interface AssetDirectoryEntry {
    readonly assetId: string;
    displayName?: unknown;
    ticker?: unknown;
    isin?: unknown;
    cusip?: unknown;
    sedol?: unknown;
    figi?: unknown;
    other?: unknown;
    currency?: unknown;
    assetType?: unknown;
    quoteBaseQuantity?: unknown;
}

export interface BrokerDirectoryEntry {
    readonly brokerId: string;
    name?: unknown;
}

export interface EntityDirectory {
    readonly assetRefById: ReadonlyMap<string, string>;
    readonly brokerRefById: ReadonlyMap<string, string>;
    readonly fxRef?: string;
    readonly content: string;
}

export function mergeAssetEntry(entries: Map<string, AssetDirectoryEntry>, assetIdValue: unknown, values: Partial<AssetDirectoryEntry>): void {
    if (assetIdValue === undefined || assetIdValue === null) return;
    const assetId = scalar(assetIdValue);
    const current = entries.get(assetId) ?? {assetId};
    entries.set(assetId, {
        ...current,
        ...Object.fromEntries(Object.entries(values).filter(([, value]) => value !== undefined && value !== null && value !== '')),
        assetId,
    });
}

export function mergeBrokerEntry(entries: Map<string, BrokerDirectoryEntry>, brokerIdValue: unknown, name: unknown): void {
    if (brokerIdValue === undefined || brokerIdValue === null) return;
    const brokerId = scalar(brokerIdValue);
    const current = entries.get(brokerId) ?? {brokerId};
    entries.set(brokerId, {
        ...current,
        ...(name !== undefined && name !== null && name !== '' ? {name} : {}),
        brokerId,
    });
}

export function collectDirectories(sections: readonly JsonRecord[], target: unknown, providedDirectory: unknown): EntityDirectory {
    const assets = new Map<string, AssetDirectoryEntry>();
    const brokers = new Map<string, BrokerDirectoryEntry>();
    if (isRecord(providedDirectory)) {
        for (const asset of records(providedDirectory.assets) ?? []) {
            mergeAssetEntry(assets, asset.asset_id, {
                displayName: asset.display_name,
                ticker: asset.ticker,
                isin: asset.isin,
                cusip: asset.cusip,
                sedol: asset.sedol,
                figi: asset.figi,
                other: asset.other_identifiers,
                currency: asset.currency,
                assetType: asset.asset_type,
                quoteBaseQuantity: asset.quote_base_quantity,
            });
        }
        for (const broker of records(providedDirectory.brokers) ?? []) {
            mergeBrokerEntry(brokers, broker.broker_id, broker.display_name);
        }
    }
    for (const section of sections) {
        const componentId = scalar(section.component_id);
        const payload = isRecord(section.payload) ? section.payload : undefined;
        if (!payload) continue;
        if (componentId === 'asset.identity') {
            const identifiers = isRecord(payload.identifiers) ? payload.identifiers : {};
            mergeAssetEntry(assets, payload.asset_id, {
                displayName: payload.display_name,
                ticker: identifiers.ticker,
                isin: identifiers.isin,
                cusip: identifiers.cusip,
                sedol: identifiers.sedol,
                figi: identifiers.figi,
                other: identifiers.other,
                currency: payload.currency,
                assetType: payload.asset_type,
                quoteBaseQuantity: payload.quote_base_quantity,
            });
        }
        const visit = (value: unknown): void => {
            if (Array.isArray(value)) {
                for (const nested of value) visit(nested);
                return;
            }
            if (!isRecord(value)) return;
            if (value.asset_id !== undefined) {
                mergeAssetEntry(assets, value.asset_id, {
                    displayName: value.asset_name ?? value.display_name,
                    ticker: value.asset_ticker,
                    isin: value.asset_isin,
                    cusip: value.asset_cusip,
                    sedol: value.asset_sedol,
                    figi: value.asset_figi,
                    other: value.asset_other,
                    currency: value.asset_currency ?? value.currency,
                    assetType: value.asset_type,
                    quoteBaseQuantity: value.quote_base_quantity,
                });
            }
            if (value.broker_id !== undefined) mergeBrokerEntry(brokers, value.broker_id, value.broker_name ?? value.display_name);
            for (const nested of Object.values(value)) visit(nested);
        };
        visit(payload);
        const positions = records(payload.positions);
        if (positions) {
            for (const position of positions) {
                mergeAssetEntry(assets, position.asset_id, {
                    displayName: position.asset_name,
                    ticker: position.asset_ticker,
                    isin: position.asset_isin,
                    cusip: position.asset_cusip,
                    sedol: position.asset_sedol,
                    figi: position.asset_figi,
                    other: position.asset_other,
                    assetType: position.asset_type,
                });
                mergeBrokerEntry(brokers, position.broker_id, position.broker_name);
            }
        }
        const technicalAssets = records(payload.assets);
        if (technicalAssets) {
            for (const asset of technicalAssets) mergeAssetEntry(assets, asset.asset_id, {});
        }
        mergeAssetEntry(assets, payload.asset_id, {});
    }
    if (isRecord(target) && target.kind === 'asset') mergeAssetEntry(assets, target.asset_id, {});
    if (isRecord(target) && target.kind === 'broker') mergeBrokerEntry(brokers, target.broker_id, undefined);

    const sortedAssets = [...assets.values()].sort((left, right) => left.assetId.localeCompare(right.assetId, undefined, {numeric: true}));
    const sortedBrokers = [...brokers.values()].sort((left, right) => left.brokerId.localeCompare(right.brokerId, undefined, {numeric: true}));
    const assetRefById = new Map(sortedAssets.map((asset, index) => [asset.assetId, `A${index + 1}`]));
    const brokerRefById = new Map(sortedBrokers.map((broker, index) => [broker.brokerId, `B${index + 1}`]));
    const providedFxPairs = isRecord(providedDirectory) ? records(providedDirectory.fx_pairs) : undefined;
    const fxPair = providedFxPairs?.[0] ?? (isRecord(target) && target.kind === 'fx_pair' ? target : undefined);
    const fxRef = fxPair ? 'F1' : undefined;
    const blocks = ['ENTITY DIRECTORY', 'Use refs only to join tables. In user-facing prose use display_name, a clear shortened name, broker name, or FX pair label.'];
    if (sortedAssets.length) {
        const optionalColumns = [
            ['ticker', (asset: AssetDirectoryEntry) => asset.ticker],
            ['isin', (asset: AssetDirectoryEntry) => asset.isin],
            ['cusip', (asset: AssetDirectoryEntry) => asset.cusip],
            ['sedol', (asset: AssetDirectoryEntry) => asset.sedol],
            ['figi', (asset: AssetDirectoryEntry) => asset.figi],
            ['other', (asset: AssetDirectoryEntry) => asset.other],
            ['currency', (asset: AssetDirectoryEntry) => asset.currency],
            ['asset_type', (asset: AssetDirectoryEntry) => asset.assetType],
            ['quote_base_quantity', (asset: AssetDirectoryEntry) => asset.quoteBaseQuantity],
        ] as const;
        const includedColumns = optionalColumns.filter(([, getter]) =>
            sortedAssets.some((asset) => {
                const value = getter(asset);
                return value !== undefined && value !== null && value !== '' && (!Array.isArray(value) || value.length > 0);
            }),
        );
        blocks.push(
            'ASSETS',
            pipeTable(
                ['ref', 'display_name', ...includedColumns.map(([name]) => name)],
                sortedAssets.map((asset) => [assetRefById.get(asset.assetId), asset.displayName ?? 'unavailable', ...includedColumns.map(([, getter]) => getter(asset))]),
            ),
        );
        if (sortedAssets.some((asset) => Number(asset.quoteBaseQuantity) > 1)) {
            // EX-B2 (DEC-3): a position's unit_price is the price as quoted, like the price history; before it, the
            // value per one unit (0.987 for a bond quoted 98.70 per 100).
            blocks.push(
                'PRICE NORMALIZATION',
                'Market quotes may be published per N units (quote_base_quantity). unit_price in the positions is the price as quoted, per quote_base_quantity units, as in the price history: a bond quoted 98.70 per 100 of nominal has unit_price 98.70. Quantities, wac_per_unit and amounts are per one unit: when quote_base_quantity is not 1, unit_price and wac_per_unit are on different bases, so read a gain from the amounts given, never from the two prices.',
            );
        }
    }
    if (sortedBrokers.length) {
        blocks.push(
            'BROKERS',
            pipeTable(
                ['ref', 'display_name'],
                sortedBrokers.map((broker) => [brokerRefById.get(broker.brokerId), broker.name ?? 'unavailable']),
            ),
        );
    }
    if (fxRef && fxPair) {
        blocks.push('FX PAIRS', pipeTable(['ref', 'display_name', 'base_currency', 'quote_currency'], [[fxRef, `${scalar(fxPair.base_currency)}/${scalar(fxPair.quote_currency)}`, fxPair.base_currency, fxPair.quote_currency]]));
    }
    blocks.push('');
    return {
        assetRefById,
        brokerRefById,
        fxRef,
        content: blocks.join('\n'),
    };
}

export function assetRef(assetId: unknown, directory: EntityDirectory): string {
    if (assetId === undefined) return '';
    if (assetId === null) return 'null';
    const key = scalar(assetId);
    return directory.assetRefById.get(key) ?? `asset_unmapped:${key}`;
}

export function brokerRef(brokerId: unknown, directory: EntityDirectory): string {
    if (brokerId === undefined) return '';
    if (brokerId === null) return 'null';
    const key = scalar(brokerId);
    return directory.brokerRefById.get(key) ?? `broker_unmapped:${key}`;
}

export function eventEntityRef(entityId: unknown, assetId: unknown, directory: EntityDirectory): string {
    if (assetId !== undefined && assetId !== null) return assetRef(assetId, directory);
    const value = scalar(entityId);
    const assetMatch = /^asset:(.+)$/.exec(value);
    if (assetMatch) return assetRef(assetMatch[1], directory);
    if (value.startsWith('fx:') && directory.fxRef) return directory.fxRef;
    return value;
}

export function targetEntity(target: unknown, directory: EntityDirectory): string {
    if (!isRecord(target)) return 'target';
    if (target.kind === 'asset') return assetRef(target.asset_id, directory);
    if (target.kind === 'fx_pair') return directory.fxRef ?? `${scalar(target.base_currency)}/${scalar(target.quote_currency)}`;
    if (target.kind === 'broker') return brokerRef(target.broker_id, directory);
    return scalar(target.kind) || 'target';
}
