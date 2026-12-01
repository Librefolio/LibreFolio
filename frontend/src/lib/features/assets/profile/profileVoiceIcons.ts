/**
 * profileVoiceIcons.ts — the icon of every voice of the asset profile (87 B1, D-17: Lucide, one shared list). Every
 * place that names a voice draws it from here, through `ProfileVoiceLabel.svelte`: the key figure cards, the details,
 * the breakdowns' titles, the description, the profile editor's selector, «Ultime variazioni» and the history window.
 *
 * One voice, one icon, none shared: a voice is recognised at a glance. `profileVoiceIcons.test.ts` holds the list equal
 * to the backend catalogue (`catalogue.py`): a new voice without an icon, or an icon left for a voice that is gone, is
 * red. A voice the list does not know yet (a newer backend) gets the fallback, never nothing.
 */
import type {Component} from 'svelte';
import {
    BadgeCheck,
    BadgePercent,
    Banknote,
    BriefcaseBusiness,
    Building2,
    Calculator,
    CalendarCheck,
    CalendarClock,
    CalendarPlus,
    ChartColumn,
    ChartNoAxesCombined,
    ChartPie,
    Coins,
    Copy,
    Factory,
    FileText,
    Flag,
    Gift,
    Globe,
    HandCoins,
    Hourglass,
    Info,
    Landmark,
    Link,
    MapPin,
    Package,
    Percent,
    PiggyBank,
    Receipt,
    ReceiptText,
    Recycle,
    Repeat,
    Rocket,
    Scale,
    ScrollText,
    SlidersHorizontal,
    Stamp,
    TableProperties,
    Tags,
    Target,
    Timer,
    TrendingUp,
    Wallet,
} from 'lucide-svelte';

/** A Lucide icon, as the profile draws it. */
export type VoiceIcon = Component<{size?: number | string; class?: string; 'aria-hidden'?: boolean | 'true' | 'false'}>;

const icon = (component: unknown): VoiceIcon => component as VoiceIcon;

/** Voice key → its icon, in the catalogue's order. */
export const PROFILE_VOICE_ICONS: Readonly<Record<string, VoiceIcon>> = {
    // Classification
    geography: icon(Globe),
    sector: icon(ChartPie),
    description: icon(FileText),
    // Key figures
    withholding_tax: icon(ReceiptText),
    ter: icon(BadgePercent),
    fund_size: icon(Coins),
    market_cap: icon(ChartNoAxesCombined),
    yield_gross: icon(TrendingUp),
    modified_duration: icon(Timer),
    coupon_rate: icon(HandCoins),
    maturity_date: icon(CalendarCheck),
    // The fund
    fund_provider: icon(BriefcaseBusiness),
    index_name: icon(Target),
    replication: icon(Copy),
    distribution_policy: icon(Recycle),
    fund_domicile: icon(MapPin),
    fund_currency: icon(Banknote),
    inception_date: icon(Rocket),
    management_fee: icon(Receipt),
    // The company
    industry: icon(Factory),
    issuer_country: icon(Flag),
    website: icon(Link),
    revenue: icon(ChartColumn),
    net_income: icon(Scale),
    // The coin
    crypto_categories: icon(Tags),
    // The bond
    coupon_period_rate: icon(Percent),
    coupon_frequency: icon(Repeat),
    coupon_type: icon(SlidersHorizontal),
    day_count: icon(Calculator),
    yield_net: icon(PiggyBank),
    accrued_interest: icon(Hourglass),
    issuer_name: icon(Building2),
    min_lot: icon(Package),
    interest_start_date: icon(CalendarPlus),
    loyalty_bonus: icon(Gift),
    coupon_schedule: icon(TableProperties),
    payout_description: icon(ScrollText),
    outstanding_amount: icon(Wallet),
    reference_price_date: icon(CalendarClock),
    // Identity
    legal_form: icon(Stamp),
    issuer_type: icon(Landmark),
    issuer_lei: icon(BadgeCheck),
};

/** The icon of a voice the list does not know yet. */
export const FALLBACK_VOICE_ICON: VoiceIcon = icon(Info);

/** The icon of a voice; the fallback for a key the list does not know. */
export function profileVoiceIcon(key: string): VoiceIcon {
    return PROFILE_VOICE_ICONS[key] ?? FALLBACK_VOICE_ICON;
}
