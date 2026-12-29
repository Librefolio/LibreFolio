/**
 * Colours of the ECharts charts, by meaning — the one home for them.
 *
 * ECharts draws from an options object built in TypeScript, so every chart colour is a value picked for the active
 * theme. Each chart used to write its own pairs inline; they now live here.
 *
 * **Divergences keep their names.** Where two charts drew the same thing in two colours, both names stay — the Δ of the
 * tooltip and the lines, the price charts' red and the portfolio's — and since D-T28 they read the same role, so the
 * designer can part them again with one edit. A value with two meanings gets two names.
 *
 * A `{light, dark}` pair is read with `themed(pair, dark)` (`./themePair`); a plain string is the same colour in both
 * themes.
 *
 * **The neutrals are roles (B4, DV, 16/10/2026).** Axes, grids, labels, tooltip boxes and pointers left these tables for
 * {@link chartNeutrals}, which reads the roles of tokens.css at each draw: there, two names of one meaning may now read
 * one role (the shared tooltip box and the candlestick's own). The tables keep the series, the states and the signs.
 *
 * **The series are roles too (DV-10, C2, D-T28 of 21/10/2026).** Each pair is the nearest role of tokens.css
 * (`rolePair('--lf-…')`, `./seriesRoles`), «da rivedere» with the designer; the names and the shapes did not change. A
 * plain string the same in both themes is a getter that reads the active theme's role at each access. Two values are
 * not roles: the map's land and the PAC's ideal weight are the designer's own (round 3).
 *
 * **One series, one role (the designer's round 5, 26/12/2026).** What a screen draws in two places reads one name: the net
 * worth and a price `--lf-series-nav`, the book value `--lf-series-book-value` in the card and in the chart, an income
 * event its entry of {@link INCOME_EVENT_COLORS}, a lot's state its status role. The axes and the grids have a role of
 * their own, `--lf-chart-grid`.
 *
 * @module lib/theme/chartTheme
 */

import {mixOklab} from './chartShades';
import {toRgba} from './colorAlpha';
import {chartRoles} from './roleColors';
import {pairNow, rolePair, rolePairAlpha, rolePairSplit, roleNow, roleNowAlpha} from './seriesRoles';
import {themed} from './themePair';

/** The price family: line chart, full price chart, candlestick chart, and the compact chart of the cards. */
export const PRICE_SERIES = {
    /** The price line when it is not coloured against the baseline: the slate of the net worth (round 5, D14), away from the gain's green. */
    line: rolePair('--lf-series-nav'),
    /** Points with unsaved edits, the same in both themes: the warning, read at each access. */
    get pendingEditPoint() {
        return roleNow('--lf-warning');
    },
    /** Event markers of a comparison overlay that carries no colour of its own, the same in both themes: the grey of «other». */
    get comparisonMarkerFallback() {
        return roleNow('--lf-cat-other');
    },
};

/** Gain and loss in the charts. */
export const CHART_GAIN_LOSS = {
    /** The price charts, above and below the baseline: the price line, candles and their volume, indicator histograms. */
    price: {
        gain: rolePair('--lf-gain'),
        loss: rolePair('--lf-loss'),
    },
    /** The portfolio charts: Growth and Performance, the treemap, the lot charts. Since D-T28 the same red as the price charts': both are `--lf-loss`. */
    portfolio: {
        gain: rolePair('--lf-gain'),
        loss: rolePair('--lf-loss'),
    },
    /** The "(Δ …)" suffix of the price tooltips, the same in both themes: gain and loss, read at each access. */
    tooltipDelta: {
        get gain() {
            return roleNow('--lf-gain');
        },
        get loss() {
            return roleNow('--lf-loss');
        },
    },
};

