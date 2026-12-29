/**
 * The colour of a broker as a line or a mark on a lot chart: the one its lots have in the Gantt and in the table, moved
 * toward the text until it is seen on the chart's panel. The table's own light tint is made to lie under a row, and as a line
 * on the light panel it was nearly invisible.
 *
 * @module brokers/lots/lotBrokerColor
 */
import {standingOut} from '$lib/theme/chartShades';
import type {chartNeutrals} from '$lib/theme/chartTheme';
import {getBrokerColor, type BrokerLike} from '$lib/utils/broker/brokerColors';

export function lotBrokerColor(brokerId: number, brokers: ReadonlyArray<BrokerLike>, neutrals: ReturnType<typeof chartNeutrals>): string {
    const {ink, ground} = neutrals.lots.brokerLine;
    return standingOut(getBrokerColor(brokerId, brokers).vivid, ink, ground);
}
