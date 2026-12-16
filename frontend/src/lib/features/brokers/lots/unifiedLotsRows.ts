/**
 * The rows of the Lots table (`UnifiedLotsTable.svelte`): one per lot as the backend computed it, the group row of a
 * broker's reward lots (STK-2c) and the rows of the rewards that entered a lot (86, D-22).
 */
import type {z} from 'zod';
import type {schemas} from '$lib/api';
import {safeDecimal, safeNumber} from '$lib/types';
import {rewardEntryRowId, type RewardEntry} from './rewardLotGroups';
import {filterStates, parseLotCostBasis, primaryState, secondaryStates, selectionReturn, sumCompleteOrNull, sumNumeric, type LotCostBasisKind, type LotState, type PrimaryLotState} from './unifiedLotsTableHelpers';

export type LotSummarySchema = z.infer<typeof schemas.LotSummarySchema>;
export type LotCustodySummarySchema = z.infer<typeof schemas.LotCustodySummarySchema>;

/** One row of the lots table: a lot, the group row of a broker's reward lots, or a reward listed under its lot. */
export interface DisplayRow {
    rowId: string;
    lotId: number;
    lot: LotSummarySchema;
    openingBrokerId: number;
    openingBrokerName: string;
    openingDate: string;
    direction: 'LONG' | 'SHORT';
    primaryState: PrimaryLotState;
    secondaryStates: LotState[];
    filterStates: LotState[];
    brokerFilterValues: string[];
    custodySlices: ReadonlyArray<LotCustodySummarySchema>;
    custodySearchText: string;
    openingUnitPrice: number | null;
    quantityOpen: number | null;
    quantityOriginal: number | null;
    openingValue: number | null;
    currentValue: number | null;
    assetIncome: number | null;
    totalPnl: number | null;
    totalReturn: number | null;
    annualizedReturn: number | null;
    allocatedFees: number | null;
    allocatedTaxes: number | null;
    netTotalPnl: number | null;
    netTotalReturn: number | null;
    netMetricsStatus: 'AVAILABLE' | 'UNAVAILABLE';
    relativeReturn: number | null;
    /** What the lot's cost is (EX-L1); a group row: unknown with one such lot, a free reward when all its lots are. */
    costBasis: LotCostBasisKind;
    /** A group row: the gain of its free rewards, out of its return (EX-L1); null without one. */
    freeRewardGain?: number | null;
    /** STK-2c: the group row of a broker's reward lots (its own id, its lots' sums), or a lot shown under one. */
    groupHead?: {size: number; firstDate: string; lastDate: string};
    groupChildOf?: string;
    /** 86, D-22: how many rewards entered the lot, or (`entry`) the row of one of them, under its lot. */
    entryCount?: number;
    entry?: RewardEntry;
}

export const PRIMARY_STATE_ORDER: PrimaryLotState[] = ['OPEN', 'PARTIALLY_CLOSED', 'CLOSED', 'DEGRADED'];
export const STATUS_FILTER_VALUES: LotState[] = ['OPEN', 'PARTIALLY_CLOSED', 'CLOSED', 'DISTRIBUTED', 'IN_TRANSIT', 'DEGRADED'];
export const IN_TRANSIT_FILTER_VALUE = '__IN_TRANSIT__';

interface LotRowsContext {
    brokerName: (brokerId: number | null | undefined) => string;
    inTransitLabel: () => string;
    entriesByLot: ReadonlyMap<number, readonly RewardEntry[]>;
}

export function buildLotRows(lots: ReadonlyArray<LotSummarySchema>, context: LotRowsContext): DisplayRow[] {
    return lots.map((lot) => {
        const rawStates = lot.states ?? [];
        const states = rawStates.filter((state): state is LotState => STATUS_FILTER_VALUES.includes(state as LotState));
        const currentCustody = lot.current_custody ?? [];
        const openingBrokerName = context.brokerName(lot.opening_broker_id);
        const openingUnitPrice = safeDecimal(lot.opening_unit_price);
        const quantityOpen = safeDecimal(lot.open_quantity);
        const quantityOriginal = safeDecimal(lot.original_quantity);
        const openingValue = safeDecimal(lot.original_cost);
        const brokerFilterValues = Array.from(
            new Set(
                (currentCustody.length > 0 ? currentCustody : [{broker_id: lot.opening_broker_id, custody_type: 'BROKER', quantity: lot.open_quantity}]).flatMap((slice) => {
                    const brokerId = safeNumber(slice.broker_id);
                    const values: string[] = [];
                    if (brokerId != null) values.push(String(brokerId));
                    if (slice.custody_type === 'IN_TRANSIT') values.push(IN_TRANSIT_FILTER_VALUE);
                    return values;
                }),
            ),
        );
        const row: DisplayRow = {
            rowId: String(lot.lot_id),
            lotId: lot.lot_id,
            lot,
            openingBrokerId: lot.opening_broker_id,
            openingBrokerName,
            openingDate: lot.opening_date,
            direction: lot.direction,
            primaryState: primaryState(states),
            secondaryStates: secondaryStates(states),
            filterStates: filterStates(states),
            brokerFilterValues,
            custodySlices: currentCustody,
            custodySearchText: currentCustody
                .map((slice) => {
                    const brokerId = safeNumber(slice.broker_id);
                    return slice.custody_type === 'IN_TRANSIT' && brokerId == null ? context.inTransitLabel() : context.brokerName(brokerId);
                })
                .join(' '),
            openingUnitPrice,
            quantityOpen,
            quantityOriginal,
            openingValue,
            currentValue: safeDecimal(lot.open_value),
            assetIncome: safeDecimal(lot.asset_income),
            totalPnl: safeDecimal(lot.total_pnl),
            totalReturn: safeDecimal(lot.total_return),
            annualizedReturn: safeDecimal(lot.annualized_return),
            entryCount: context.entriesByLot.get(lot.lot_id)?.length,
            allocatedFees: safeDecimal(lot.allocated_fees),
            allocatedTaxes: safeDecimal(lot.allocated_taxes),
            netTotalPnl: safeDecimal(lot.net_total_pnl),
            netTotalReturn: safeDecimal(lot.net_total_return),
            netMetricsStatus: lot.net_metrics_status === 'UNAVAILABLE' ? 'UNAVAILABLE' : 'AVAILABLE',
            relativeReturn: safeDecimal(lot.relative_return),
            costBasis: parseLotCostBasis(lot.cost_basis),
        };
        return row;
    });
}