/**
 * The neutrals of the charts, on the roles of tokens.css (B4, DV, 16/10/2026): axes, grid lines and rules, labels,
 * tooltip boxes, axis pointers, and the gaps and rings drawn in the card's colour — the roles the interface gives the
 * same things. Read through `chartRoles` on the chart's own element, `scope` (`<html>` when there is none), so a theme
 * switch or a Designer Lab edit shows at the next draw: take them once per draw. The groups keep the names of the
 * tables they left.
 *
 * - **Text,** by its legacy shade, as the interface's classes were migrated: `primary`, `secondary`, `muted`.
 * - **A tooltip box is a popover:** the card, the raised border (N3), the primary and the muted text. The stale-data
 *   warning in it is the warning state, the one state among the neutrals: its amber was 2.1:1 on the light card.
 * - **The axes and the grids** take their own role, `--lf-chart-grid` (round 5, D15): discreet on purpose, 1.7:1 on the card.
 * - **Any other line** takes the role nearest to the contrast it had: separators, dividers and frames `subtle`; reference
 *   lines, pointers and leader lines `input`.
 * - **Gaps and rings in the card's colour,** `card`; halos and label backgrounds, the card at the alpha they had; the
 *   hover band and the pointer's shadow, the muted text at the alpha they had (ECharts draws the pointer over the bars).
 *
 * The mapping is the nearest role, «da rivedere» with the designer (D-T27): DV's plan, section «B4».
 */
