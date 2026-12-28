/**
 * The Risk tab's questions as a way to move among them (release 1.5, TJ-F8): on a narrow tab the menu of one question at
 * a time, on a wide one the bar of names that follows the page. Pure: which questions a page has, their neighbours, the
 * figures each shows in the menu as badges, how a problem is marked, and which section the reader has reached.
 *
 * A figure here is never computed: it is one the question's own section already writes, in the same words.
 */
import {SIGN_BADGE} from '$lib/theme/toneClasses';

import {omegaFigure, type MoveTranslator} from '../moveFigures';
import {formatRatio} from '../riskAnalysisHelpers';
import {returnText, volatilityText, type RiskReturnRow} from '../riskReturnLevel';
import type {HurtRow, ResultHealth} from './levelHelpers';
import {gainPercent, lossPercent} from './l1/l1Helpers';
import {formatIndex, formatShare} from './shareFormat';

export type RiskQuestionId = 'l1' | 'move' | 'l2' | 'l3' | 'l4';

/** Under this width of the tab, in px, one question shows at a time. */
export const NARROW_TAB = 576;

/** Unmeasured (0) is wide: the first drawing is the whole page. */
export function isNarrowTab(width: number): boolean {
    return width > 0 && width < NARROW_TAB;
}

const ALL: readonly RiskQuestionId[] = ['l1', 'move', 'l2', 'l3', 'l4'];
/** One asset has nothing to diversify and no benchmark level. */
const ONE_ASSET: readonly RiskQuestionId[] = ['l1', 'move', 'l4'];

/** The questions of a page, in its order. */
export function riskQuestions(oneAsset: boolean): readonly RiskQuestionId[] {
    return oneAsset ? ONE_ASSET : ALL;
}

/** Whole keys: the audit of the catalogue reads literals. */
export const QUESTION_TITLE_KEYS: Record<RiskQuestionId, string> = {
    l1: 'risk.levels.l1.title',
    move: 'risk.levels.move.title',
    l2: 'risk.levels.l2.title',
    l3: 'risk.levels.l3.title',
    l4: 'risk.levels.l4.title',
};
export const QUESTION_SHORT_KEYS: Record<RiskQuestionId, string> = {
    l1: 'risk.levels.nav.short.l1',
    move: 'risk.levels.nav.short.move',
    l2: 'risk.levels.nav.short.l2',
    l3: 'risk.levels.nav.short.l3',
    l4: 'risk.levels.nav.short.l4',
};

/** The question before (-1) or after (1) `current`; null past either end. */
export function neighbourQuestion(questions: readonly RiskQuestionId[], current: RiskQuestionId, step: -1 | 1): RiskQuestionId | null {
    const at = questions.indexOf(current);
    return at < 0 ? null : (questions[at + step] ?? null);
}

/** The portfolio's row of L3's table as it stands on screen. */
export interface PortfolioReturn {
    annualReturn: number | null;
    volatility: number | null;
    sharpe: number | null;
}

/** That row's figures; null while the table has no such row, or none that day. */
export function portfolioReturn(rows: readonly Pick<RiskReturnRow, 'role' | 'blank' | 'expectedReturn' | 'volatility' | 'sharpe'>[]): PortfolioReturn | null {
    const row = rows.find((candidate) => candidate.role === 'portfolio');
    return row && !row.blank ? {annualReturn: row.expectedReturn, volatility: row.volatility, sharpe: row.sharpe ?? null} : null;
}

/** What the menu's figures are read from: the numbers the sections draw. */
export interface QuestionSources {
    /** L1's cards, each a magnitude: the worst fall, a bad day, thirty bad days. */
    falls: Partial<Record<HurtRow['id'], number>>;
    rally: number | null;
    bestDay: number | null;
    /** Gains against losses. */
    omega: number | null;
    /** The independent bets, and the positions they are measured on. */
    bets: number | null;
    positions: number;
    /** The share of the portfolio L2 does not measure. */
    uncovered: number | null;
    portfolio: PortfolioReturn | null;
}

export type QuestionBadgeId = 'worst' | 'day' | 'month' | 'rally' | 'bestDay' | 'omega' | 'bets' | 'uncovered' | 'return' | 'volatility' | 'sharpe';

/** One figure of a question in the menu: its word, and the figure as its section writes it. */
export interface QuestionBadge {
    id: QuestionBadgeId;
    label: string;
    text: string;
    /** The role utilities of the pill. */
    tone: string;
    measured: boolean;
}