/** The rows under an open lot, one per reward that entered it: the lot's own row with only the reward's facts shown. */
export function entryRowsOf(row: DisplayRow, entriesByLot: ReadonlyMap<number, readonly RewardEntry[]>): DisplayRow[] {
    if (row.groupHead) return [];
    return (entriesByLot.get(row.lotId) ?? []).map((entry) => ({...row, rowId: rewardEntryRowId(row.lotId, entry.transactionId), lotId: -1, entryCount: undefined, entry}));
}

/** What a group of lots' cost is: unknown with one such lot, a free reward when all are, else known. */
export function groupCostBasis(members: readonly DisplayRow[]): LotCostBasisKind {
    if (members.some((row) => row.costBasis === 'UNKNOWN')) return 'UNKNOWN';
    return members.length > 0 && members.every((row) => row.costBasis === 'FREE_REWARD') ? 'FREE_REWARD' : 'KNOWN';
}

/** A group's row: its lots' column sums and their return by the table's rule (D-MF6(b), as the totals row); no unit price. */
export function groupHeadRow(groupId: string, members: readonly DisplayRow[]): DisplayRow {
    const first = members[0];
    const states = Array.from(new Set(members.flatMap((row) => row.filterStates)));
    const primaries = new Set(members.map((row) => row.primaryState));
    const totalPnl = sumCompleteOrNull(members, (row) => row.totalPnl);
    const openingValue = sumCompleteOrNull(members, (row) => row.openingValue);
    const netTotalPnl = sumCompleteOrNull(members, (row) => row.netTotalPnl);
    const gross = selectionReturn(members.map((row) => ({gain: row.totalPnl, cost: row.openingValue, costBasis: row.costBasis})));
    const net = selectionReturn(members.map((row) => ({gain: row.netTotalPnl, cost: row.openingValue, costBasis: row.costBasis})));
    return {
        ...first,
        rowId: groupId,
        lotId: -1,
        openingDate: first.openingDate,
        primaryState: primaries.size === 1 ? first.primaryState : 'PARTIALLY_CLOSED',
        secondaryStates: secondaryStates(states),
        filterStates: states,
        brokerFilterValues: Array.from(new Set(members.flatMap((row) => row.brokerFilterValues))),
        custodySlices: [],
        custodySearchText: '',
        openingUnitPrice: null,
        quantityOpen: sumNumeric(members, (row) => row.quantityOpen),
        quantityOriginal: sumNumeric(members, (row) => row.quantityOriginal),
        openingValue,
        currentValue: sumCompleteOrNull(members, (row) => row.currentValue),
        assetIncome: sumCompleteOrNull(members, (row) => row.assetIncome),
        totalPnl,
        totalReturn: gross.ratio,
        annualizedReturn: null,
        allocatedFees: sumCompleteOrNull(members, (row) => row.allocatedFees),
        allocatedTaxes: sumCompleteOrNull(members, (row) => row.allocatedTaxes),
        netTotalPnl,
        netTotalReturn: net.ratio,
        netMetricsStatus: members.some((row) => row.netMetricsStatus === 'UNAVAILABLE') ? 'UNAVAILABLE' : 'AVAILABLE',
        relativeReturn: null,
        costBasis: groupCostBasis(members),
        freeRewardGain: gross.freeRewardGain,
        groupHead: {size: members.length, firstDate: first.openingDate, lastDate: members[members.length - 1].openingDate},
    };
}

/** The top-level rows in the lots' own order: each group's head where its first lot was, its other lots left out. */
export function topLevelRows(rows: readonly DisplayRow[], groupHeads: readonly DisplayRow[], rewardGroups: ReadonlyMap<string, readonly DisplayRow[]>): DisplayRow[] {
    const heads = new Map(groupHeads.map((head) => [head.rowId, head]));
    const groupOf = new Map([...rewardGroups.entries()].flatMap(([groupId, members]) => members.map((row) => [row.lotId, groupId] as const)));
    const placed = new Set<string>();
    const top: DisplayRow[] = [];
    for (const row of rows) {
        const groupId = groupOf.get(row.lotId);
        if (groupId == null) top.push(row);
        else if (!placed.has(groupId)) {
            placed.add(groupId);
            top.push(heads.get(groupId)!);
        }
    }
    return top;
}