export function chartNeutrals(dark: boolean, scope?: Element | null) {
    const roles = chartRoles(dark, scope);
    const primary = roles.color('--lf-text-primary');
    const secondary = roles.color('--lf-text-secondary');
    const muted = roles.color('--lf-text-muted');
    const grid = roles.color('--lf-chart-grid');
    const subtle = roles.color('--lf-border-subtle');
    const raised = roles.color('--lf-border-raised');
    const input = roles.color('--lf-border-input');
    const card = roles.color('--lf-surface-card');
    /** A value that was translucent, at the alpha it had in each theme. */
    const translucent = (color: string, light: number, darkAlpha: number = light) => toRgba(color, dark ? darkAlpha : light);
    return {
        /** Axes of the price charts (`getChartColors`, and the line, full price and candlestick charts). */
        priceAxis: {line: grid, label: muted, gridLine: grid},
        /** Axis text and split lines of the dashboard charts (`buildGridColors`, allocation, maps). */
        dashboard: {text: muted, gridLine: grid},
        /** The greyed arrow of a paged legend that cannot go further: the muted text, dimmed as a disabled control is. */
        legendPageIconInactive: translucent(muted, 0.4),
        /** The names of a legend (`legendColours`), in use and switched off: fainter, but still a text to read, since a click brings the entry back. */
        legend: {on: primary, off: muted},
        /** A secondary axis with no signal colour to borrow. */
        secondaryAxisFallback: muted,
        /** Labels of an indicator's dashed reference levels (RSI 30 and 70, for instance). */
        referenceLevelLabel: muted,
        /** The pointer where a chart named none and ECharts drew its own: its line, and its shadow over the bars. */
        axisPointer: {line: input, shadow: translucent(muted, 0.2)},
        /** Tooltip boxes and the text inside them. */
        tooltip: {
            /** The shared box (`buildTooltipTheme`, the line and full price charts), and where ECharts drew its own. */
            box: {background: card, border: raised, text: primary, muted},
            /** The candlestick chart's box: the same roles under its own names, and its crosshair. */
            candlestickBox: {border: raised, text: primary, heading: primary, muted, crosshair: input},
            /** Asides of the price tooltips — axis notes, the day a value is from, band bounds. */
            aside: muted,
            /** The stale-data warning line. */
            staleWarning: roles.color('--lf-warning'),
        },
        /** The price charts: the dashed line that baseline colouring compares against, the ring around unsaved-edit points. */
        price: {baseline: input, pendingEditPointRing: card},
        /** The risk-return scatter chart: its axes and the capital market line. Its points: `RISK_RETURN_COLORS`. */
        riskReturn: {axis: grid, axisText: secondary, capitalMarketLine: input},
        /**
         * The moving risk/return chart, beside `riskReturn`: the four quadrant tints and their captions, the 0 % line and
         * the lines through the centre, the names beside the dots and their halo, the fill of a dot not held that day.
         */
        trajectory: {
            efficient: roles.color('--lf-quadrant-efficient'),
            volatile: roles.color('--lf-quadrant-volatile'),
            defensive: roles.color('--lf-quadrant-defensive'),
            stress: roles.color('--lf-quadrant-stress'),
            quadrantLabel: secondary,
            zeroLine: input,
            centreLine: muted,
            name: primary,
            halo: card,
            hollow: translucent(card, 0),
        },
        /** The returns histogram: the bars outside the tail and the cut, the axis, and the band behind the bar under the pointer. The cut and the tail: `RETURN_HISTOGRAM_COLORS`. */
        returnHistogram: {bar: input, axis: grid, axisText: muted, hoverBand: translucent(muted, 0.16, 0.14), hitArea: translucent(muted, 0)},
        /** The allocation charts: the gap between slices and rings, the captions outside the outer ring, the labels on the history's areas and their halo. */
        allocation: {sliceBorder: card, caption: secondary, historyAreaLabel: primary, historyAreaLabelShadow: card},
        /**
         * The ownership semi-donut. Its owners take the first asset types (`CATEGORY_SEQUENCE` in `./chartCategories`)
         * by their key, never by the order of the data; the initial on an avatar takes the text that reads best on its
         * disc (`readableText`). The slice of what is still available is a track.
         */
        semiDonut: {label: primary, labelBackground: card, labelLine: input, avatarBorder: card, sliceGap: card, available: roles.color('--lf-surface-neutral')},
        /** World maps: the borders between countries, the labels and their background. The highlight: `GEO_MAP_COLORS`. */
        geoMap: {border: roles.color('--lf-map-border'), label: primary, labelBackground: translucent(card, 0.72, 0.55)},
        /**
         * The correlation heatmap and its tooltip. Its scale and the value in a cell are the designer's own
         * (`CORRELATION_SCALE` and `CORRELATION_CELL_TEXT` in `./chartPalettes`, round 3, §1.6).
         * The hovered cell: a border in the opposite shade of the theme, a halo in the card's.
         */
        correlation: {
            cellGap: card,
            emphasisBorder: primary,
            emphasisHalo: translucent(card, 0.95),
            axisLabel: secondary,
            /** Exposure badges in the tooltip, and the rule above them. */
            tooltipBadge: {background: roles.color('--lf-surface-panel'), text: secondary},
            tooltipDivider: subtle,
        },
        /**
         * The Growth chart's strokes other than its series: the dashed zero line of the P&L mode, and the separators
         * between ladder buckets, stronger than the grid lines. Its broker lines: `growthBrokerColor` in `./chartPalettes`.
         */
        growth: {pnlReference: input, bucketSeparator: input},
        /**
         * The Performance chart: the value of a row that is exactly zero; the rows of the y axis (asset name, its second
         * line, section headings); the zero line of the first series; the rule under a section heading; the band behind
         * the hovered row (mobile) and the axis shadow (desktop).
         */
        performance: {
            zeroValue: primary,
            axisName: primary,
            axisSecondary: muted,
            axisSection: secondary,
            zeroLine: muted,
            sectionSeparator: subtle,
            rowHighlight: translucent(muted, 0.16, 0.14),
            axisPointerShadow: translucent(muted, 0.14, 0.12),
        },
        /** The exposure treemap: the header of a group (a broker) and its background, the borders of groups and tiles. */
        treemap: {groupLabel: secondary, groupLabelBackground: card, groupBorder: subtle, tileBorder: subtle},
        /** The lot charts. */
        lots: {
            /** What a broker's line and bubbles lie on, and the text its colour moves toward until it is seen there (`lotBrokerColor`). */
            brokerLine: {ground: roles.color('--lf-surface-panel'), ink: primary},
            /** The ring that lifts a marker off what lies under it, and the same ring on a hovered marker. */
            markerRing: card,
            markerEmphasisRing: primary,
            /** The Gantt: the border of a selected segment, the elbow to the lot it came from, the two texts a label on a segment picks from (its fill is a broker's) and what lies under a translucent segment, the text of a selected state button. */
            gantt: {selectedSegmentBorder: primary, lineageConnector: translucent(primary, 0.45, 0.48), segmentLabel: primary, segmentLabelInverse: roles.color('--lf-text-on-inverse'), segmentGround: card, stateChipText: roles.color('--lf-on-status')},
            /** The zero line of the WAC chart's P&L axis. */
            wacZeroLine: input,
        },
        /**
         * The lane timeline (PF-T1): its axis and the names of its lanes, the line on the period's last day and the band of the
         * period, the bands (a text band, a thin version span), the rings of its marks and the group that fuses several.
         * For the coupons (GR-7c): the track (the stretch where the bond is yours) and its edge, the line of the bond's life
         * outside it, the background of the period and its edge, the ring of a capsule and the sign on it, a coupon the issuer
         * paid (a day the bond was not yours too), the maturity, the pill of «today». The colours of who wrote a version and
         * of a coupon: `PROFILE_TIMELINE_COLORS`, `COUPON_CALENDAR_COLORS`. Every mark stands at 3:1 on the card (PF-D42) and
         * a capsule on the track too, but the outer line (GR-D15: the capsules and the flag say the same thing).
         */
        timeline: {
            axisLine: grid,
            /** The rail of a lane of versions (GR-D43): there, neither a source nor a person has written. As discreet as the axis. */
            rail: grid,
            axisLabel: muted,
            laneLabel: secondary,
            laneLabelBackground: card,
            todayLine: input,
            todayLabel: secondary,
            periodBand: translucent(muted, 0.12),
            textSegment: roles.color('--lf-surface-panel'),
            textSegmentBorder: subtle,
            textSegmentOn: roles.color('--lf-selected'),
            segmentText: primary,
            track: roles.color('--lf-track'),
            trackLine: roles.color('--lf-track-line'),
            trackOuter: roles.color('--lf-track-outer'),
            period: roles.color('--lf-period'),
            periodLine: roles.color('--lf-period-line'),
            tickRing: card,
            capsuleSign: roles.color('--lf-on-status'),
            endTick: primary,
            pastTick: muted,
            todayPillText: card,
            markRing: card,
            groupFill: roles.color('--lf-surface-panel'),
            groupBorder: input,
            groupText: secondary,
        },
    };
}

