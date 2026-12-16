// EX-S1 S4: the latest events of the portfolio and broker overview, each description printed once.
import {type JsonRecord, records} from './types';

const DESCRIPTION = 'semantic_description';

/** The overview components whose `latest_events` rows repeat their signal's description. */
export function isMarketContext(componentId: string): boolean {
    return componentId === 'portfolio.asset_market_context' || componentId === 'broker.asset_market_context';
}

/**
 * The payload of `portfolio.asset_market_context` / `broker.asset_market_context` as the prompt prints it: the
 * `latest_events` rows without their description, and right after them `latest_events_legend`, one row per event
 * `key` (a column the rows carry, so a reader joins them without guessing) with its description. If one key had two
 * descriptions the legend could not stand for them: the rows are left as they are. Presentation only.
 */
export function marketContextForPrompt(payload: JsonRecord): JsonRecord {
    const events = records(payload.latest_events);
    if (!events || events.length === 0) return payload;
    const legend = new Map<unknown, unknown>();
    for (const event of events) {
        if (!(DESCRIPTION in event)) continue;
        if (legend.has(event.key) && legend.get(event.key) !== event[DESCRIPTION]) return payload;
        legend.set(event.key, event[DESCRIPTION]);
    }
    if (legend.size === 0) return payload;
    const shaped: JsonRecord = {};
    for (const [key, value] of Object.entries(payload)) {
        if (key !== 'latest_events') {
            shaped[key] = value;
            continue;
        }
        shaped.latest_events = events.map((event) => Object.fromEntries(Object.entries(event).filter(([field]) => field !== DESCRIPTION)));
        shaped.latest_events_legend = [...legend].sort(([left], [right]) => String(left).localeCompare(String(right))).map(([eventKey, description]) => ({key: eventKey, [DESCRIPTION]: description}));
    }
    return shaped;
}
