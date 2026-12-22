/**
 * profileMapEntry.ts — one entry of a distribution of the asset profile as the changes and their bars name it (87 B3):
 * a country by its flag and its name, a sector by its emoji and its translated name, and a weight in percent. The
 * caller loads the countries and the sectors first (`ensureCountriesLoaded`, `ensureSectorsLoaded`).
 */
import {getCountryInfo} from '$lib/stores/reference/countryStore';
import {getSectorEmoji} from '$lib/stores/reference/sectorStore';
import {sectorI18nKey} from '$lib/utils/assetTypes';
import {formatPercent} from '$lib/utils/core/formatPercent';
import type {ProfileVoice} from './profileStore';

export interface MapEntryName {
    /** The flag of a country, the emoji of a sector; '' when there is none. */
    emoji: string;
    name: string;
}

/** The emoji and the name of one entry of a distribution. */
export function mapEntryName(voice: Pick<ProfileVoice, 'map_keys'>, key: string, translate: (key: string) => string): MapEntryName {
    if (voice.map_keys === 'country') {
        const country = getCountryInfo(key);
        return {emoji: country.flag_emoji ?? '', name: country.name || key};
    }
    const i18nKey = `sectors.${sectorI18nKey(key)}`;
    const name = translate(i18nKey);
    return {emoji: getSectorEmoji(key), name: name && name !== i18nKey ? name : key};
}

/** A weight in percent text (`'23.6'`) as the profile writes it, or a dash for an entry not in the map. */
export function mapEntryWeight(percent: string | null, locale: string): string {
    return percent === null ? '—' : formatPercent(Number(percent), {signed: false, digits: 2, trim: true, locale});
}

/** The size of a difference in percentage points, without its sign (an arrow says the direction) or the percent sign: the legend says «points». */
export function mapEntryDelta(points: string, locale: string): string {
    return formatPercent(Math.abs(Number(points)), {signed: false, digits: 2, trim: true, suffix: '', locale});
}

/** One line of «Prima» or «Dopo»: the entry and its weight. */
export function mapEntryLine(voice: Pick<ProfileVoice, 'map_keys'>, key: string, percent: string | null, translate: (key: string) => string, locale: string): string {
    const {emoji, name} = mapEntryName(voice, key, translate);
    return `${emoji ? `${emoji} ` : ''}${name} ${mapEntryWeight(percent, locale)}`;
}