/** What the tooltips draw that is not a neutral. Their boxes and text: `chartNeutrals().tooltip`. */
export const CHART_TOOLTIP_COLORS = {
    /**
     * The badge that names an event's type in the event tooltip: its text, and its fill, the same colour at 15 %. An income
     * wears the colour the other charts give it ({@link INCOME_EVENT_COLORS}; round 5, D17: amber says «missing data», not
     * «dividend»); a maturity, a price adjustment and a split are no income, so they stay the neutral secondary text.
     */
    eventBadge(type: string): {text: string; background: string} {
        const income = type === 'DIVIDEND' ? INCOME_EVENT_COLORS.dividend : type === 'INTEREST' ? INCOME_EVENT_COLORS.lotInterest : type === 'REWARD' ? INCOME_EVENT_COLORS.reward : null;
        const text = income ? pairNow(income) : roleNow('--lf-text-secondary');
        return {text, background: toRgba(text, 0.15)};
    },
    candlestickBox: {
        /** An overlay series that reports no colour, the same in both themes. */
        get seriesFallback() {
            return roleNow('--lf-text-muted');
        },
    },
};

/** The risk-return scatter chart: its points. Its axes and the capital market line: `chartNeutrals().riskReturn`. */
export const RISK_RETURN_COLORS = {
    portfolio: rolePair('--lf-info'),
    benchmark: rolePair('--lf-warning'),
    /** Every other asset. */
    other: rolePair('--lf-cat-other'),
    /** The selected point: the green of a selected control. */
    selected: rolePair('--lf-checked'),
} as const;

/**
 * The returns histogram's bars: the bar holding the VaR cut is the warning, the bars lying beyond it are the loss at 80 %
 * (the weight the CSS bars gave it, `SIGN_BAR.histogram.loss`), the gains' tail (RN-18, Q21: every chart that shows the
 * losses' tail shows the gains' too) the gain at the same weight, the rest is the neutral surface
 * (`chartNeutrals().returnHistogram`).
 */
export const RETURN_HISTOGRAM_COLORS = {
    cut: rolePair('--lf-warning'),
    tail: rolePairAlpha('--lf-loss', 0.8),
    gain: rolePairAlpha('--lf-gain', 0.8),
} as const;

/** The allocation charts: pie and donut, allocation history. Their category colours: `./chartCategories`; their neutrals: `chartNeutrals().allocation`. */
export const ALLOCATION_CHART_COLORS = {
    /** The bubble behind a family's icon on its slice, the same in both themes: the white of the text on a scrim, at 75 %. */
    get iconBubble() {
        return roleNowAlpha('--lf-on-overlay', 0.75);
    },
};

/** World maps: the portfolio's geography and the PAC planner's exposure maps. Their scale: `GEO_CHOROPLETH_SCALE`; the countries with no data: `emptyLandFill`. */
export const GEO_MAP_COLORS = {
    /** A hovered or selected country. */
    highlight: rolePair('--lf-warning'),
} as const;

