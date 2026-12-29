import type {AiExportAcceptanceLabels, AiExportMenuLabels} from './AiExportMenu.svelte';
import {AiExportContractMismatchError, AiExportNetworkError, AiExportProblemError, AiExportUnknownError, AiExportValidationError, type AiExportProblemDetail} from './aiExportClient';
import {AiExportChoiceUnavailableError, AiExportClipboardUnavailableError, type PreparedAiExport} from './aiExportClipboard';
import {formatAiExportByteSize, formatAiExportTokenCount} from './aiExportOptions';
import type {AiExportCatalogCompatibilityResult} from './catalog/compatibility';
import type {AiExportResponseLanguageDisplayName} from './templates/promptRenderer';
import {uiLocale} from '$lib/stores/app/uiLocale';

type AiExportTranslationValue = string | number | boolean | null | undefined;
export type AiExportTranslate = (key: string, options?: {values?: Record<string, AiExportTranslationValue>}) => string;

export interface AiExportSuccessMessages {
    readonly copied: string;
    readonly privacyNotice: string;
}

export function aiExportResponseLanguageFromLocale(locale: string | null | undefined): AiExportResponseLanguageDisplayName {
    const code = locale?.trim().toLowerCase().split(/[-_]/, 1)[0];
    if (code === 'it') return 'Italian';
    if (code === 'fr') return 'French';
    if (code === 'es') return 'Spanish';
    return 'English';
}

/** Stands in for the bold part of the acceptance notice's third line, to split the translated line around it. */
const ACCEPTANCE_STRONG_MARK = '\u0000';

/**
 * The acceptance notice (78 R1): the developer's three lines, the third with its bold opening. The bold part is a key
 * of its own, placed by `{strong}` in the line's key, so each language keeps its own punctuation around it.
 */
export function buildAiExportAcceptanceLabels(t: AiExportTranslate): AiExportAcceptanceLabels {
    const line3 = t('aiExport.acceptance.line3', {values: {strong: ACCEPTANCE_STRONG_MARK}});
    const at = line3.indexOf(ACCEPTANCE_STRONG_MARK);
    return {
        title: t('aiExport.acceptance.title'),
        line1: t('aiExport.acceptance.line1'),
        line2: t('aiExport.acceptance.line2'),
        line3Before: at < 0 ? '' : line3.slice(0, at),
        line3Strong: t('aiExport.acceptance.line3Strong'),
        line3After: at < 0 ? line3 : line3.slice(at + ACCEPTANCE_STRONG_MARK.length),
        accept: t('aiExport.acceptance.accept'),
        cancel: t('common.cancel'),
    };
}

export function buildAiExportMenuLabels(t: AiExportTranslate, compatibility: AiExportCatalogCompatibilityResult, triggerLabel: string): AiExportMenuLabels {
    const selectionLabels: Record<string, string> = {};
    const selectionDescriptions: Record<string, string> = {};
    for (const selection of compatibility.selections) {
        selectionLabels[selection.id] = t(selection.entry.display_i18n_key);
        selectionDescriptions[selection.id] = t(selection.entry.description_i18n_key);
    }
    return {
        triggerLabel,
        panelLabel: t('aiExport.panelLabel'),
        acceptance: buildAiExportAcceptanceLabels(t),
        options: {
            categoryLabel: t('aiExport.category'),
            categoryLabels: {
                dataset: t('aiExport.exportData'),
                analysis: t('aiExport.requestAnalysis'),
            },
            categoryHelp: {
                dataset: t('aiExport.exportDataHelp'),
                analysis: t('aiExport.requestAnalysisHelp'),
            },
            selectionLabel: t('aiExport.selection'),
            selectionLabels,
            selectionDescriptions,
            detailLevelLabel: t('aiExport.detailLevel'),
            detailLevelHelp: {
                compact: t('aiExport.detailLevelHelp.compact'),
                standard: t('aiExport.detailLevelHelp.standard'),
                full: t('aiExport.detailLevelHelp.full'),
            },
            detailLevelLabels: {
                compact: t('aiExport.details.compact'),
                standard: t('aiExport.details.standard'),
                full: t('aiExport.details.full'),
            },
            periodLabel: t('aiExport.period'),
            periodHelp: t('aiExport.periodHelp'),
            periodPresetLabels: {
                '3m': t('datePicker.presets.months', {values: {n: 3}}),
                '6m': t('datePicker.presets.months', {values: {n: 6}}),
                '1y': t('datePicker.presets.years', {values: {n: 1}}),
                custom: t('aiExport.periodCustom'),
            },
            periodUnitLabels: {
                days: t('datePicker.granularity.days'),
                weeks: t('datePicker.granularity.weeks'),
                months: t('datePicker.granularity.months'),
                years: t('datePicker.granularity.years'),
            },
            periodUnitShortLabels: {
                days: t('datePicker.granularity.daysShort').toUpperCase(),
                weeks: t('datePicker.granularity.weeksShort').toUpperCase(),
                months: t('datePicker.granularity.monthsShort').toUpperCase(),
                years: t('datePicker.granularity.yearsShort').toUpperCase(),
            },
            userNotesLabel: t('aiExport.userNotes'),
            userNotesPlaceholder: t('aiExport.userNotesPlaceholder'),
            payloadStatsLabel: t('aiExport.payloadStats'),
            payloadStatsHelp: t('aiExport.payloadStatsHelp'),
            tokenUnitLabel: t('aiExport.tokenUnit'),
            tokenSeverityLabels: {
                normal: t('aiExport.tokenSeverity.normal'),
                warning: t('aiExport.tokenSeverity.warning'),
                large: t('aiExport.tokenSeverity.large'),
            },
            prepareLabel: t('aiExport.copy'),
            preparingLabel: t('aiExport.preparing'),
            copyAnywayLabel: t('aiExport.copyAnyway'),
            copyReadyLabel: t('aiExport.copyReady'),
            stepLabels: {
                request: t('aiExport.step.request'),
                render: t('aiExport.step.render'),
                copy: t('aiExport.step.copy'),
            },
            progressLabel: t('aiExport.progress'),
            slowLabel: t('aiExport.slow'),
            useCompactLabel: t('aiExport.useCompact'),
        },
    };
}

