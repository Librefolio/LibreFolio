/**
 * riskLevelNav — the Risk tab's questions as a way to move among them (TJ-F8): which ones a page has, their neighbours,
 * the badges of each and how many a row shows, how a problem is marked, and the section on screen. Every figure is invented.
 */
import {beforeEach, describe, expect, it} from 'vitest';
import {SIGN_BADGE} from '$lib/theme/toneClasses';

import {omegaFigure} from '../moveFigures';
import {formatRatio} from '../riskAnalysisHelpers';
import {returnText, volatilityText} from '../riskReturnLevel';
import {gainPercent, lossPercent} from './l1/l1Helpers';
import {badgesInRow, isNarrowTab, NARROW_TAB, NEUTRAL_BADGE as NEUTRAL, neighbourQuestion, portfolioReturn, questionBadges, questionOnScreen, questionProblem, riskQuestions, type QuestionSources, type RiskQuestionId} from './riskLevelNav';
import {formatIndex, formatShare} from './shareFormat';

const NONE: QuestionSources = {falls: {}, rally: null, bestDay: null, omega: null, bets: null, positions: 0, uncovered: null, portfolio: null};
let sources: QuestionSources;
beforeEach(() => {
    sources = {falls: {worst: 0.123, day: 0.021, month: 0.064}, rally: 0.234, bestDay: 0.034, omega: 1.23, bets: 2.84, positions: 8, uncovered: 0.126, portfolio: {annualReturn: 0.071, volatility: 0.118, sharpe: 0.84}};
});

describe('the questions of a page', () => {
    it('five on a portfolio or a broker, three on one asset, in the page’s order', () => {
        expect(riskQuestions(false)).toEqual(['l1', 'move', 'l2', 'l3', 'l4']);
        expect(riskQuestions(true)).toEqual(['l1', 'move', 'l4']);
    });

    it('the arrows stop at both ends and skip what the page does not have', () => {
        const all = riskQuestions(false);
        expect(neighbourQuestion(all, 'l1', -1)).toBeNull();
        expect(neighbourQuestion(all, 'l1', 1)).toBe('move');
        expect(neighbourQuestion(all, 'l4', 1)).toBeNull();
        expect(neighbourQuestion(all, 'l4', -1)).toBe('l3');
        expect(neighbourQuestion(riskQuestions(true), 'move', 1)).toBe('l4');
        expect(neighbourQuestion(riskQuestions(true), 'l3', 1)).toBeNull();
    });
});

describe('the width that shows one question at a time', () => {
    it('is under the threshold, and an unmeasured tab is wide', () => {
        expect(isNarrowTab(0)).toBe(false);
        expect(isNarrowTab(1)).toBe(true);
        expect(isNarrowTab(NARROW_TAB - 1)).toBe(true);
        expect(isNarrowTab(NARROW_TAB)).toBe(false);
    });
});

describe('the badges of each question', () => {
    const t = (key: string, options?: {values?: Record<string, string | number>}) => (options?.values ? `${key}|${Object.values(options.values).join('|')}` : key);
    const badges = (id: RiskQuestionId, from = sources) => questionBadges(id, from, t);
    const ids = (oneAsset: boolean) => riskQuestions(oneAsset).map((id) => badges(id).map((badge) => badge.id));

    it('are the three figures of the plan in its order, two for the third question, none for «What if…?»', () => {
        expect(ids(false)).toEqual([['worst', 'day', 'month'], ['rally', 'bestDay', 'omega'], ['bets', 'uncovered'], ['return', 'volatility', 'sharpe'], []]);
        expect(ids(true)).toEqual([['worst', 'day', 'month'], ['rally', 'bestDay', 'omega'], []]);
    });

    it('carry the figures their sections write, in the same words', () => {
        const texts = (id: RiskQuestionId) => badges(id).map((badge) => badge.text);
        expect(texts('l1')).toEqual([lossPercent(0.123), lossPercent(0.021), lossPercent(0.064)]);
        expect(texts('move')).toEqual([gainPercent(0.234), gainPercent(0.034), `risk.assetSet.levels.move.times|${omegaFigure(1.23)}`]);
        expect(texts('l2')).toEqual([`risk.levels.nav.badge.betsOf|${formatIndex(2.84)}|8`, formatShare(0.126, 1)]);
        expect(texts('l3')).toEqual([returnText(0.071), volatilityText(0.118), formatRatio(0.84)]);
    });

    it('are a dash when there is none, never a zero, and never missing', () => {
        for (const id of ['l1', 'move', 'l2', 'l3'] as RiskQuestionId[]) {
            expect(badges(id, NONE), id).toHaveLength(badges(id).length);
            for (const badge of badges(id, NONE)) expect(badge, badge.id).toMatchObject({text: '\u2014', measured: false, tone: NEUTRAL});
        }
    });

    it('take the colour of a sign where there is one: a fall is a loss, a rise a gain, a count or a spread neither', () => {
        const tones = (id: RiskQuestionId, from = sources) => badges(id, from).map((badge) => badge.tone);
        expect(tones('l1')).toEqual([SIGN_BADGE.loss, SIGN_BADGE.loss, SIGN_BADGE.loss]);
        expect(tones('move')).toEqual([SIGN_BADGE.gain, SIGN_BADGE.gain, NEUTRAL]);
        expect(tones('l2')).toEqual([NEUTRAL, NEUTRAL]);
        expect(tones('l3')).toEqual([SIGN_BADGE.gain, NEUTRAL, NEUTRAL]);
        expect(tones('move', {...sources, bestDay: -0.01})[1], 'a best day that lost').toBe(SIGN_BADGE.loss);
        expect(tones('l3', {...sources, portfolio: {annualReturn: -0.02, volatility: null, sharpe: -0.4}})).toEqual([SIGN_BADGE.loss, NEUTRAL, NEUTRAL]);
    });

    it('are neutral at zero, and for a return the table writes as zero', () => {
        const zero: QuestionSources = {...sources, falls: {worst: 0, day: 0, month: 0}, rally: 0, bestDay: 0, portfolio: {annualReturn: 0, volatility: 0, sharpe: 0}};
        for (const id of ['l1', 'move', 'l3'] as RiskQuestionId[]) for (const badge of badges(id, zero)) expect(badge.tone, badge.id).toBe(NEUTRAL);
        for (const annualReturn of [0.0004, -0.0004]) expect(badges('l3', {...zero, portfolio: {annualReturn, volatility: 0, sharpe: 0}})[0].tone).toBe(NEUTRAL);
    });

    it('the bets stand alone when nothing says of how many', () => {
        expect(badges('l2', {...sources, positions: 0})[0].text).toBe(formatIndex(2.84));
    });
});