/** The PAC planner's exposure bars, «ideal vs actual» (TD-1): the actual weight takes its row's category colour. */
export const PAC_EXPOSURE_COLORS = {
    /**
     * The ideal weight: the designer's neutral grey (round 3, §1.7; P1-a′ and P2-c, 17/10/2026), 3.0:1 and 4.8:1 on the
     * card. At least ΔE00 10 from every colour a row can draw, the shades of the ETF subtypes included, but in light
     * «Non classificato» (8.0) and «Other» (8.7).
     */
    ideal: {light: '#8C929E', dark: '#868594'},
} as const;

/** Chart signals, the same in both themes (read at each access). Default line colours: `SIGNAL_DEFAULT_PALETTE` in `./chartPalettes`. */
export const SIGNAL_COLORS = {
    /** Parts of backend indicators by role (MACD, Bollinger bands…); the `primary` part keeps the user's colour. */
    roles: {
        get secondary() {
            return roleNow('--lf-warning');
        },
        get positive() {
            return roleNow('--lf-gain');
        },
        get negative() {
            return roleNow('--lf-loss');
        },
        get neutral() {
            return roleNow('--lf-cat-other');
        },
        /** The violet of a part: the Stock type's, not the AI accent (the AI violet is no series). */
        get accent() {
            return roleNow('--lf-cat-stock');
        },
    },
    /** The legend's preview of a sign-coloured histogram, before the user customises it. */
    legendBarPreview: {
        get up() {
            return roleNow('--lf-gain');
        },
        get down() {
            return roleNow('--lf-loss');
        },
    },
    /** The measure tool's line: the violet of the stock type (round 5), apart from the price line it is drawn on. */
    get measure() {
        return roleNow('--lf-cat-stock');
    },
    /** The line of the prices or rates edited and not saved yet: the same violet (round 5, D4), solid where a measure is dotted. */
    get preview() {
        return roleNow('--lf-cat-stock');
    },
};

/** Income events, one colour each (round 5, D17): the Growth chart's income bars, the lot charts and the event tooltip's badge. */
export const INCOME_EVENT_COLORS = {
    /** Dividends: the gold of the crypto type (was a gold at 3:1 on the card), kept apart from the deposit and the returns cash. */
    dividend: rolePair('--lf-cat-crypto'),
    /** Interest: the violet of the stock type, in the Growth chart (`GROWTH_SERIES.interest`) and in the lot charts. */
    lotInterest: rolePair('--lf-cat-stock'),
    /** Rewards in kind (REWARD, project 79): the magenta of the index type, the farthest from the dividend gold, the
     *  interest violet, the costs orange, the deposit blue and gain/loss (consultant Q-1, 23/11/2026). On the card
     *  5.78:1 light, 7.25:1 dark. The Growth chart and the lot markers read this one entry. */
    reward: rolePair('--lf-cat-index'),
} as const;

/** The Growth chart's series, read as `cc(key)` in `GrowthChart.svelte`. */
export const GROWTH_SERIES = {
    /** NAV — the prominent line: a slate of its own (round 5, D14). */
    nav: rolePair('--lf-series-nav'),
    /** Assets at cost — the bronze of the book value, as in the Net Worth card (round 5, n. 41). */
    bookAssetLike: rolePair('--lf-series-book-value'),
    /** Capital cash — the blue of the money paid in, as `deposit` and the Net Worth card (GR-D27); the colour of the cash, at 27 %, is too near the returns' green. */
    cashContributed: rolePair('--lf-series-cash-in'),
    /** Returns cash — bright emerald area. */
    cashGenerated: rolePair('--lf-gain'),
    /** Capital baseline — grey dashed. */
    capitalBaseline: rolePair('--lf-cat-other'),
    /** TWRR (% mode). */
    invested: rolePair('--lf-info'),
    /** ROI (% mode). */
    pctCash: rolePair('--lf-border-input'),
    /** P&L mode — the total line, as prominent as NAV. */
    totalPnl: rolePair('--lf-series-nav'),
    /** P&L income submode — dividend stacked bar: the same gold as the lot comparison chart's dividends. */
    dividend: INCOME_EVENT_COLORS.dividend,
    /** P&L income submode — interest stacked bar. */
    interest: INCOME_EVENT_COLORS.lotInterest,
    /** P&L income submode — rewards in kind stacked bar: the lot markers' magenta. */
    reward: INCOME_EVENT_COLORS.reward,
    /** P&L income submode — costs (fees and taxes): orange here, red in the Performance chart. */
    costs: rolePair('--lf-cat-commodity'),
    /** P&L income submode — deposit-size bar: the blue of the money that comes in, as in the Net Worth card (round 5, D2). */
    deposit: rolePair('--lf-series-cash-in'),
} as const;