export function getAiExportSuccessMessages(t: AiExportTranslate, result: Pick<PreparedAiExport, 'options' | 'stats'>): AiExportSuccessMessages {
    const detail = t(`aiExport.details.${result.options.detailLevel}`);
    // The message is in the interface language, and so are its figures (M-18): not in the
    // language the prompt asks the model to answer in.
    const locale = uiLocale();
    const tokens = formatAiExportTokenCount(result.stats.finalPrompt.estimatedTokens, locale, t('aiExport.tokenUnit'));
    const bytes = formatAiExportByteSize(result.stats.finalPrompt.byteCountUtf8, locale);
    return {
        copied: t('aiExport.copied', {values: {detail, tokens, bytes}}),
        privacyNotice: t('aiExport.privacyNotice', {values: {detail}}),
    };
}

function problemMessage(t: AiExportTranslate, problem: AiExportProblemDetail): string {
    if (problem.code === 'version_mismatch') return t('aiExport.contractMismatch');
    if (problem.code === 'unsupported_selection') return t('aiExport.catalogUnavailable');
    // J-50: the selection reads more days of prices over this period than one request may build — a shorter period helps.
    // 78 L10b: the user owns no broker, so a selection that reads positions or exposure has nothing to read.
    if (problem.code === 'selection_not_applicable' && problem.reason_code === 'no_owned_brokers') return t('aiExport.noOwnedBrokers');
    if (problem.code === 'selection_not_applicable') return t(problem.reason_code === 'too_many_price_days' ? 'aiExport.tooManyPriceDays' : 'aiExport.selectionNotApplicable');
    if (problem.code === 'broker_access_denied' || problem.code === 'entity_not_found') return t('aiExport.entityNotFound');
    return t('aiExport.sourceUnavailable');
}

/** Nobody answered in time: the page stopped waiting, or the server (504) or a proxy before it (504, Cloudflare's 524) did. */
function tookTooLong(error: unknown): boolean {
    if (error instanceof AiExportNetworkError) return error.code === 'ECONNABORTED' || error.code === 'ETIMEDOUT';
    return error instanceof AiExportUnknownError && (error.status === 504 || error.status === 524);
}

export function getAiExportErrorMessage(t: AiExportTranslate, error: unknown): string {
    if (error instanceof AiExportChoiceUnavailableError) return t('aiExport.catalogUnavailable');
    if (error instanceof AiExportContractMismatchError) return t('aiExport.contractMismatch');
    if (error instanceof AiExportProblemError) return problemMessage(t, error.problem);
    if (error instanceof AiExportValidationError) return t('aiExport.validationFailed');
    if (tookTooLong(error)) return t('aiExport.tooSlow');
    if (error instanceof AiExportNetworkError) return t('aiExport.networkFailed');
    if (error instanceof AiExportClipboardUnavailableError) return t(error.reason === 'not_focused' ? 'aiExport.clipboardNotFocused' : 'aiExport.clipboardUnavailable');
    return t('aiExport.genericFailed');
}