describe('how many badges a row shows', () => {
    it('all three only when they stand on one line, gaps included', () => {
        expect(badgesInRow([80, 100, 90], 6, 282)).toBe(3);
        expect(badgesInRow([80, 100, 90], 6, 281.9)).toBe(2);
    });

    it('never fewer than two, however narrow the row, and no more than there are', () => {
        expect(badgesInRow([80, 100, 90], 6, 40)).toBe(2);
        expect(badgesInRow([80, 100], 6, 40)).toBe(2);
        expect(badgesInRow([80, 100], 6, 900)).toBe(2);
        expect(badgesInRow([], 6, 900)).toBe(0);
    });

    it('a row not measured yet shows two', () => {
        expect(badgesInRow([0, 0, 0], 0, 0)).toBe(2);
    });
});

describe('L3’s figures are the Portfolio’s row on screen', () => {
    const asset = {expectedReturn: 0.3, volatility: 0.4, sharpe: 0.5};
    it('reads the row, and changes with it', () => {
        expect(portfolioReturn([asset, {role: 'benchmark', ...asset}, {role: 'portfolio', expectedReturn: 0.05, volatility: 0.1, sharpe: 0.3}])).toEqual({annualReturn: 0.05, volatility: 0.1, sharpe: 0.3});
        expect(portfolioReturn([{role: 'portfolio', expectedReturn: -0.01, volatility: 0.2}])).toEqual({annualReturn: -0.01, volatility: 0.2, sharpe: null});
    });

    it('is missing without a Portfolio row, or on a day it has no point', () => {
        expect(portfolioReturn([asset])).toBeNull();
        expect(portfolioReturn([{role: 'portfolio', blank: 'no window yet', expectedReturn: 0.05, volatility: 0.1}])).toBeNull();
    });
});

describe('the mark of a problem', () => {
    it('an error for what failed, a warning for what the data cannot give or for a note, nothing otherwise', () => {
        expect(questionProblem([])).toBeNull();
        expect(questionProblem([{status: 'unavailable'}], ['insufficient_history'])).toBe('warning');
        expect(questionProblem([{status: 'partial'}])).toBe('warning');
        expect(questionProblem([{status: 'unavailable'}, {status: 'failed'}])).toBe('error');
        expect(questionProblem([], [], 1)).toBe('warning');
        expect(questionProblem([], ['discarded']), 'an answer that never came').toBe('error');
    });
});

describe('the section on screen', () => {
    const tops = (...values: number[]) => values.map((top, index) => ({id: riskQuestions(false)[index], top}));
    it('is the last one that reached the line', () => {
        expect(questionOnScreen(tops(200, 700, 1200), 120, false)).toBe('l1');
        expect(questionOnScreen(tops(-500, 120, 900), 120, false)).toBe('move');
        expect(questionOnScreen(tops(-900, -100, 90), 120, false)).toBe('l2');
    });

    it('is the last of the page once the page ends, and none on an empty one', () => {
        expect(questionOnScreen(tops(-900, -100, 400), 120, true)).toBe('l2');
        expect(questionOnScreen([], 120, true)).toBeNull();
    });
});