/**
 * The marks of the user's operations on the Growth chart (CO-1): a disc per type, in the colour the app already gives it. The
 * money taken out has no colour of its own in the other charts: the neutral secondary text, as a lot with no broker.
 */
export const GROWTH_OPERATION_COLORS = {
    BUY: rolePair('--lf-gain'),
    SELL: rolePair('--lf-loss'),
    DIVIDEND: GROWTH_SERIES.dividend,
    INTEREST: GROWTH_SERIES.interest,
    REWARD: GROWTH_SERIES.reward,
    DEPOSIT: GROWTH_SERIES.deposit,
    WITHDRAWAL: rolePair('--lf-text-secondary'),
} as const;

/** The Performance chart's series and badges (`palette()` in `PerformanceChart.svelte`). Its rows and rules: `chartNeutrals().performance`. */
export const PERFORMANCE_COLORS = {
    unrealized: rolePair('--lf-info'),
    /** Realized P&L: the gain green, under its own name. */
    realized: rolePair('--lf-gain'),
    income: rolePair('--lf-warning'),
    /** Costs: red here, orange in the Growth chart. */
    costs: rolePair('--lf-loss'),
    other: rolePair('--lf-cat-stock'),
    neutral: rolePair('--lf-cat-hold'),
    /**
     * Badges of an open or a fully sold position, on the axis and in the tooltip, and their text in both themes. The text
     * is white, so the fill must be dark in both: the primary button's green for open; for closed a slate (light) and
     * the input border's grey-green (dark), which no single role gives.
     */
    openBadge: rolePair('--lf-action'),
    closedBadge: rolePairSplit('--lf-cat-hold-on-soft', '--lf-border-input'),
    get badgeText() {
        return roleNow('--lf-on-overlay');
    },
};

/** The exposure treemap. Tiles with a P&L take `treemapPnlColor` (`./chartColorScales`); its headers and borders: `chartNeutrals().treemap`. */
export const TREEMAP_COLORS = {
    /** A tile with no P&L, the same in both themes. */
    get noPnl() {
        return pairNow(rolePairSplit('--lf-cat-hold-on-soft', '--lf-border-input'));
    },
    /** The shadow under a light name on a tile: the scrim. The name is whichever text reads best on its tile (`readableText`). */
    get tileLabelShadow() {
        return roleNow('--lf-surface-overlay');
    },
};

/** Lines the risk panels add to a price chart, the same in both themes. */
export const RISK_OVERLAY_COLORS = {
    /** The comparison asset's cumulative return. */
    get comparisonAsset() {
        return roleNow('--lf-warning');
    },
    /** The median of the simulated band. */
    get simulation() {
        return roleNow('--lf-info');
    },
};

/** The state of a lot: fill of its markers and of the Gantt filter buttons, the status roles its badge in the table wears (round 5, D3). */
export const LOT_STATE_COLORS = {
    open: rolePair('--lf-success'),
    partial: rolePair('--lf-warning'),
    closed: rolePair('--lf-cat-other'),
} as const;

/** The lots Gantt chart. Broker segments take the broker's colour (`getBrokerColor`); its neutrals: `chartNeutrals().lots`. */
export const LOT_GANTT_COLORS = {
    /** A segment in transit between two brokers: the information, as the transfer that opens it. */
    inTransit: rolePair('--lf-info'),
    /** A segment with no broker: neutral, as its bubble in the WAC chart. */
    noBroker: rolePair('--lf-text-secondary'),
    /** The tooltip's estimated current value, and its costs. */
    estimatedValue: rolePair('--lf-warning'),
    cost: rolePair('--lf-loss'),
    /** The band behind the selected lot, and the pulsing one after a jump to it. */
    highlightBand: {
        fill: rolePairAlpha('--lf-info', 0.08, 0.1),
        stroke: rolePair('--lf-info'),
    },
    pulseBand: {
        fill: rolePairAlpha('--lf-cat-stock', 0.12, 0.16),
        stroke: rolePair('--lf-cat-stock'),
        get glow() {
            return roleNowAlpha('--lf-cat-stock', 0.35);
        },
    },
    /** Event symbols on the segments. */
    events: {
        sell: rolePair('--lf-loss'),
        transfer: rolePair('--lf-info'),
        split: rolePair('--lf-cat-stock'),
        buy: rolePair('--lf-gain'),
        /** A lot opened by a reward in kind (project 79): the income magenta. */
        reward: INCOME_EVENT_COLORS.reward,
    },
};