/** The pill of a figure with no sign, or of a zero. */
export const NEUTRAL_BADGE = 'border border-lf-subtle bg-lf-card text-lf-primary';

function badgeTone(sign: number): string {
    if (sign === 0) return NEUTRAL_BADGE;
    return sign > 0 ? SIGN_BADGE.gain : SIGN_BADGE.loss;
}

/** A question's figures in the order they matter: a row shows the first two always, the third where it fits. */
export function questionBadges(id: RiskQuestionId, sources: QuestionSources, t: MoveTranslator): QuestionBadge[] {
    const badge = (badgeId: QuestionBadgeId, label: string, value: number | null | undefined, text: (value: number) => string, sign: (value: number) => number = () => 0): QuestionBadge =>
        value == null ? {id: badgeId, label, text: '\u2014', tone: NEUTRAL_BADGE, measured: false} : {id: badgeId, label, text: text(value), tone: badgeTone(sign(value)), measured: true};
    const fall = (value: number): number => -value;
    const rise = (value: number): number => value;
    switch (id) {
        case 'l1':
            return [badge('worst', t('risk.levels.nav.badge.worst'), sources.falls.worst, lossPercent, fall), badge('day', t('risk.levels.nav.badge.day'), sources.falls.day, lossPercent, fall), badge('month', t('risk.levels.nav.badge.month'), sources.falls.month, lossPercent, fall)];
        case 'move':
            return [
                badge('rally', t('risk.levels.nav.badge.rally'), sources.rally, gainPercent, rise),
                badge('bestDay', t('risk.levels.nav.badge.bestDay'), sources.bestDay, gainPercent, rise),
                badge('omega', t('risk.levels.nav.badge.omega'), sources.omega, (omega) => t('risk.assetSet.levels.move.times', {values: {value: omegaFigure(omega)}})),
            ];
        case 'l2':
            return [
                badge('bets', t('risk.levels.nav.badge.bets'), sources.bets, (bets) => (sources.positions > 0 ? t('risk.levels.nav.badge.betsOf', {values: {value: formatIndex(bets), positions: sources.positions}}) : formatIndex(bets))),
                badge('uncovered', t('risk.levels.nav.badge.uncovered'), sources.uncovered, (share) => formatShare(share, 1)),
            ];
        case 'l3':
            return [
                // The sign of what is written: a return the table rounds to 0.0% is a zero.
                badge('return', t('risk.levels.nav.badge.return'), sources.portfolio?.annualReturn, returnText, (annual) => Math.round(annual * 1000)),
                badge('volatility', t('risk.levels.nav.badge.volatility'), sources.portfolio?.volatility, volatilityText),
                badge('sharpe', t('risk.levels.l3.sharpe'), sources.portfolio?.sharpe, formatRatio),
            ];
        case 'l4':
            return [];
    }
}

/** The badges a row always shows, on two lines if one cannot hold them. */
const FEWEST_BADGES = 2;

/**
 * How many badges a row shows (the developer, 28/12/2026): all of them when they stand on one line of `room` px, else the
 * first two. Measured widths, so the language, the figures and the font size decide, never a breakpoint.
 */
export function badgesInRow(widths: readonly number[], gap: number, room: number): number {
    const line = widths.reduce((sum, width) => sum + width, 0) + gap * Math.max(0, widths.length - 1);
    return room > 0 && line <= room ? widths.length : Math.min(FEWEST_BADGES, widths.length);
}

export type QuestionProblem = 'warning' | 'error';

/**
 * The mark of a question whose section says something went wrong, so a section out of view does not hide it: an error for
 * a measurement that failed or an answer that never came, a warning for one the data cannot give or a note about it.
 */
export function questionProblem(health: readonly Pick<ResultHealth, 'status'>[], errorCodes: readonly string[] = [], reasons = 0): QuestionProblem | null {
    if (health.some((entry) => entry.status === 'failed')) return 'error';
    if (health.length > 0 || reasons > 0) return 'warning';
    return errorCodes.length > 0 ? 'error' : null;
}

/**
 * The section the reader has reached: the last one whose top is at or above `line`, the first while none is. At the end of
 * the page it is the last one, which may be too short to ever get that high.
 */
export function questionOnScreen(tops: readonly {id: RiskQuestionId; top: number}[], line: number, atEnd: boolean): RiskQuestionId | null {
    if (tops.length === 0) return null;
    if (atEnd) return tops[tops.length - 1].id;
    let reached = tops[0].id;
    for (const {id, top} of tops) if (top <= line) reached = id;
    return reached;
}