/** The lots WAC/price chart. */
export const LOT_WAC_COLORS = {
    /** The combined line, and a line with no broker. */
    combinedSeries: rolePair('--lf-text-secondary'),
    /** Event markers, by kind; income has a marker of its own. */
    markers: {
        buy: rolePair('--lf-gain'),
        sell: rolePair('--lf-loss'),
        transfer: rolePair('--lf-info'),
        adjustment: rolePair('--lf-warning'),
        split: rolePair('--lf-cat-stock'),
        /** A lot opened by a reward in kind (project 79): the income magenta. */
        reward: INCOME_EVENT_COLORS.reward,
    },
    /** The bubble of a lot with no broker, and of a lot whose P&L is zero. */
    noBrokerBubble: rolePair('--lf-text-secondary'),
    bubbleZero: rolePair('--lf-cat-other'),
    /** The market price line: a price wears one colour in every chart (round 5, D14). In dark ΔE00 9.8 from the secondary text of the lines and bubbles with no broker, accepted (GR-D6). */
    marketLine: rolePair('--lf-series-nav'),
} as const;

/** The lots comparison chart. Its lot lines are generated by id (`lotColor`). */
export const LOT_COMPARISON_COLORS = {
    /** The value line of lots estimated at cost, and a return that cannot be computed. */
    estimatedValue: rolePair('--lf-cat-other'),
    undefinedReturn: rolePair('--lf-cat-other'),
    aggregateReturn: rolePair('--lf-warning'),
    residual: rolePair('--lf-info'),
    proceeds: rolePair('--lf-gain'),
    income: rolePair('--lf-cat-stock'),
    originalCost: rolePair('--lf-text-secondary'),
    aggregateTotal: rolePair('--lf-text-primary'),
} as const;

/**
 * The lane timeline's version marks (PF-T1, the classification card and the history of a datum): who wrote a version. A
 * source and a hand are the colours the history chart already gives them; the value from before the profile is the muted
 * text. The chosen tick is the band of the lots Gantt (the one «this is chosen» signal of a lane chart), the cursor line the
 * focus green. «To review with the designer»: nothing here is new, every entry is a precedent (PF-D42).
 */
export const PROFILE_TIMELINE_COLORS = {
    source: PRICE_SERIES.line,
    hand: rolePair('--lf-info'),
    before: rolePair('--lf-text-muted'),
    /** The words on the tint of each (GR-D14): the info and the muted text would fall under 4.5:1 there. */
    sourceText: PRICE_SERIES.line,
    handText: rolePair('--lf-info-on-soft'),
    beforeText: rolePair('--lf-text-secondary'),
    selectedBand: LOT_GANTT_COLORS.highlightBand,
    cursor: PRICE_SERIES.line,
} as const;

/** How much of its colour the band of a version holds, the rest the card. */
const VERSION_TINTS = {source: {light: 0.16, dark: 0.24}, hand: {light: 0.15, dark: 0.24}, before: {light: 0.14, dark: 0.2}} as const;

/** The band of a version, opaque: a tint of the colour of who wrote it, on `card`. */
export function versionTint(who: keyof typeof VERSION_TINTS, dark: boolean, card: string): string {
    return mixOklab(card, themed(PROFILE_TIMELINE_COLORS[who], dark), VERSION_TINTS[who][dark ? 'dark' : 'light']);
}

/**
 * The coupon calendar's ticks (PF-C4, PF-C6, drawn by the lane timeline). A coupon is an interest: the violet of the
 * interest bars of the Growth chart (PF-D27). Full = collected, hollow with this colour as its edge = expected (PF-D37,
 * PF-D42). «Not recorded» is the warning colour: a datum that may be missing. «To review with the designer».
 */
export const COUPON_CALENDAR_COLORS = {
    coupon: INCOME_EVENT_COLORS.lotInterest,
    notRecorded: rolePair('--lf-warning'),
    /** The tint of an amount not recorded, and the sign on it. */
    notRecordedSoft: rolePair('--lf-warning-soft'),
    notRecordedText: rolePair('--lf-warning-on-soft'),
} as const;
