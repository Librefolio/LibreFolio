"""Frontend utility & component E2E tests: auth, settings, files, select, image-crop, utilities."""

import os
import subprocess

from . import _common
from ._common import Colors, _get_category_tests_for_all, _run_test_suite, add_test, make_category, print_error, print_header, print_section, print_success
from ._coverage import vitest_env
from ._frontend_common import _ensure_db_populated, _ensure_frontend_build, _ensure_test_users, _run_playwright, reset_setup_scope


def front_utility_unit(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run core store + shared input/select primitive unit tests (Vitest).

    Supplied name-pattern regexes are OR-joined; no names runs the full catalog.
    """
    print(f"\n{Colors.BLUE}Running: Core store Vitest unit tests{Colors.NC}")
    if test_names:
        print(f"{Colors.YELLOW}Filter: {' | '.join(test_names)}{Colors.NC}")
    result = subprocess.run(
        [
            "npx",
            "vitest",
            "run",
            "src/lib/stores/core/entityStore.test.ts",
            "src/lib/stores/app/onboarding.test.ts",
            "src/lib/stores/app/privacyStore.test.ts",
            "src/lib/stores/app/privacyStoreSsr.test.ts",
            "src/lib/stores/app/navigationStore.test.ts",
            "src/lib/stores/app/settings.test.ts",
            # FM-4: language, theme and settings when the browser refuses localStorage; the stored keys and formats.
            "src/lib/stores/app/refusedStorage.test.ts",
            "src/lib/stores/app/globalSettings.test.ts",
            "src/lib/stores/app/language.test.ts",
            "src/lib/components/ui/select/optionFilter.test.ts",
            "src/lib/utils/__tests__/dateArrowStep.test.ts",
            "src/lib/utils/__tests__/dateOnly.test.ts",
            "src/lib/utils/__tests__/stepSeries.test.ts",
            "src/lib/utils/__tests__/stepSeries.snap.test.ts",
            "src/lib/utils/__tests__/internalPath.test.ts",
            "src/lib/utils/icons/servedIcon.test.ts",
            "src/lib/utils/__tests__/parseDecimalInput.test.ts",
            "src/lib/utils/__tests__/parseTypedDate.test.ts",
            "src/lib/utils/core/shortYearDates.gate.test.ts",
            "src/lib/features/transactions/import/requestConcurrency.test.ts",
            "src/lib/api/bulkBatches.test.ts",
            "src/lib/api/bulkBatchesGroups.test.ts",
            "src/lib/components/charts/__tests__/compactDensity.test.ts",
            "src/lib/components/charts/__tests__/stepTooltip.test.ts",
            "src/lib/components/charts/__tests__/valueAxisTicks.test.ts",
            "src/lib/components/charts/__tests__/timeSeriesAggregation.yearly.test.ts",
            "src/lib/utils/chartReady.test.ts",
            "src/lib/components/charts/PriceChartFull.unionAxis.test.ts",
            "src/lib/components/charts/lineShape.test.ts",
            "src/lib/components/charts/LineShapePicker.test.ts",
            "src/lib/components/charts/lineShapePreviewData.test.ts",
            "src/lib/components/charts/ChartAestheticsSection.lineShape.test.ts",
            "src/lib/stores/chartSettingsStore.lineShape.test.ts",
            "src/lib/components/charts/__tests__/dayPointerSnap.test.ts",
            "src/lib/features/assets/reducedPriceCache.test.ts",
            "src/lib/features/assets/liveHead.test.ts",
            "src/lib/utils/__tests__/chartUtils.test.ts",
            "src/lib/utils/__tests__/reducedPriceQuery.test.ts",
            "src/lib/features/assets/targetSampleLoader.test.ts",
            "src/lib/utils/__tests__/reducedFxQuery.test.ts",
            "src/lib/api/bulkRefusal.test.ts",
            "src/lib/api/writeRefusal.test.ts",
            "src/lib/features/files/urlFilters.test.ts",
            "src/lib/utils/__tests__/trySave.test.ts",
            "src/lib/utils/layout/headerScroll.test.ts",
            "src/lib/utils/layout/headerOffset.test.ts",
            "src/lib/utils/layout/labelShrink.test.ts",
            "src/lib/utils/layout/anchoredPlacement.test.ts",
            "src/lib/utils/layout/anchoredPanel.test.ts",
            "src/lib/utils/layout/dropdownPosition.test.ts",
            "src/lib/utils/security/connectionSecurity.test.ts",
            "src/lib/features/signals/__tests__/loadComparisonData.test.ts",
            "src/lib/features/signals/comparisonLoader.svelte.test.ts",
            "src/lib/features/signals/oneSyncPerAsset.svelte.test.ts",
            "src/lib/features/signals/detailSignalViews.test.ts",
            "src/lib/components/charts/signalLabel.test.ts",
            "src/lib/features/signals/__tests__/chartPageSignals.test.ts",
            "src/lib/features/signals/__tests__/chartSignalRendering.test.ts",
            "src/lib/features/signals/__tests__/comparisonSeries.test.ts",
            "src/lib/features/signals/__tests__/fxDetailCalendar.test.ts",
            "src/lib/features/signals/__tests__/crossTypeCalendar.test.ts",
            "src/lib/features/signals/__tests__/fxDetailRollingReturn.wiring.test.ts",
            "src/lib/features/signals/__tests__/comparisonAssetsFeed.wiring.test.ts",
            "src/lib/services/fxCreationSync.test.ts",
            "src/lib/utils/sync/__tests__/syncToastHelpers.test.ts",
            "src/lib/utils/sync/storedPriceCounts.test.ts",
            "src/lib/utils/sync/__tests__/storedPriceCountsLoader.svelte.test.ts",
            "src/lib/stores/firstSeriesDates.test.ts",
            "src/lib/stores/allPeriod.test.ts",
            "src/lib/utils/sync/__tests__/syncRange.test.ts",
            "src/lib/utils/sync/__tests__/syncHelpers.test.ts",
            "src/lib/utils/sync/__tests__/syncRequests.test.ts",
            "src/lib/stores/reference/fxRoutesStore.test.ts",
            "src/lib/stores/reference/referenceCatalogue.test.ts",
            "src/lib/stores/reference/pluginCatalogues.test.ts",
            "src/lib/stores/reference/userDirectory.test.ts",
            "src/lib/stores/reference/fxRoutesRefresh.wiring.test.ts",
            "src/lib/features/assets/profile/profileSources.test.ts",
            "src/lib/utils/__tests__/providerHelpers.test.ts",
            "src/lib/utils/core/__tests__/formatDecimal.test.ts",
            "src/lib/utils/core/__tests__/escapeHtml.test.ts",
            "src/lib/utils/core/__tests__/entityLink.test.ts",
            "src/lib/utils/core/__tests__/translateOr.test.ts",
            "src/lib/utils/core/emptyTranslation.test.ts",
            "src/lib/utils/core/__tests__/formatPercent.test.ts",
            "src/lib/utils/core/__tests__/sumOf.test.ts",
            "src/lib/utils/core/__tests__/changePct.test.ts",
            "src/lib/utils/core/__tests__/formatFixed.test.ts",
            "src/lib/utils/core/__tests__/quantityHtml.test.ts",
            "src/lib/components/table/tweenedCells.test.ts",
            "src/lib/stores/app/uiLocale.test.ts",
            "src/lib/utils/files/upload.test.ts",
            "src/lib/utils/files/storageLimit.test.ts",
            "src/lib/features/dashboard/positionKey.test.ts",
            "src/lib/utils/core/__tests__/finiteNumber.test.ts",
            "src/lib/utils/core/__tests__/quoteBaseScale.test.ts",
            "src/lib/utils/core/guards.test.ts",
            "src/lib/utils/core/distributionWeights.test.ts",
            "src/lib/utils/currency/currencyDigits.test.ts",
            "src/lib/utils/fx/pairSlug.test.ts",
            "src/lib/components/charts/axisLabelHelpers.test.ts",
            "src/lib/utils/core/__tests__/formatAxisDate.test.ts",
            "src/lib/utils/core/__tests__/formatCount.test.ts",
            "src/lib/utils/core/__tests__/formatDayWeekday.test.ts",
            "src/lib/utils/core/__tests__/resizeWatcher.test.ts",
            "src/lib/utils/core/__tests__/clickOutside.test.ts",
            "src/lib/utils/core/__tests__/formatDateTime.test.ts",
            "src/lib/utils/core/__tests__/clearTimer.test.ts",
            "src/lib/utils/core/debounce.test.ts",
            "src/lib/utils/core/__tests__/chunkReload.test.ts",
            "src/lib/utils/core/__tests__/chunkReload.dom.test.ts",
            "src/lib/utils/docs/searchLanguage.test.ts",
            "src/lib/utils/docs/searchLanguage.dom.test.ts",
            "src/lib/utils/docs/movedAnchors.test.ts",
            "src/lib/utils/docs/movedAnchors.dom.test.ts",
            "src/lib/utils/docs/navEnhance.dom.test.ts",
            "src/lib/utils/docs/bmcWidget.dom.test.ts",
            "src/lib/utils/docs/docsUrl.test.ts",
            "src/hooks.client.test.ts",
            # Static demo, SD-1: the words the demo rewrites, read against the seed and the plugin codes.
            "src/lib/features/demo/demoShowcase.test.ts",
            "src/lib/utils/__tests__/text.test.ts",
            "src/lib/types/__tests__/safeAccessors.test.ts",
            "src/lib/features/transactions/import/importDedup.test.ts",
            "src/lib/features/transactions/import/importMerge.test.ts",
            "src/lib/features/transactions/import/importCompare.test.ts",
            "src/lib/features/transactions/resolveValidationMessage.test.ts",
            "src/lib/features/transactions/resolveValidationMessage.decimals.test.ts",
            "src/lib/features/transactions/dateOutOfRangeCatalogue.test.ts",
            "src/lib/features/transactions/txDisplayHelpers.test.ts",
            "src/lib/features/transactions/txTableRows.test.ts",
            "src/lib/features/transactions/transactionTypeName.test.ts",
            "src/lib/features/transactions/chargeLinkRules.test.ts",
            "src/lib/features/transactions/links/txGroupRows.test.ts",
            "src/lib/features/transactions/chargesDeleteFlow.svelte.test.ts",
            "src/lib/features/transactions/chargesLinkFlow.svelte.test.ts",
            "src/lib/features/transactions/chargesUnlinkFlow.svelte.test.ts",
            "src/lib/features/transactions/txStore.test.ts",
            "src/lib/features/transactions/txStoreReactivity.svelte.test.ts",
            "src/lib/features/transactions/transactionsListCache.test.ts",
            "src/lib/features/transactions/transactionsFreshness.test.ts",
            "src/lib/features/transactions/commitRefusal.test.ts",
            "src/lib/features/transactions/resolveBrimNotice.test.ts",
            "src/lib/features/transactions/resolveBrimNotice.amounts.test.ts",
            "src/lib/features/transactions/resolveBrimNotice.commentCode.test.ts",
            "src/lib/features/transactions/brimDanskeChargesNotices.test.ts",
            "src/lib/features/transactions/events/eventTypes.test.ts",
            "src/lib/features/transactions/form/signHintColor.test.ts",
            "src/lib/features/transactions/import/importResolutionHelpers.test.ts",
            "src/lib/features/transactions/import/assetResolution.test.ts",
            "src/lib/features/transactions/import/duplicatesState.test.ts",
            "src/lib/features/transactions/import/fixStep.svelte.test.ts",
            "src/lib/features/transactions/import/wizardSteps.svelte.test.ts",
            "src/lib/features/transactions/import/fixedEnglishWords.test.ts",
            "src/lib/features/transactions/import/identifierPrompt.test.ts",
            "src/lib/features/transactions/import/importRowState.test.ts",
            "src/lib/features/transactions/import/importNeutralLegs.test.ts",
            "src/lib/features/transactions/import/importDuplicateResolver.test.ts",
            "src/lib/features/transactions/form/txFormFields.test.ts",
            "src/lib/features/transactions/form/txFormChecks.test.ts",
            "src/lib/features/transactions/form/txTradeAmount.test.ts",
            "src/lib/features/transactions/form/rewardValue.test.ts",
            "src/lib/features/transactions/form/txCharges.test.ts",
            "src/lib/features/transactions/preFloorDate.test.ts",
            "src/lib/components/charts/echartsTooltipHelpers.test.ts",
            "src/lib/components/charts/resolutionSyncTimer.test.ts",
            "src/lib/components/charts/echartsAnimationConfig.test.ts",
            "src/lib/components/charts/echartsZoomPan.test.ts",
            "src/lib/components/charts/geographyMapHelpers.test.ts",
            "src/lib/components/charts/worldMap.test.ts",
            "src/lib/components/charts/doublePress.test.ts",
            "src/lib/components/charts/priceChartHelpers.test.ts",
            "src/lib/components/charts/zoomedAxisLabels.test.ts",
            "src/lib/components/charts/candlestickChartHelpers.test.ts",
            "src/lib/features/signals/components/chartSignalsHelpers.test.ts",
            "src/lib/components/charts/lineChartHelpers.sessionGaps.test.ts",
            "src/lib/components/charts/scatterChartHelpers.test.ts",
            "src/lib/components/charts/scatterTrajectory.test.ts",
            "src/lib/components/charts/scatterTrajectoryOption.test.ts",
            "src/lib/components/charts/timelineLanes.test.ts",
            "src/lib/components/charts/timelineLanes.unchanged.test.ts",
            "src/lib/components/charts/timelineLanes.versions.test.ts",
            "src/lib/components/charts/textWidth.test.ts",
            "src/lib/components/charts/returnHistogramChartHelpers.test.ts",
            "src/lib/components/charts/ReturnHistogramChart.test.ts",
            "src/lib/features/risk/horizonExpression.test.ts",
            "src/lib/features/risk/SimulationHorizonField.test.ts",
            "src/lib/features/risk/RiskFreeRateField.test.ts",
            "src/lib/features/risk/riskFreeRateStore.test.ts",
            "src/lib/features/risk/riskFreeRateStore.reads.test.ts",
            "src/lib/features/risk/riskBenchmarkStore.reads.test.ts",
            "src/lib/features/risk/riskAnalysisHelpers.test.ts",
            "src/lib/features/risk/correlationHelpers.test.ts",
            "src/lib/features/risk/assetSetSelection.test.ts",
            "src/lib/features/risk/eligibility.test.ts",
            "src/lib/features/risk/matrixMetadata.test.ts",
            "src/lib/features/risk/assetSetLevels.test.ts",
            "src/lib/features/risk/assetSetTable.test.ts",
            "src/lib/features/risk/moveFigures.test.ts",
            "src/lib/features/risk/assetListRisk.test.ts",
            "src/lib/features/risk/assetSetI18n.test.ts",
            "src/lib/features/risk/warningTranslatorSites.test.ts",
            "src/nativeDateInput.gate.test.ts",
            "src/currencyField.gate.test.ts",
            # CF-12: the contract-fields check (a warning, never a red), on a small tree of its own.
            "src/contractFields.test.ts",
            "src/lib/components/ui/select/currencyChoice.test.ts",
            "src/lib/features/risk/syncTargets.test.ts",
            "src/lib/features/risk/stressBucketLabel.test.ts",
            "src/lib/features/risk/RiskReturnLevelPagination.test.ts",
            "src/lib/features/risk/riskWholeBroker.test.ts",
            "src/lib/features/risk/levels/L2DiversificationMatrix.test.ts",
            "src/lib/features/risk/levels/l1/ReturnHistogram.test.ts",
            "src/lib/features/risk/levels/L1HowMuchItHurts.test.ts",
            "src/lib/features/risk/levels/HowItMoves.test.ts",
            "src/lib/features/risk/levels/RiskPartialNoticeBadges.test.ts",
            "src/lib/features/risk/levels/l4/L4Rates.test.ts",
            "src/lib/features/assets/providerProbe.test.ts",
            "src/lib/features/assets/resolveProviderError.test.ts",
            "src/lib/features/assets/assetIdentifiers.test.ts",
            "src/lib/features/assets/providerComparisonQueue.test.ts",
            "src/lib/features/assets/currencyImpact.test.ts",
            "src/lib/features/transactions/eventReconciliation.test.ts",
            "src/lib/features/transactions/assetEventLink.test.ts",
            "src/lib/features/transactions/__tests__/transactionsReconcileButton.wiring.test.ts",
            "src/lib/features/assets/currencyChangeErrors.test.ts",
            "src/lib/features/assets/assetPatchResult.test.ts",
            "src/lib/features/assets/profile/profileStore.test.ts",
            "src/lib/features/assets/profile/profileEditState.test.ts",
            "src/lib/features/assets/profile/profileCorrection.test.ts",
            "src/lib/features/assets/profile/profileTabState.test.ts",
            "src/lib/features/coupon-calendar/couponCalendar.model.test.ts",
            "src/lib/features/coupon-calendar/portfolioCoupons.test.ts",
            "src/lib/features/coupon-calendar/couponMonthBars.model.test.ts",
            "src/lib/features/coupon-calendar/couponHeader.model.test.ts",
            "src/lib/features/portfolio-view/portfolioDataScope.coupons.test.ts",
            "src/lib/features/portfolio-view/portfolioData.coupons.test.ts",
            "src/lib/features/assets/profile/profileVoiceIcons.test.ts",
            "src/lib/features/assets/profile/profileChanges.test.ts",
            "src/lib/features/assets/profile/profileMapDiff.test.ts",
            "src/lib/features/assets/profile/profileHistory.test.ts",
            "src/lib/features/assets/profile/profileRefresh.test.ts",
            "src/lib/features/assets/profile/profileRealign.svelte.test.ts",
            "src/lib/features/assets/profile/profileBulkRefresh.svelte.test.ts",
            "src/lib/features/assets/profile/profileVisit.svelte.test.ts",
            "src/lib/features/assets/profile/profileEnrichers.test.ts",
            "src/lib/features/assets/profile/ProfileRealignModal.test.ts",
            "src/lib/features/assets/assetMergeCache.test.ts",
            "src/lib/features/assets/AssetMergeModal.test.ts",
            "src/lib/features/assets/profile/assetProfileDraft.test.ts",
            "src/lib/features/assets/enrichers/enrichersEditState.test.ts",
            "src/lib/features/assets/enrichers/enricherCalls.test.ts",
            "src/lib/features/assets/enrichers/recognizeStream.test.ts",
            "src/lib/features/assets/enrichers/enricherSearchStream.test.ts",
            "src/lib/features/assets/bulk/assetBulkEdit.test.ts",
            "src/lib/features/assets/bulk/assetBulkVerify.test.ts",
            "src/lib/features/assets/assetPayload.test.ts",
            "src/lib/features/assets/assetSearchSelection.test.ts",
            "src/lib/features/assets/providerInputTypes.test.ts",
            "src/lib/features/assets/providerAttribution.test.ts",
            "src/lib/features/assets/assetSearchSections.test.ts",
            "src/lib/features/assets/assetSearchReport.test.ts",
            "src/lib/features/assets/assetDataSaveSummary.test.ts",
            "src/lib/features/assets/assetMetadataComparison.test.ts",
            "src/lib/features/assets/assetFormState.test.ts",
            "src/lib/features/assets/assetModalSave.test.ts",
            "src/lib/features/assets/scheduleSerialization.test.ts",
            "src/lib/features/assets/scheduleOps.test.ts",
            "src/lib/features/assets/assetBrowse.test.ts",
            "src/lib/features/assets/assetEditData.test.ts",
            "src/lib/features/assets/detail/assetDetailPriceQuery.test.ts",
            "src/lib/features/fx/fxDetailConvertQuery.test.ts",
            "src/lib/features/assets/detail/assetDetailChartPoints.test.ts",
            "src/lib/features/assets/detail/assetDetailFxPair.test.ts",
            "src/lib/features/assets/detail/assetDetailFxRequirements.test.ts",
            "src/lib/features/assets/detail/assetDetailLive.svelte.test.ts",
            "src/lib/components/table/dataTableLogic.test.ts",
            "src/lib/components/table/filters/rangeControls.test.ts",
            "src/lib/components/table/selectionActions.test.ts",
            "src/lib/features/transactions/resolveFormItems.test.ts",
            "src/lib/features/transactions/events/eventSaveError.test.ts",
            "src/lib/utils/files/imageCrop.test.ts",
            "src/lib/features/files/pdfPreviewState.test.ts",
            "src/lib/features/files/pdfViewerAssets.test.ts",
            "src/lib/utils/files/pdfFontHashes.test.ts",
            "src/lib/features/fx/fxConversionHelper.test.ts",
            "src/lib/utils/currency/currencyFlag.svelte.test.ts",
            "src/lib/utils/currency/currencyLateList.svelte.test.ts",
            "src/lib/utils/currency/currencyFormat.test.ts",
            "src/lib/utils/currency/messageFigures.test.ts",
            "src/lib/utils/currency/currencyGraph.test.ts",
            "src/lib/utils/currency/currencyGraph.scale.test.ts",
            "src/lib/utils/currency/currencyGraph.depth.test.ts",
            "src/lib/utils/__tests__/katexLoader.test.ts",
            "src/lib/utils/privacy/maskable.test.ts",
            "src/lib/utils/privacy/moneyRenderSites.test.ts",
            "src/routes/documentTitle.guard.test.ts",
            "src/htmlInterpolation.gate.test.ts",
            "src/htmlSink.gate.test.ts",
            "src/clipboardSink.gate.test.ts",
            # The service worker: which openings of a page show «Server Unreachable»; and that page: how it comes back by itself.
            "src/serviceWorker.test.ts",
            "src/offlinePage.test.ts",
            "src/themeColorMeta.gate.test.ts",
            "src/themeComponentTokens.gate.test.ts",
            "src/themeModeReads.gate.test.ts",
            "src/echartsImport.gate.test.ts",
            "src/i18nLiteralKeys.gate.test.ts",
            "src/themeRoles.gate.test.ts",
            "src/themeTokens.gate.test.ts",
            "src/instanceProfile.gate.test.ts",
            # A text drawn on a chart names its colour and its font; a legend, ECharts' own labels and an axis pointer theirs.
            "src/drawnChartText.gate.test.ts",
            "src/lucideVersions.gate.test.ts",
            "src/routes/rootLayoutAwaitingRestore.gate.test.ts",
            "src/signalRendering.gate.test.ts",
            "src/lib/components/ui/docsLinkCoverage.gate.test.ts",
            "src/lib/components/table/rowMenuCoverage.gate.test.ts",
            "src/button.gate.test.ts",
            "src/changelogImports.gate.test.ts",
            "src/caseOnlyNames.gate.test.ts",
            "src/consoleErrors.gate.test.ts",
            "src/coverageDataAsJson.test.ts",
            "src/jsCoverageReport.test.ts",
            "src/vitestLucideIcons.test.ts",
            "src/lib/components/ui/button/buttonClasses.test.ts",
            "src/lib/components/ui/contextMenuPlacement.test.ts",
            "src/lib/api/openapiDescriptions.test.ts",
            "src/lib/api/openapiDiscriminators.test.ts",
            "src/lib/api/clientDescriptions.test.ts",
            "src/lib/theme/colorAlpha.test.ts",
            "src/lib/theme/toneClasses.test.ts",
            "src/lib/theme/chartTheme.test.ts",
            "src/lib/theme/chartTheme.timeline.test.ts",
            "src/lib/theme/themeMode.test.ts",
            "src/lib/theme/chartCategories.test.ts",
            "src/lib/theme/chartShades.test.ts",
            "src/lib/theme/chartColorScales.test.ts",
            "src/lib/theme/colourContexts.test.ts",
            "src/lib/theme/reviewWorkbench.test.ts",
            "src/lib/theme/contrast.test.ts",
            "src/lib/theme/roleColors.test.ts",
            "src/lib/theme/drawnColors.test.ts",
            "src/lib/theme/missingHatch.test.ts",
            "src/lib/theme/expectedTint.test.ts",
            "src/lib/theme/roleColors.dom.test.ts",
            "src/lib/theme/seriesRoles.test.ts",
            "src/lib/theme/seriesRoles.reactive.svelte.test.ts",
            "src/lib/features/brokers/lots/lotChartShared.test.ts",
            "src/lib/features/brokers/lots/lotChartResolution.test.ts",
            "src/lib/features/brokers/lots/lotIncomeMarkers.test.ts",
            "src/lib/features/brokers/lots/lotIncomeMarkers.uniform.test.ts",
            "src/lib/features/brokers/lots/lotChartShared.scopeBoundary.test.ts",
            "src/lib/features/brokers/lots/lotWacPriceChartHelpers.test.ts",
            "src/lib/features/brokers/lots/lotWacTooltips.test.ts",
            "src/lib/features/brokers/lots/lotWacChartData.test.ts",
            "src/lib/features/brokers/lots/lotReturnPercent.test.ts",
            "src/lib/features/brokers/lots/lotComparisonChartHelpers.test.ts",
            "src/lib/features/brokers/lots/lotBadges.test.ts",
            "src/lib/features/brokers/lots/lotSelectionReturn.test.ts",
            "src/lib/features/brokers/lots/lotComparisonTooltips.test.ts",
            "src/lib/features/brokers/lots/lotComparisonSeries.test.ts",
            "src/lib/features/brokers/lots/lotWacBubbles.test.ts",
            "src/lib/features/dashboard/positionsSeries.test.ts",
            "src/lib/features/dashboard/positionsSeriesController.test.ts",
            "src/lib/features/dashboard/dateRangeController.test.ts",
            "src/lib/features/dashboard/rollingPeriod.test.ts",
            "src/lib/stores/dateRangeStore.test.ts",
            "src/lib/utils/dayWatch.test.ts",
            "src/lib/features/dashboard/staleFxIssue.test.ts",
            "src/lib/features/dashboard/closedPositions.test.ts",
            "src/lib/features/dashboard/positionsRolling.test.ts",
            "src/lib/features/portfolio-view/portfolioDataScope.test.ts",
            "src/lib/features/portfolio-view/portfolioData.test.ts",
            # A portfolio report that cannot be loaded is said on screen, on both pages that show it.
            "src/lib/features/portfolio-view/PortfolioView.reportFailed.test.ts",
            "src/lib/features/portfolio-view/PortfolioOverviewTab.test.ts",
            "src/lib/features/portfolio-view/PortfolioRiskTab.test.ts",
            "src/lib/features/portfolio-view/portfolioTransactions.test.ts",
            "src/lib/features/portfolio-view/portfolioTransactionsCache.test.ts",
            "src/lib/features/portfolio-view/portfolioOperations.svelte.test.ts",
            "src/lib/features/portfolio-view/portfolioBannerActions.test.ts",
            "src/lib/features/portfolio-view/portfolioScopeProfile.test.ts",
            "src/lib/features/portfolio-view/PortfolioToolbar.test.ts",
            "src/lib/features/portfolio-view/BrokerFilterSelect.test.ts",
            "src/lib/features/portfolio-view/transactionsWriter.svelte.test.ts",
            "src/lib/features/brokers/lots/lotGanttChartHelpers.test.ts",
            "src/lib/features/brokers/lots/lotStateVisual.test.ts",
            "src/lib/features/brokers/lots/unifiedLotsTableHelpers.test.ts",
            "src/lib/features/brokers/lots/rewardLotGroups.test.ts",
            "src/lib/features/brokers/lots/lotCustodyModalHelpers.test.ts",
            "src/lib/features/brokers/lots/lotCustodyModalHelpers.closureValueLabel.test.ts",
            "src/lib/features/brokers/lots/lotsAnalysisHelpers.test.ts",
            "src/lib/features/brokers/lots/lotStepRows.test.ts",
            "src/lib/features/brokers/lots/lotDataQualityHelpers.test.ts",
            "src/lib/stores/chartSettingsStore.test.ts",
            "src/lib/stores/chartSettingsStoreSsr.test.ts",
            "src/lib/stores/chartSettingsStore.migration.test.ts",
            "src/lib/stores/reference/assetStore.test.ts",
            "src/lib/stores/reference/assetStore.held.test.ts",
            "src/lib/stores/reference/assetStore.cache.test.ts",
            "src/lib/stores/reference/brokerStore.test.ts",
            "src/lib/stores/reference/brokerStoreIconHydration.test.ts",
            "src/lib/stores/reference/sectorStore.test.ts",
            "src/lib/stores/reference/currencyStore.suggest.test.ts",
            "src/lib/features/changelog/changelog.test.ts",
            "src/lib/features/changelog/changelog.reactivity.test.ts",
            "src/lib/features/changelog/whatsNew.test.ts",
            "src/lib/features/changelog/whatsNewStore.test.ts",
            "src/lib/features/update-check/updateCheck.test.ts",
            "src/lib/features/update-check/updateCheck.managed.test.ts",
            "src/lib/features/support/donations.test.ts",
            "src/lib/features/onboarding/guideAnchors.test.ts",
            "src/lib/features/onboarding/onboardingTourSurfaces.test.ts",
            "src/lib/features/onboarding/guideCopy.test.ts",
            "src/lib/features/onboarding/onboardingGuideCatalog.contract.test.ts",
            "src/lib/features/tools/client.test.ts",
            "src/lib/features/tools/computeStream.test.ts",
            "src/lib/features/tools/registry.test.ts",
            "src/lib/utils/core/exactDecimal.test.ts",
            "src/lib/features/brokers/profile/brokerOperatingProfile.test.ts",
            "src/lib/features/tools/pac-allocator/planner/brokerProfileAdapter.test.ts",
            "src/lib/features/tools/pac-allocator/planner/brokerProfileSave.test.ts",
            "src/lib/features/tools/pac-allocator/planner/profile.test.ts",
            "src/lib/features/tools/pac-allocator/planner/plannerSurface.gate.test.ts",
            "src/lib/features/tools/pac-allocator/planner/plannerProfileUse.gate.test.ts",
            "src/lib/features/tools/pac-allocator/planner/profileFlow.test.ts",
            "src/lib/features/tools/pac-allocator/planner/run.test.ts",
            "src/lib/features/tools/pac-allocator/planner/format.test.ts",
            "src/lib/features/tools/pac-allocator/planner/modeText.test.ts",
            "src/lib/features/tools/pac-allocator/planner/categoryLabels.test.ts",
            "src/lib/features/tools/pac-allocator/planner/result/exposureBarColours.test.ts",
            "src/lib/features/tools/pac-allocator/planner/pluralCountSites.test.ts",
            "src/lib/features/tools/pac-allocator/planner/source.test.ts",
            "src/lib/i18n/catalogIcuLocale.test.ts",
            "src/lib/i18n/importWizardAssetsCount.test.ts",
            "src/lib/i18n/ownerEmailChangeChecks.test.ts",
            "src/lib/i18n/rebalancerResultTranslations.test.ts",
            "src/lib/i18n/instanceKeyChecks.test.ts",
            "src/lib/i18n/transactionsEntryModeKeys.test.ts",
            "src/lib/i18n/transactionsWacPreviewEffectKeys.test.ts",
            "src/lib/i18n/csvImportStatusKeys.test.ts",
            "src/lib/i18n/brimDateUnreadableKeys.test.ts",
            "src/lib/i18n/brimDanskeNoticeKeys.test.ts",
            "src/lib/features/transactions/brimMaskedAmountNotices.test.ts",
            "src/lib/i18n/frameKeys.test.ts",
            "src/lib/features/support/supportLinks.test.ts",
            "src/lib/features/settings/settingsTabs.test.ts",
            "src/lib/features/settings/security/securityChecksApi.test.ts",
            "src/lib/features/settings/security/securityFindings.test.ts",
            "src/lib/features/settings/security/securityChecks.test.ts",
            "src/lib/features/settings/registrationMode.test.ts",
            "src/lib/features/settings/passwordLoginMode.test.ts",
            "src/lib/features/settings/ssoAccount.test.ts",
            "src/lib/features/settings/users/accountDoor.test.ts",
            "src/lib/features/plugin-settings/pluginSettingsForm.test.ts",
            "src/lib/features/plugin-settings/pluginSettingsApi.test.ts",
            "src/lib/features/plugin-settings/pluginSettingsApi.callLimits.test.ts",
            "src/lib/features/plugin-settings/notConfigured.test.ts",
            "src/lib/features/plugin-settings/callUsage.test.ts",
            "src/lib/features/settings/users/linkShare.test.ts",
            "src/lib/features/settings/users/addressProbe.test.ts",
            "src/lib/features/security/cspNotice.test.ts",
            "src/cspEarlyListener.gate.test.ts",
            "src/noInlineEventHandlers.gate.test.ts",
            "src/lib/features/settings/users/accountErrors.test.ts",
            "src/lib/features/instance/instanceConfig.test.ts",
            "src/lib/features/instance/checkGuides.test.ts",
            "src/lib/features/instance/checkSupportReport.test.ts",
            "src/lib/features/support/supportChannel.test.ts",
            "src/lib/features/instance/profile.test.ts",
            "src/lib/features/instance/instanceNotices.test.ts",
            "src/lib/features/auth/authFlash.test.ts",
            "src/lib/features/auth/linkToken.test.ts",
            "src/lib/features/auth/registrationErrors.test.ts",
            "src/lib/features/auth/oidcErrors.test.ts",
            "src/lib/features/auth/passwordRules.test.ts",
            "src/lib/features/auth/emailCase.test.ts",
            "src/lib/features/auth/localHost.test.ts",
            "src/lib/features/auth/openRegistrationNotice.test.ts",
            "src/lib/features/instance/instanceBlock.test.ts",
            "src/lib/features/instance/instanceBlockState.test.ts",
            "src/lib/features/instance/userLimit.test.ts",
            "src/lib/api/zodios-client.test.ts",
            "src/lib/api/apiErrorConsole.test.ts",
            "src/lib/api/requestIdMessage.test.ts",
            "src/lib/api/apiClientRuneFree.gate.test.ts",
            "src/lib/api/backupDownload.test.ts",
            "src/lib/features/live-updates/activityTracker.test.ts",
            "src/lib/features/live-updates/activePolling.test.ts",
            "src/lib/services/livePriceService.test.ts",
            "src/lib/features/price-refresh/priceRefresh.test.ts",
            "src/lib/features/price-refresh/onPricesCaughtUp.test.ts",
            "src/lib/features/email/emailText.test.ts",
            "src/lib/features/email/emailApi.test.ts",
            "src/lib/features/email/emailLinks.test.ts",
            "src/lib/features/email/publicUrlExample.test.ts",
            "src/lib/docs/tableCodeWrap.test.ts",
            "src/lib/docs/cloudOffer.test.ts",
            "src/lib/features/email/verificationApi.test.ts",
            "src/lib/features/email/sendLinkApi.test.ts",
            "src/lib/features/email/forgotPasswordApi.test.ts",
            "src/lib/stores/app/auth.verification.test.ts",
            "src/lib/features/auth/registrationErrors.verification.test.ts",
            "src/lib/features/backup/backupApi.test.ts",
            "src/lib/features/backup/backupApi.listAndCleanup.test.ts",
            "src/lib/features/backup/backupApi.storage.test.ts",
            "src/lib/features/files/storageBarModel.test.ts",
            "src/lib/features/files/storageI18n.test.ts",
            "src/lib/features/files/imageEdit.test.ts",
            "src/lib/features/files/brimAssignments.test.ts",
            "src/lib/features/backup/backupListI18n.test.ts",
            "src/lib/features/backup/backupJob.test.ts",
            "src/lib/features/backup/restoreFlow.test.ts",
            "src/lib/features/backup/restoreI18n.test.ts",
            "src/lib/features/backup/restoreText.nonIso.test.ts",
            "src/lib/features/backup/restoreText.usersOverLimit.test.ts",
            "src/lib/features/backup/restoreText.backupsToAllow.test.ts",
            "src/lib/features/signals/__tests__/registry.test.ts",
            "src/lib/features/signals/__tests__/signalColour.svelte.test.ts",
            "src/lib/features/signals/__tests__/syntheticSignals.test.ts",
            "src/lib/features/signals/__tests__/syntheticSignals.languageSwitch.test.ts",
            "src/lib/features/signals/__tests__/comparisonSignals.test.ts",
            "src/lib/features/signals/__tests__/comparisonSignalPages.test.ts",
            "src/lib/features/signals/__tests__/measureSignal.test.ts",
            "src/lib/features/signals/__tests__/signalProblemSeverity.test.ts",
            "src/lib/features/signals/__tests__/catalogPartitions.test.ts",
            "src/lib/features/signals/__tests__/backendRendererSegments.test.ts",
            "src/lib/features/portfolio-view/scopeReloadDebounce.test.ts",
            "src/lib/stores/app/uiPreferences.test.ts",
            *(["-t", "|".join(test_names)] if test_names else []),
        ],
        cwd="frontend",
        capture_output=not verbose,
        env=vitest_env("front-utility"),
    )
    if result.returncode == 0:
        print_success("Core store Vitest unit tests - PASSED")
        return True

    print_error(f"Core store Vitest unit tests - FAILED (exit code: {result.returncode})")
    if not verbose:
        print(result.stdout.decode() if result.stdout else "")
        print(result.stderr.decode() if result.stderr else "")
    return False


def front_component_unit(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run Svelte component unit tests (Vitest + jsdom).

    Kept separate from ``core-unit`` on purpose. These mount real ``.svelte``
    components in a simulated DOM, so they need the jsdom environment and the
    testing-library harness, and they cover a surface — the UI primitives — that
    E2E reaches only incidentally, if at all. Splitting them also means the two
    families can be run, timed and parallelised independently.

    Supplied ``test_names`` are Vitest name-pattern regexes, combined with OR.
    With no names, the entire registered file catalog runs unchanged.
    """
    print(f"\n{Colors.BLUE}Running: Svelte component unit tests (jsdom){Colors.NC}")
    if test_names:
        print(f"{Colors.YELLOW}Filter: {' | '.join(test_names)}{Colors.NC}")
    result = subprocess.run(
        [
            "npx",
            "vitest",
            "run",
            "src/lib/components/ui/date/CalendarMonth.test.ts",
            "src/lib/components/ui/date/SingleDatePicker.test.ts",
            "src/lib/components/ui/date/DateRangePicker.test.ts",
            "src/lib/components/ui/date/datePopoverPlacement.test.ts",
            "src/lib/components/ui/date/calendarMonthList.test.ts",
            "src/lib/components/ui/date/datePresets.test.ts",
            "src/lib/components/ui/date/timeBarPosition.test.ts",
            "src/lib/components/ui/date/TimeBar.test.ts",
            "src/lib/components/ui/input/ExactDecimalInput.test.ts",
            "src/lib/components/ui/input/ExactQuantityInput.test.ts",
            "src/lib/components/ui/input/TagInput.test.ts",
            "src/lib/components/ui/input/PasswordInput.test.ts",
            "src/lib/components/ui/input/passwordFields.gate.test.ts",
            "src/lib/components/ui/input/PasswordStrength.test.ts",
            "src/lib/components/ui/input/Switch.test.ts",
            "src/lib/components/ui/display/LinkBadge.test.ts",
            "src/lib/components/ui/display/EmailContact.test.ts",
            "src/lib/features/allocation/allocationFilters.test.ts",
            "src/lib/features/allocation/allocationQuery.test.ts",
            "src/lib/features/allocation/allocationController.test.ts",
            "src/lib/features/allocation/allocationCache.test.ts",
            "src/lib/features/allocation/AllocationBaseTiles.test.ts",
            "src/lib/features/allocation/AllocationFilterPanel.test.ts",
            "src/lib/features/allocation/AllocationChips.test.ts",
            "src/lib/features/allocation/allocationView.test.ts",
            "src/lib/features/allocation/AllocationTable.test.ts",
            "src/lib/features/allocation/AllocationDimensionSelect.test.ts",
            "src/lib/features/allocation/AllocationResults.test.ts",
            "src/lib/features/allocation/AllocationMatrix.test.ts",
            "src/lib/components/charts/GeographyMap.test.ts",
            "src/lib/features/portfolio-view/PortfolioAllocationTab.test.ts",
            "src/lib/components/ui/select/FilterButton.test.ts",
            "src/lib/components/ui/select/SimpleSelect.test.ts",
            "src/lib/components/ui/select/SimpleSelect.portal.test.ts",
            "src/lib/components/ui/select/SearchSelect.test.ts",
            "src/lib/components/ui/select/SearchSelect.reopen.test.ts",
            "src/lib/components/ui/select/CurrencySearchSelect.test.ts",
            "src/lib/components/ui/select/CurrencySearchSelect.nonIso.test.ts",
            "src/lib/components/ui/select/FxProviderSelect.test.ts",
            "src/lib/components/ui/select/TreeSelect.test.ts",
            "src/lib/components/ui/select/CheckMenu.test.ts",
            "src/lib/components/ui/select/AssetTypeSelect.test.ts",
            "src/lib/components/ui/select/AssetPickerPanel.test.ts",
            "src/lib/components/ui/select/AssetPickerPanel.rows.test.ts",
            "src/lib/components/ui/select/AssetPickerPanel.suggested.test.ts",
            "src/lib/components/ui/select/dropdownPlacement.test.ts",
            "src/lib/components/ui/select/selectPlacement.test.ts",
            "src/lib/features/signals/components/SignalAssetParamControl.test.ts",
            "src/lib/features/signals/components/SignalParamControl.test.ts",
            "src/lib/components/ui/ViewModeToggle.test.ts",
            "src/lib/components/ui/data-editor/DataEditor.test.ts",
            "src/lib/components/ui/data-editor/DataEditor.numbers.test.ts",
            "src/lib/components/ui/data-editor/DataExportModal.test.ts",
            "src/lib/components/ui/data-editor/myDataImport.test.ts",
            "src/lib/components/ui/data-editor/ErasableNumberCell.test.ts",
            "src/lib/components/ui/media/AssetPickerModal.test.ts",
            "src/lib/components/ui/media/ImageEditModal.test.ts",
            "src/lib/components/ui/media/ImageCropper.test.ts",
            "src/lib/components/ui/modals/SyncModalBase.test.ts",
            "src/lib/components/ui/modals/ModalBase.test.ts",
            "src/lib/components/ui/modals/ModalBase.escapeLayers.test.ts",
            "src/lib/components/ui/modals/SyncResultRow.test.ts",
            "src/lib/components/ui/media/FileEditModal.test.ts",
            "src/lib/components/ui/media/FileUploader.test.ts",
            "src/lib/components/ui/media/LazyImage.test.ts",
            "src/lib/components/ui/media/FallbackImage.test.ts",
            "src/lib/utils/icons/genericIcon.test.ts",
            "src/lib/components/ui/modals/PageSyncModal.test.ts",
            "src/lib/components/ui/feedback/ToastContainer.test.ts",
            "src/lib/components/ui/feedback/Tooltip.test.ts",
            "src/lib/components/ui/feedback/Tooltip.placement.test.ts",
            "src/lib/components/ui/feedback/describedBy.test.ts",
            "src/lib/components/ui/feedback/ExplainLabel.test.ts",
            "src/lib/components/ui/feedback/InfoBanner.test.ts",
            "src/lib/components/ui/feedback/ProgressBar.test.ts",
            "src/lib/components/ui/feedback/DataQualityIssueActions.test.ts",
            "src/lib/components/ui/button/Button.test.ts",
            "src/lib/components/ui/button/CloseButton.test.ts",
            "src/lib/components/ui/DocsLink.test.ts",
            "src/lib/components/ui/OrderableList.test.ts",
            "src/__tests__/disabledMatchers.test.ts",
            "src/__tests__/noNetwork.test.ts",
            "src/lib/components/ui/ContextMenu.test.ts",
            "src/lib/components/ui/ContextMenu.placement.test.ts",
            "src/lib/components/ui/feedback/DataQualityBanner.nonIso.test.ts",
            "src/lib/components/ui/feedback/DataQualityBanner.tone.test.ts",
            "src/lib/components/ui/feedback/DataQualityBanner.layout.test.ts",
            "src/lib/components/ui/tabs/TabBar.test.ts",
            "src/lib/components/layout/PageBackButton.test.ts",
            "src/lib/components/table/DataTableColumnFilter.test.ts",
            "src/lib/components/table/tablePopoverPlacement.test.ts",
            "src/lib/components/table/DataTable.test.ts",
            "src/lib/components/table/DataTable.dateAmountCells.test.ts",
            "src/lib/components/table/DataTable.sizeCells.test.ts",
            "src/lib/components/table/DataTableToolbar.test.ts",
            "src/lib/components/table/DataTable.rowOrder.test.ts",
            "src/lib/components/table/DataTable.rowDetail.test.ts",
            "src/lib/components/table/DataTable.navigate.test.ts",
            "src/lib/components/table/DataTable.focusableRows.test.ts",
            "src/lib/components/table/DataTable.opensPage.test.ts",
            "src/lib/components/table/DataTable.rowDeleted.test.ts",
            "src/lib/components/table/DataTable.rowInPeriod.test.ts",
            "src/lib/components/table/DataTable.cellRules.test.ts",
            "src/lib/components/table/DataTablePagination.test.ts",
            "src/lib/components/table/DataTable.selectionPanel.test.ts",
            "src/lib/components/table/DataTable.touchControls.test.ts",
            "src/lib/components/table/DataTable.rowCopy.test.ts",
            "src/lib/components/table/DataTable.rowMenu.test.ts",
            "src/lib/components/table/DataTable.copyRows.test.ts",
            "src/lib/components/table/DataTable.alignDecimals.test.ts",
            "src/lib/components/table/DataTable.tween.test.ts",
            "src/lib/components/table/TweenedCell.test.ts",
            "src/lib/components/table/DataTable.headerAction.test.ts",
            "src/lib/components/table/DataTable.surface.test.ts",
            "src/lib/features/portfolio-view/PortfolioTransactionsBar.test.ts",
            "src/lib/features/portfolio-view/PortfolioTransactionsTab.test.ts",
            "src/lib/components/table/rowTouch.test.ts",
            "src/lib/components/table/rowCopyText.test.ts",
            "src/lib/components/table/selectionDock.test.ts",
            "src/lib/features/assets/ScheduledInvestmentEditor.test.ts",
            "src/lib/features/assets/BoundaryDateModal.test.ts",
            "src/lib/features/assets/ScheduledInvestmentEditor.decimals.test.ts",
            "src/lib/features/assets/ScheduledInvestmentEditor.periods.test.ts",
            "src/lib/features/assets/AssetModal.test.ts",
            "src/lib/features/assets/AssetModal.providerLifecycle.test.ts",
            "src/lib/features/assets/providerImpact.test.ts",
            "src/lib/features/assets/AssetSearchAutocomplete.test.ts",
            "src/lib/features/assets/AssetCurrencyChangeModal.test.ts",
            "src/lib/features/assets/AssetModal.currencyChange.test.ts",
            "src/lib/features/assets/bulk/AssetBulkEditModal.test.ts",
            "src/lib/features/assets/bulk/AssetBulkEditModal.verify.test.ts",
            "src/lib/features/assets/bulk/AssetBulkEditModal.summary.test.ts",
            "src/lib/features/transactions/EventReconciliationModal.test.ts",
            "src/lib/features/assets/AssetDataEditorSection.test.ts",
            "src/lib/features/assets/ProviderComparisonModal.test.ts",
            "src/lib/features/assets/IdentifierPrimaryChooser.test.ts",
            "src/lib/features/assets/profile/ProfileEditModal.test.ts",
            "src/lib/features/assets/profile/ProfileKeyFigureCard.test.ts",
            "src/lib/features/assets/profile/ProfileDetails.test.ts",
            "src/lib/features/assets/profile/ProfileClassification.test.ts",
            "src/lib/features/assets/profile/ProfileChangesTable.test.ts",
            "src/lib/features/assets/profile/ProfileCoupons.test.ts",
            "src/lib/features/coupon-calendar/CouponCalendar.test.ts",
            "src/lib/features/coupon-calendar/CouponMonthBars.test.ts",
            "src/lib/features/coupon-calendar/CouponHeader.test.ts",
            "src/lib/features/coupon-calendar/PortfolioCouponsCard.test.ts",
            "src/lib/features/portfolio-view/PortfolioOverviewTab.coupons.test.ts",
            "src/lib/features/assets/profile/ProfileMapBars.test.ts",
            "src/lib/features/assets/profile/ProfileChangesPanel.test.ts",
            "src/lib/features/assets/profile/ProfileHistoryModal.test.ts",
            "src/lib/features/assets/profile/ProfileWhoLegend.test.ts",
            "src/lib/features/assets/profile/profileAutoAsk.test.ts",
            "src/lib/features/assets/profile/AssetModalProfileRow.test.ts",
            "src/lib/features/assets/enrichers/AssetEnrichersModal.test.ts",
            "src/lib/features/assets/enrichers/EnricherOnlineSearch.test.ts",
            "src/lib/features/assets/enrichers/AssetEnricherSources.test.ts",
            "src/lib/features/assets/enrichers/EnricherParamsForm.test.ts",
            "src/lib/features/assets/enrichers/enricherRecognition.test.ts",
            "src/lib/features/assets/AssetModal.enrichers.test.ts",
            "src/lib/features/assets/AssetModal.profile.test.ts",
            "src/lib/components/ui/input/DistributionEditor.askLabel.test.ts",
            "src/lib/components/ui/input/DistributionEditor.selection.test.ts",
            "src/lib/features/assets/AssetModalIdentifiers.test.ts",
            "src/lib/features/assets/AssetModalImportNotices.test.ts",
            "src/lib/features/assets/CellDateRange.test.ts",
            "src/lib/features/assets/CellDateRange.placement.test.ts",
            "src/lib/features/assets/ProviderAssignmentSection.test.ts",
            "src/lib/features/assets/providerProbeState.test.ts",
            "src/lib/features/assets/AssetSyncModal.test.ts",
            "src/lib/features/assets/AssetBrowseNav.test.ts",
            "src/lib/features/assets/detail/AssetDetailHeader.test.ts",
            "src/lib/features/detail-chart/DetailSignalsPanel.test.ts",
            "src/lib/features/detail-chart/DetailMeasuresSection.test.ts",
            "src/lib/features/assets/detail/AssetProfileTab.test.ts",
            "src/lib/features/assets/detail/AssetDetailToolbarActions.test.ts",
            "src/lib/features/assets/detail/AssetProfileEditor.test.ts",
            "src/lib/features/assets/detail/AssetChartModeToggle.test.ts",
            "src/lib/features/assets/detail/AssetCalendarWindowControls.test.ts",
            "src/lib/features/assets/detail/AssetCalendarControls.idPrefix.test.ts",
            "src/lib/features/fx/FxSyncModal.test.ts",
            "src/lib/features/fx/FxMissingRate.test.ts",
            "src/lib/features/fx/FxPriceSummary.test.ts",
            "src/lib/features/fx/FxCard.test.ts",
            "src/lib/features/fx/fxSyncGuard.test.ts",
            "src/lib/features/fx/FxImpliedRateBadge.test.ts",
            "src/lib/features/fx/FxCard.primaryView.test.ts",
            "src/lib/components/charts/PriceChartCompact.test.ts",
            "src/lib/features/fx/FxTable.test.ts",
            "src/lib/features/fx/FxPairAddModal.test.ts",
            "src/lib/features/fx/FxDataEditorSection.import.test.ts",
            "src/lib/features/files/FilePreviewModal.test.ts",
            "src/lib/features/files/filePreview.test.ts",
            "src/lib/features/files/FilesTable.test.ts",
            "src/lib/features/files/FilesTable.brokerColor.test.ts",
            "src/lib/components/ui/select/ImportPluginSelect.test.ts",
            "src/lib/features/files/FileGrid.test.ts",
            "src/lib/features/files/filesPageUpload.test.ts",
            "src/lib/features/transactions/import/ImportWizardModal.test.ts",
            "src/lib/features/transactions/import/TransactionCompareModal.test.ts",
            "src/lib/features/transactions/form/TransactionFormModal.test.ts",
            # DF-8i: the «new event» window opened from the form gets no cash amount as a split ratio.
            "src/lib/features/transactions/form/TxFormSideModals.eventSuggestion.test.ts",
            "src/lib/features/transactions/form/TransactionFormModal.fxSync.test.ts",
            "src/lib/features/transactions/form/TransactionFormModal.checks.test.ts",
            "src/lib/features/transactions/form/TransactionFormModal.entryMode.test.ts",
            "src/lib/features/transactions/form/TransactionFormModal.preFloor.test.ts",
            "src/lib/features/transactions/form/TransactionFormModal.charges.test.ts",
            "src/lib/features/transactions/form/TransactionFormModal.parent.test.ts",
            "src/lib/features/transactions/form/TransactionFormModal.link.test.ts",
            "src/lib/features/transactions/form/TransactionFormModal.applyAndOpen.test.ts",
            "src/lib/features/transactions/form/TransactionFormModal.savedLinks.test.ts",
            "src/lib/features/transactions/form/TransactionFormModal.bulkContext.test.ts",
            "src/lib/features/transactions/form/TransactionFormModal.roleBreak.test.ts",
            "src/lib/features/transactions/form/TransactionFormModal.reward.test.ts",
            "src/lib/features/transactions/form/TransactionFormModal.groupSync.test.ts",
            "src/lib/features/transactions/form/TransactionFormModal.viewTypes.test.ts",
            "src/lib/features/transactions/bulk/TransactionPickerModal.test.ts",
            "src/lib/features/transactions/bulk/TransactionBulkModal.test.ts",
            "src/lib/features/transactions/TransactionsTable.privacy.test.ts",
            "src/lib/features/transactions/TransactionsTable.actions.test.ts",
            "src/lib/features/transactions/TransactionsTable.unitPrice.test.ts",
            "src/lib/features/transactions/TransactionsTable.charges.test.ts",
            "src/lib/features/transactions/TxChargesActionModal.test.ts",
            "src/lib/features/transactions/links/TxGroupTree.test.ts",
            "src/lib/features/transactions/links/TxChangeBlock.test.ts",
            "src/lib/features/transactions/wac/WacPreviewSection.test.ts",
            "src/lib/features/transactions/wac/missingPairDays.test.ts",
            "src/lib/features/transactions/wac/WacPreviewSection.unitToggle.test.ts",
            "src/lib/features/transactions/events/EventExistsPanel.test.ts",
            "src/lib/features/transactions/events/EventCreateMiniModal.test.ts",
            "src/lib/features/transactions/events/EventCreateMiniModal.valueHelp.test.ts",
            "src/lib/features/transactions/events/eventValue.test.ts",
            "src/lib/features/transactions/form/TxFormSideModals.eventValue.test.ts",
            "src/lib/features/transactions/events/AssetEventPicker.dateRange.test.ts",
            "src/lib/features/transactions/events/AssetEventPicker.emoji.test.ts",
            "src/lib/features/transactions/events/AssetEventPicker.digits.test.ts",
            "src/lib/features/transactions/events/AssetEventPicker.placement.test.ts",
            "src/lib/features/transactions/events/AssetEventPicker.errors.test.ts",
            "src/lib/features/transactions/events/AssetEventPicker.days.test.ts",
            "src/lib/features/transactions/form/TxCashDerived.test.ts",
            "src/lib/features/transactions/form/CompactCashCell.test.ts",
            "src/lib/features/transactions/form/TxFormBanners.test.ts",
            "src/lib/components/ui/display/KpiMetricBar.test.ts",
            "src/lib/components/ui/display/LinkedStackedBar.test.ts",
            "src/lib/components/ui/display/FoldPanel.test.ts",
            "src/lib/components/ui/display/KpiDivergingFlowBar.test.ts",
            "src/lib/components/ui/display/RiskMetricCard.test.ts",
            "src/lib/components/ui/display/RiskCardGrid.test.ts",
            "src/lib/components/ui/display/CurrencyAmount.test.ts",
            "src/lib/components/ui/HeaderToggles.i18n.test.ts",
            "src/lib/features/signals/components/ChartSignalsSection.test.ts",
            "src/lib/features/signals/components/ChartSignalsSection.eventEmoji.test.ts",
            "src/lib/features/signals/components/ChartSettingsModal.test.ts",
            "src/lib/features/signals/components/SignalTreeSelect.test.ts",
            "src/lib/features/signals/components/MeasurePanel.test.ts",
            "src/lib/features/signals/components/SignalStyleEditor.test.ts",
            "src/lib/features/signals/components/SignalVisualLegend.test.ts",
            "src/lib/components/charts/PriceChartFull.test.ts",
            "src/lib/components/charts/LineChart.test.ts",
            "src/lib/components/charts/SemiDonutChart.test.ts",
            "src/lib/features/risk/AssetSetLossComparisonSection.test.ts",
            "src/lib/features/risk/AssetSetLossComparisonSection.fonts.test.ts",
            "src/lib/features/risk/AssetSetMoveComparisonSection.test.ts",
            "src/lib/features/risk/AssetSetMoveComparisonSection.fonts.test.ts",
            "src/lib/features/risk/AssetSetRiskReturnSection.test.ts",
            "src/lib/components/charts/ScatterChart.test.ts",
            "src/lib/components/charts/echartHost.test.ts",
            "src/lib/components/charts/echartsTooltipPin.test.ts",
            "src/lib/components/charts/tooltipPinCharts.gate.test.ts",
            "src/lib/components/charts/TimelineLanesChart.test.ts",
            "src/lib/features/risk/AssetSetReplaySection.test.ts",
            "src/lib/features/risk/AssetSetComparisonLevels.test.ts",
            "src/lib/features/risk/AssetSetCorrelationSection.test.ts",
            "src/lib/features/risk/CorrelationHeatmap.test.ts",
            "src/lib/features/risk/CorrelationHeatmap.orderings.test.ts",
            "src/lib/features/risk/levels/RiskLevelsPanel.asset.test.ts",
            "src/lib/features/risk/levels/RiskLevelsPanel.trajectory.test.ts",
            "src/lib/features/risk/levels/RiskLevelsPanel.questions.test.ts",
            "src/lib/features/risk/AssetRiskTab.test.ts",
            "src/lib/features/risk/AssetSetRiskPanel.eligibility.test.ts",
            "src/lib/features/risk/assetRiskTabRules.test.ts",
            "src/lib/features/risk/matrixMetadata.status.svelte.test.ts",
            "src/lib/features/risk/AssetChip.test.ts",
            "src/lib/features/auth/RegisterCard.test.ts",
            "src/lib/features/auth/RegisterCard.language.test.ts",
            "src/lib/features/auth/LoginCard.test.ts",
            "src/lib/features/auth/AuthCard.test.ts",
            "src/lib/features/auth/AuthPageFrame.test.ts",
            "src/lib/features/auth/AuthPageFrame.managed.test.ts",
            "src/lib/features/auth/AuthPageFrame.legal.test.ts",
            "src/lib/features/auth/LinkStatusCard.test.ts",
            "src/lib/features/auth/expiredSetupNotice.test.ts",
            "src/lib/features/auth/ResetPasswordCard.test.ts",
            "src/lib/features/auth/SetupCard.test.ts",
            "src/routes/page.authFlash.test.ts",
            "src/routes/page.provider.test.ts",
            "src/lib/stores/app/providerSession.test.ts",
            "src/routes/invite/page.test.ts",
            "src/routes/invite/page.provider.test.ts",
            "src/routes/reset-password/page.provider.test.ts",
            "src/routes/errorPage.test.ts",
            "src/routes/reset-password/page.test.ts",
            "src/routes/setup/page.test.ts",
            "src/routes/verify-email/page.test.ts",
            "src/routes/confirm-email-change/page.test.ts",
            "src/lib/components/ui/display/EmphasisText.test.ts",
            "src/lib/features/support/DonationPopupModal.test.ts",
            "src/lib/features/support/SupportActions.test.ts",
            "src/lib/features/support/SupportActions.managed.test.ts",
            "src/lib/features/legal/LegalNotice.test.ts",
            "src/lib/features/legal/LegalLinks.test.ts",
            "src/lib/features/support/SocialShareModal.test.ts",
            "src/lib/features/support/shareNavigation.test.ts",
            "src/lib/utils/clipboard.test.ts",
            "src/lib/utils/core/sanitizeHtml.test.ts",
            "src/lib/utils/icons/iconSvg.test.ts",
            "src/lib/utils/__tests__/inlineMath.reactive.svelte.test.ts",
            "src/lib/components/ui/button/pressable.katex.test.ts",
            "src/lib/features/brokers/BrokerModal.test.ts",
            "src/lib/features/brokers/BrokerSharingPanel.test.ts",
            "src/lib/components/table/ColumnVisibilityToggle.test.ts",
            "src/lib/components/charts/__tests__/staleDaysPlural.test.ts",
            "src/lib/features/brokers/BrokerCard.test.ts",
            "src/lib/features/brokers/BrokerImportFilesModal.test.ts",
            "src/lib/features/assets/AssetTable.test.ts",
            "src/lib/features/assets/AssetCard.test.ts",
            "src/lib/features/assets/AssetIcon.test.ts",
            "src/lib/features/assets/AssetPriceSummary.test.ts",
            "src/lib/features/assets/ProviderAttributionNote.test.ts",
            "src/lib/features/assets/AssetTable.privacy.test.ts",
            "src/lib/features/dashboard/KpiSection.test.ts",
            "src/lib/features/dashboard/assetActions.test.ts",
            "src/lib/features/dashboard/ExposureTable.test.ts",
            "src/lib/features/dashboard/YieldOnCostCell.test.ts",
            "src/lib/features/dashboard/ExposureTreemap.test.ts",
            "src/lib/features/dashboard/GrowthChart.tooltip.test.ts",
            # The controls over the plot are readable without a hover.
            "src/lib/features/dashboard/GrowthChartControls.test.ts",
            "src/lib/features/dashboard/GrowthChart.steps.test.ts",
            # The marks of the operations (CO-1), on the real ECharts: their list, the chart's own tooltip beside it, every redraw.
            "src/lib/features/dashboard/GrowthChart.operations.test.ts",
            "src/lib/features/dashboard/GrowthChart.candlesLoading.test.ts",
            "src/lib/features/dashboard/GrowthChart.daySnap.test.ts",
            "src/lib/features/dashboard/growthChartOption.test.ts",
            "src/lib/features/dashboard/growthChartOption.legend.test.ts",
            "src/lib/features/dashboard/growthCandleLadder.test.ts",
            "src/lib/features/dashboard/ContributionTable.test.ts",
            "src/lib/features/dashboard/PerformanceChart.test.ts",
            "src/lib/features/dashboard/performanceChartRows.test.ts",
            "src/lib/features/dashboard/performanceChartLabels.test.ts",
            "src/lib/features/dashboard/performanceChartMobileText.test.ts",
            "src/lib/features/dashboard/performanceChartTooltip.test.ts",
            "src/lib/features/dashboard/OtherPeriodEffectsTable.test.ts",
            "src/lib/features/dashboard/AllocationPanel.test.ts",
            "src/lib/features/dashboard/AllocationPanel.asset.test.ts",
            "src/lib/features/dashboard/PositionsReturnChart.test.ts",
            "src/lib/features/dashboard/PositionsReturnChart.steps.test.ts",
            "src/lib/features/brokers/lots/LotComparisonChart.steps.test.ts",
            "src/lib/features/brokers/lots/LotWacPriceChart.steps.test.ts",
            "src/lib/features/brokers/lots/LotWacPriceChart.quoteBase.test.ts",
            "src/lib/features/brokers/lots/LotGanttChart.quoteBase.test.ts",
            "src/lib/features/brokers/lots/LotGanttChart.privacy.test.ts",
            "src/lib/features/brokers/lots/LotGanttChart.tooltipPin.test.ts",
            "src/lib/features/brokers/lots/LotGanttChart.behaviour.test.ts",
            "src/lib/features/brokers/lots/LotWacPriceChart.behaviour.test.ts",
            "src/lib/features/brokers/lots/LotComparisonChart.behaviour.test.ts",
            "src/lib/features/brokers/lots/LotCustodyModal.behaviour.test.ts",
            "src/lib/features/dashboard/PositionsPanel.test.ts",
            "src/lib/components/table/DataTableHeaderTooltip.test.ts",
            "src/lib/features/transactions/import/FixFlaggedStep.test.ts",
            "src/lib/features/transactions/import/ReportSetCard.escape.test.ts",
            "src/lib/features/transactions/import/uploadFlow.test.ts",
            "src/lib/components/layout/ChangelogModal.test.ts",
            "src/lib/features/changelog/WhatsNewModal.test.ts",
            "src/lib/components/layout/ChangelogModal.managed.test.ts",
            "src/lib/components/layout/Header.test.ts",
            "src/lib/components/layout/Header.managed.test.ts",
            "src/lib/components/layout/HelpMenu.managed.test.ts",
            "src/lib/components/layout/Sidebar.legal.test.ts",
            "src/lib/components/layout/Sidebar.changelog.test.ts",
            "src/lib/components/layout/Sidebar.attention.test.ts",
            "src/lib/components/layout/Sidebar.names.test.ts",
            "src/lib/components/layout/Sidebar.scroll.test.ts",
            "src/lib/components/layout/ConnectionSecurityIndicator.test.ts",
            "src/lib/features/update-check/UpdateAvailableModal.test.ts",
            "src/lib/features/update-check/AskAdminModal.test.ts",
            "src/lib/features/settings/SettingControls.test.ts",
            "src/lib/features/settings/SettingsLayout.test.ts",
            "src/lib/features/settings/SettingsCategoryNav.test.ts",
            "src/lib/features/settings/PasswordChangeModal.test.ts",
            "src/lib/features/settings/SchedulerConfigModal.test.ts",
            "src/lib/features/settings/SchedulerLogModal.test.ts",
            "src/lib/features/settings/AccountDeletionDialog.test.ts",
            "src/lib/features/settings/tabs/PreferencesTab.test.ts",
            "src/lib/features/settings/tabs/ProfileTab.test.ts",
            "src/lib/features/settings/tabs/ProfileTab.sso.test.ts",
            "src/lib/features/settings/PendingEmailChangeBox.test.ts",
            "src/lib/features/settings/PersonalDataExport.test.ts",
            "src/lib/features/settings/ProtectedEmailModal.test.ts",
            "src/lib/features/settings/tabs/AboutTab.test.ts",
            "src/lib/features/settings/tabs/AboutTab.legal.test.ts",
            "src/lib/features/settings/tabs/GlobalSettingsTab.test.ts",
            "src/lib/features/settings/tabs/UsersTab.test.ts",
            "src/lib/features/settings/security/SecurityTab.test.ts",
            "src/lib/features/settings/users/LinkShare.component.test.ts",
            "src/lib/features/security/imageErrorFallback.test.ts",
            "src/lib/features/settings/users/InviteDialog.test.ts",
            "src/lib/features/settings/users/ResetLinkDialog.test.ts",
            "src/lib/features/email/EmailSettingsTab.test.ts",
            "src/lib/features/plugin-settings/PluginSettingsForm.component.test.ts",
            "src/lib/features/plugin-settings/PluginSettingsTab.test.ts",
            "src/lib/features/plugin-settings/PluginSettingsModal.test.ts",
            "src/lib/features/plugin-settings/PluginNotConfiguredModal.test.ts",
            "src/lib/features/plugin-settings/PluginCallUsage.component.test.ts",
            "src/lib/features/email/VerifyEmailCard.test.ts",
            "src/lib/features/email/VerificationNotice.test.ts",
            "src/lib/features/email/SendLinkByEmail.test.ts",
            "src/lib/features/email/ForgotPasswordEmailForm.test.ts",
            "src/lib/features/email/forgotCooldown.test.ts",
            "src/lib/features/email/linkShareRegistration.test.ts",
            "src/lib/features/auth/ForgotPasswordCard.email.test.ts",
            "src/lib/features/auth/ForgotPasswordCard.managed.test.ts",
            "src/lib/features/auth/LoginCard.verification.test.ts",
            "src/lib/features/auth/RegisterCard.verification.test.ts",
            "src/lib/features/settings/tabs/GlobalSettingsTab.verification.test.ts",
            "src/lib/features/settings/tabs/GlobalSettingsTab.passwordLogin.test.ts",
            "src/lib/features/settings/users/UserRow.verification.test.ts",
            "src/lib/features/settings/users/UserRow.pendingSetup.test.ts",
            "src/lib/features/settings/users/UserRow.pendingEmailChange.test.ts",
            "src/lib/features/settings/users/UserRow.avatar.test.ts",
            "src/lib/features/settings/users/UserRow.signIn.test.ts",
            "src/lib/features/settings/users/UserRow.selfHint.test.ts",
            "src/routes/(app)/settings/[...path]/page.tabs.test.ts",
            "src/routes/(app)/welcome/page.userDirectory.test.ts",
            "src/routes/(app)/welcome/page.returnTo.test.ts",
            "src/routes/(app)/welcome/page.logout.test.ts",
            "src/routes/(app)/files/page.errors.test.ts",
            "src/routes/(app)/fx/page.reloadFailure.test.ts",
            "src/routes/(app)/fx/page.creationSync.test.ts",
            "src/routes/(app)/fx/page.pairSwitch.test.ts",
            "src/routes/(app)/fx/page.ratesReloadFailure.test.ts",
            "src/lib/features/signals/__tests__/calendarReturnAnswers.test.ts",
            "src/routes/(app)/fx/page.calendarReturnAnswers.test.ts",
            "src/routes/(app)/assets/page.calendarReturnPairs.test.ts",
            "src/routes/(app)/assets/[id]/page.calendarReturnPairs.test.ts",
            "src/routes/(app)/transactions/page.transactionsList.test.ts",
            "src/lib/features/tools/ToolsHub.test.ts",
            "src/lib/features/tools/ToolHost.test.ts",
            "src/lib/features/tools/ToolDiagnosticsPanel.test.ts",
            "src/lib/features/tools/ToolAboutPanel.test.ts",
            "src/lib/features/tools/pac-allocator/planner/result/StateNotice.test.ts",
            "src/lib/features/tools/pac-allocator/planner/result/ResultCell.test.ts",
            "src/lib/features/tools/pac-allocator/planner/shared/moneyWrap.test.ts",
            "src/lib/features/tools/pac-allocator/planner/result/ExposureBars.test.ts",
            "src/lib/features/tools/pac-allocator/planner/result/ExposureSection.test.ts",
            "src/lib/features/tools/pac-allocator/planner/result/ExposureMaps.test.ts",
            "src/lib/features/tools/pac-allocator/planner/result/model.test.ts",
            "src/lib/features/tools/pac-allocator/planner/result/text.test.ts",
            "src/lib/features/tools/pac-allocator/planner/result/RefreshNotice.test.ts",
            "src/lib/features/tools/pac-allocator/planner/copies.refresh.test.ts",
            "src/lib/features/tools/pac-allocator/planner/copies.index.test.ts",
            "src/lib/features/tools/pac-allocator/planner/copies.profile.test.ts",
            "src/lib/features/tools/pac-allocator/planner/steps/BrokerEditor.profile.test.ts",
            "src/lib/features/tools/pac-allocator/planner/copies.positions.test.ts",
            "src/lib/features/tools/pac-allocator/planner/steps/PositionsTable.test.ts",
            "src/lib/features/tools/pac-allocator/planner/positionValue.test.ts",
            "src/lib/features/tools/pac-allocator/planner/steps/OwnedAssetsDialog.positions.test.ts",
            "src/lib/features/tools/pac-allocator/planner/steps/AssetsStep.positions.test.ts",
            "src/lib/features/tools/pac-allocator/planner/steps/AssetsStep.test.ts",
            "src/lib/features/tools/pac-allocator/planner/steps/BrokerScopeCopyDialog.test.ts",
            "src/lib/features/tools/pac-allocator/planner/steps/DistributionDialog.test.ts",
            "src/lib/features/tools/pac-allocator/planner/steps/LiquidityStep.test.ts",
            "src/lib/features/tools/pac-allocator/planner/PlannerShell.test.ts",
            "src/lib/features/tools/pac-allocator/planner/steps/Funding.rebalancer.test.ts",
            "src/lib/features/tools/pac-allocator/planner/assetRead.positions.test.ts",
            "src/lib/features/tools/pac-allocator/planner/cashEntries.test.ts",
            "src/lib/features/tools/pac-allocator/planner/otherCash.test.ts",
            "src/lib/features/tools/pac-allocator/planner/steps/TargetsStep.bars.test.ts",
            "src/lib/features/tools/pac-allocator/planner/steps/TargetsStep.cash.test.ts",
            "src/lib/features/tools/pac-allocator/planner/request.rebalancer.test.ts",
            "src/lib/features/tools/pac-allocator/planner/steps/RoutingStep.sales.test.ts",
            "src/lib/features/tools/pac-allocator/planner/steps/LiquidityStep.rebalancer.test.ts",
            "src/lib/features/tools/pac-allocator/planner/steps/TaxStep.test.ts",
            "src/lib/features/tools/pac-allocator/planner/steps/BrokersStep.positionsOnly.test.ts",
            "src/lib/features/tools/pac-allocator/planner/preview.test.ts",
            "src/lib/features/tools/pac-allocator/planner/steps/TargetsStep.preview.test.ts",
            "src/lib/features/tools/pac-allocator/planner/steps/TargetsStep.rates.test.ts",
            "src/lib/features/tools/pac-allocator/planner/steps/TargetsStep.selection.test.ts",
            "src/lib/features/tools/pac-allocator/planner/issues.rebalancer.test.ts",
            "src/lib/features/tools/pac-allocator/planner/issues.entities.test.ts",
            "src/lib/features/tools/pac-allocator/planner/issues.solverError.test.ts",
            "src/lib/features/tools/pac-allocator/planner/issues.cashLimitRounding.test.ts",
            "src/lib/features/tools/pac-allocator/planner/review.rebalancer.test.ts",
            "src/lib/features/tools/pac-allocator/planner/steps/FidelityTable.test.ts",
            "src/lib/features/tools/pac-allocator/planner/acceptableCost.test.ts",
            "src/lib/features/tools/pac-allocator/planner/limitsCheck.test.ts",
            "src/lib/features/tools/pac-allocator/planner/steps/RebalancerStrategyStep.test.ts",
            "src/lib/features/tools/pac-allocator/planner/result/ResultView.rebalancer.test.ts",
            "src/lib/features/tools/pac-allocator/planner/result/ResultView.pac.test.ts",
            "src/lib/features/tools/pac-allocator/planner/result/OperationalPlan.test.ts",
            "src/lib/features/tools/pac-allocator/planner/result/RebalancerAllocationTable.test.ts",
            "src/lib/features/tools/pac-allocator/planner/result/KpiCards.test.ts",
            "src/lib/features/tools/pac-allocator/planner/result/TaxSummary.test.ts",
            "src/lib/features/tools/pac-allocator/planner/result/OrderDetail.test.ts",
            "src/lib/features/tools/pac-allocator/planner/result/ProofPanel.test.ts",
            "src/lib/features/tools/pac-allocator/planner/result/BackendTimingBar.test.ts",
            "src/lib/features/tools/pac-allocator/planner/result/RebalancerExposureBullets.test.ts",
            "src/lib/features/tools/pac-allocator/planner/result/rebalancerExposureTooltip.test.ts",
            "src/lib/features/tools/pac-allocator/planner/result/OutcomeHeader.rebalancer.test.ts",
            "src/lib/features/tools/pac-allocator/planner/profileContext.test.ts",
            "src/lib/features/tools/pac-allocator/planner/result/BusyPanel.test.ts",
            "src/lib/features/tools/pac-allocator/planner/result/SearchPause.test.ts",
            "src/lib/features/tools/pac-allocator/planner/result/ToolErrorPanel.test.ts",
            "src/lib/features/tools/pac-allocator/planner/result/AutomaticConversionNote.test.ts",
            "src/lib/features/tools/pac-allocator/planner/shared/amountSentence.test.ts",
            "src/lib/features/tools/pac-allocator/planner/shared/BrokerTile.test.ts",
            "src/lib/features/tools/pac-allocator/planner/shared/HelpTip.test.ts",
            "src/lib/features/tools/pac-allocator/planner/shared/LimitInputCell.test.ts",
            "src/lib/features/tools/pac-allocator/planner/shared/LimitProblems.test.ts",
            "src/lib/components/ui/display/MarqueeName.test.ts",
            "src/lib/features/brokers/profile/ChoiceCards.test.ts",
            "src/lib/features/brokers/profile/BrokerOperatingProfileBox.test.ts",
            "src/lib/features/tools/pac-allocator/planner/fxRead.test.ts",
            "src/lib/features/tools/pac-allocator/planner/steps/FxStep.test.ts",
            "src/lib/features/tools/pac-allocator/planner/brokerListFailure.test.ts",
            "src/lib/features/brokers/brokerListScreens.test.ts",
            "src/lib/features/brokers/BrokerImportFilesSection.test.ts",
            "src/lib/features/brokers/brokersListPage.test.ts",
            "src/lib/features/brokers/BrokerSharingModal.test.ts",
            "src/lib/features/brokers/brokerDetailPage.test.ts",
            "src/lib/features/brokers/BrokerForm.test.ts",
            "src/lib/features/tools/pac-allocator/planner/request.test.ts",
            "src/lib/features/tools/pac-allocator/planner/request.refusals.test.ts",
            "src/lib/features/tools/pac-allocator/planner/copies.logic.test.ts",
            "src/lib/features/tools/pac-allocator/planner/review.logic.test.ts",
            "src/lib/features/tools/pac-allocator/planner/draft.logic.test.ts",
            "src/lib/components/ui/display/BrokerBadge.test.ts",
            "src/lib/components/ui/display/BrokerBadgeStack.test.ts",
            "src/lib/features/instance/components/InstanceNotices.test.ts",
            "src/lib/features/instance/components/InstanceBlockedPage.test.ts",
            "src/lib/features/instance/components/UserLimitChoicePage.test.ts",
            "src/lib/features/instance/components/UserLimitWaitingPage.test.ts",
            "src/lib/features/instance/components/UserLimitPage.test.ts",
            "src/lib/features/instance/components/InstanceAwaitingRestorePage.test.ts",
            "src/lib/features/instance/components/AwaitingRestoreGate.test.ts",
            "src/lib/features/instance/components/InstanceRestoreInterruptedPage.test.ts",
            "src/lib/features/instance/components/CheckHelp.test.ts",
            "src/lib/features/live-updates/LiveUpdatesStatus.test.ts",
            "src/lib/features/backup/BackupDownloadCard.test.ts",
            "src/lib/features/backup/BackupTab.test.ts",
            "src/lib/features/backup/BackupReminderLine.test.ts",
            "src/lib/features/backup/backupListSignal.test.ts",
            "src/lib/features/backup/BackupList.test.ts",
            "src/lib/features/backup/BackupCleanupPanel.test.ts",
            "src/lib/features/backup/BackupsSection.test.ts",
            "src/lib/features/files/StorageBar.test.ts",
            "src/lib/components/ui/feedback/StorageLimitRefusal.test.ts",
            "src/lib/features/backup/RestoreCard.test.ts",
            "src/lib/features/backup/RestoreCard.room.test.ts",
            "src/lib/features/backup/RestoreKeptModal.test.ts",
            "src/lib/features/backup/RestoreReportModal.test.ts",
            "src/lib/features/backup/RestoreReportModal.removal.test.ts",
            "src/lib/features/backup/OwnerChoiceModal.test.ts",
            "src/lib/features/backup/RestartOverlay.test.ts",
            "src/lib/components/ui/PreferenceSourceBadge.test.ts",
            "src/lib/components/ui/modals/ConfirmModal.test.ts",
            "src/lib/actions/buttonsFit.test.ts",
            "src/lib/actions/scrollOnOverflow.test.ts",
            "src/lib/features/ai-export/__tests__/AiExportMenu.escape.test.ts",
            "src/lib/features/ai-export/__tests__/AiExportMenu.clipboard.test.ts",
            "src/lib/features/ai-export/__tests__/AiExportMenu.acceptance.test.ts",
            "src/lib/features/ai-export/__tests__/AiExportMenu.noOwnedBrokers.test.ts",
            "src/lib/features/ai-export/__tests__/AiExportMenu.slow.test.ts",
            "src/lib/components/ui/TweenedValue.motion.test.ts",
            "src/lib/features/brokers/lots/waitForStableRect.test.ts",
            *(["-t", "|".join(test_names)] if test_names else []),
        ],
        cwd="frontend",
        capture_output=not verbose,
        env=vitest_env("front-utility"),
    )
    if result.returncode == 0:
        print_success("Svelte component unit tests - PASSED")
        return True

    print_error(f"Svelte component unit tests - FAILED (exit code: {result.returncode})")
    if not verbose:
        print(result.stdout.decode() if result.stdout else "")
        print(result.stderr.decode() if result.stderr else "")
    return False


STATIC_DEMO_UNIT_TEST_PATHS = (
    "src/lib/features/demo/DemoBar.test.ts",
    "src/lib/features/demo/demoBarText.test.ts",
    "src/lib/features/demo/demoAddress.test.ts",
    "src/lib/features/demo/demoAdmin.test.ts",
    "src/lib/features/demo/demoAsked.test.ts",
    "src/lib/features/demo/demoBackend.test.ts",
    "src/lib/features/demo/demoBatch.test.ts",
    "src/lib/features/demo/demoBoot.test.ts",
    "src/lib/features/demo/demoBuild.test.ts",
    "src/lib/features/demo/demoChoices.test.ts",
    "src/lib/features/demo/demoClock.test.ts",
    "src/lib/features/demo/demoClicks.test.ts",
    "src/lib/features/demo/demoCompare.test.ts",
    "src/lib/features/demo/demoIcons.test.ts",
    "src/lib/features/demo/demoLab.test.ts",
    "src/lib/features/demo/demoLinks.test.ts",
    "src/lib/features/demo/demoNearest.test.ts",
    "src/lib/features/demo/demoNotice.test.ts",
    "src/lib/features/demo/demoParts.test.ts",
    "src/lib/features/demo/demoPieces.test.ts",
    "src/lib/features/demo/demoPlans.test.ts",
    "src/lib/features/demo/demoPlaces.test.ts",
    "src/lib/features/demo/demoPrivacy.test.ts",
    "src/lib/features/demo/demoQuestion.test.ts",
    "src/lib/features/demo/demoRecording.test.ts",
    "src/lib/features/demo/demoScrub.test.ts",
    "src/lib/features/demo/demoSite.test.ts",
    "src/lib/features/demo/demoSitePages.test.ts",
    "src/lib/features/demo/demoTools.test.ts",
    "src/lib/features/demo/demoVary.test.ts",
)


def front_static_demo_unit(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the static demo's Vitest files: its clock, its stand-in backend, the pages that read it, its build and the recorder's comparison."""
    print(f"\n{Colors.BLUE}Running: Static demo unit tests{Colors.NC}")
    if test_names:
        print(f"{Colors.YELLOW}Filter: {' | '.join(test_names)}{Colors.NC}")
    result = subprocess.run(
        ["npx", "vitest", "run", *STATIC_DEMO_UNIT_TEST_PATHS, *(["-t", "|".join(test_names)] if test_names else [])],
        cwd="frontend",
        capture_output=not verbose,
        env=vitest_env("front-utility"),
    )
    if result.returncode == 0:
        print_success("Static demo unit tests - PASSED")
        return True
    print_error(f"Static demo unit tests - FAILED (exit code: {result.returncode})")
    return False


def front_onboarding_component_unit(
    verbose: bool = False,
    ui: bool = False,
    headed: bool = False,
    debug: bool = False,
    test_names: list = None,
    coverage: bool = False,
) -> bool:
    """Run the isolated onboarding component tests without importing the full UI catalog."""
    print(f"\n{Colors.BLUE}Running: Onboarding component unit tests{Colors.NC}")
    if test_names:
        print(f"{Colors.YELLOW}Filter: {' | '.join(test_names)}{Colors.NC}")
    result = subprocess.run(
        [
            "npx",
            "vitest",
            "run",
            "src/lib/features/onboarding/components/OnboardingCoachmark.test.ts",
            "src/lib/features/onboarding/components/OnboardingIntroScene.test.ts",
            "src/lib/features/onboarding/components/OnboardingReplaySection.test.ts",
            "src/lib/features/onboarding/components/WelcomeForm.test.ts",
            "src/lib/features/onboarding/components/WelcomePage.test.ts",
            "src/lib/features/onboarding/components/WelcomePage.legal.test.ts",
            "src/lib/features/onboarding/components/DeferredAppPopups.test.ts",
            "src/lib/features/onboarding/components/OnboardingBootstrapBlock.test.ts",
            "src/lib/features/onboarding/onboardingRouteSettlement.test.ts",
            "src/routes/(app)/layout.gate.test.ts",
            "src/routes/(app)/layout.authGate.test.ts",
            "src/lib/features/assets/AssetModal.test.ts",
            "src/lib/features/brokers/BrokerModal.test.ts",
            "src/lib/features/fx/FxPairAddModal.test.ts",
            "src/lib/components/layout/Header.test.ts",
            "src/lib/features/settings/tabs/PreferencesTab.test.ts",
            "src/lib/features/transactions/import/ImportWizardModal.test.ts",
            *(["-t", "|".join(test_names)] if test_names else []),
        ],
        cwd="frontend",
        capture_output=not verbose,
        env=vitest_env("front-utility"),
    )
    if result.returncode == 0:
        print_success("Onboarding component unit tests - PASSED")
        return True

    print_error(f"Onboarding component unit tests - FAILED (exit code: {result.returncode})")
    if not verbose:
        print(result.stdout.decode() if result.stdout else "")
        print(result.stderr.decode() if result.stderr else "")
    return False


def front_auth(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run auth E2E tests."""
    print_section("Frontend Auth Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("e2e/auth.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_auth_links(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the account link pages, /invite, /reset-password (accounts lot A5b) and /setup (A7b)."""
    print_section("Frontend Auth Links Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("auth-links.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_auth_oidc(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the login page of an instance with a sign-in provider (release 1.5, lot OD-4)."""
    print_section("Frontend Sign-in Provider Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("auth-oidc.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def _provider_round_refusal() -> str | None:
    """Why this lane cannot run the round through the fake provider, or None: its own address, its own provider, one server process."""
    lane = f"http://localhost:{os.environ.get('TEST_PORT', '6041')}"
    issuer = f"{lane}/test-lane/oidc"
    wrong = [f"--lane-setting {name}={value}" for name, value in (("LIBREFOLIO_PUBLIC_URL", lane), ("LIBREFOLIO_OIDC_ISSUER", issuer)) if os.environ.get(name) != value]
    if not os.environ.get("LIBREFOLIO_OIDC_CLIENT_ID"):
        wrong.append("--lane-setting LIBREFOLIO_OIDC_CLIENT_ID=librefolio")
    if wrong:
        return f"auth-oidc-round signs in through this lane's own fake provider, and no other: run it with {' '.join(wrong)}"
    if getattr(_common, "_E2E_WORKERS", 1) > 1:
        return "auth-oidc-round needs --workers 1: the fake provider keeps its key in one server process"
    return None


def front_auth_oidc_round(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run whole sign-ins through the lane's fake provider (release 1.5, lot OD-4), on a lane started with its three settings."""
    print_section("Frontend Sign-in Round Tests (lane with a provider)")
    if refusal := _provider_round_refusal():
        print_error(refusal)
        return False
    if not _ensure_frontend_build():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("auth-oidc-round.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_sso_account(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run Profile, Users and Global Settings on an instance with a sign-in provider (release 1.5, lot OD-5)."""
    print_section("Frontend Settings with a Sign-in Provider Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("settings/sso-account.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_admin_users(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the Settings → Users tab (accounts lot A6b): account actions, links and their address check, deletion with preview."""
    print_section("Frontend Admin Users Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("settings/admin-users.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_registration_mode(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run «Who can sign up» from Settings → Users against the real backend (lot N69c): the instance's registration mode is really changed and put back."""
    print_section("Frontend Registration Mode Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("settings/registration-mode.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_security_tab(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the Settings › Security tab (accounts lot A8b) and its «Administration» group: the badge, the findings, a re-read; a member's view."""
    print_section("Frontend Security Tab Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("settings/security-tab.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_ui_preferences(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the server-side UI preferences (lot UIP): theme and chart line shape follow the account into another browser."""
    print_section("Frontend UI Preferences Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("settings/ui-preferences.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_settings_addresses(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the addresses of the Settings tabs (lot B10) and «Open the settings» to the space limit in Global Settings."""
    print_section("Frontend Settings Addresses Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("settings/settings-addresses.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_legal_managed(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the instance's legal notice (F09) and the managed profile's account-side effects (F05), lot A9: GET /system/instance patched per page."""
    print_section("Frontend Legal Notice & Managed Profile Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("layout/legal-and-managed.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_whats_new(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run «What's new since your last version» (C-54, lot A11): GET /auth/me's user.whats_new injected per page, POST /auth/whats-new/seen answered by the spec."""
    print_section("Frontend What's New Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("layout/whats-new.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_settings(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run settings E2E tests."""
    print_section("Frontend Settings Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("e2e/settings.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_files(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run files E2E tests."""
    print_section("Frontend Files Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("files.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_files_backup(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the Files page Backups tab E2E (lot FB-24) on desktop: the tab for administrators only, the kept backups listed, downloaded and deleted, the clean-up settings."""
    print_section("Frontend Files Backups Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_test_users():
        return False
    # Desktop only (the default project): serial, one backup at a time per instance and two global settings written.
    return _run_playwright("files-backup.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_files_storage(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the Files page storage bar E2E (lot FB-29) on desktop: the bar for administrators only, on every tab, growing with a backup, the limit editor."""
    print_section("Frontend Files Storage Bar Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_test_users():
        return False
    # Desktop only (the default project): serial, one backup at a time per instance and one global setting written.
    return _run_playwright("files-storage.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_chart_line_shape(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the line shape E2E (Y2 FB-3): welcome example, Preferences, asset detail chart settings."""
    print_section("Frontend Chart Line Shape Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("chart-line-shape.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_chart_tooltip_days(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the day-under-the-pointer E2E (Y2-I63, issue #63): every chart with a time axis opens on the pointed day and reaches its newest and oldest day."""
    print_section("Frontend Chart Tooltip Days Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("chart-tooltip-days.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_chart_comparison_axis(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the comparison axis E2E (Y2-CMP): the asset and FX detail charts start on the older of the main series and its comparison."""
    print_section("Frontend Chart Comparison Axis Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("chart-comparison-axis.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_files_pdf_offline(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the PDF preview with every origin but the lane's refused (1.2 gap 7)."""
    print_section("Frontend Files PDF Offline Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("files-pdf-offline.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_files_uploader(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run uploader URL, list/grid and avatar regressions with synthetic APIs."""
    print_section("Frontend Files Uploader Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("files-uploader.spec.ts", ui=ui, headed=headed, debug=debug, project="", test_names=test_names, coverage=coverage)


def front_support_copy_and_go(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run native popup ordering, denied-copy flows and the legacy-copy limit on desktop and mobile."""
    print_section("Frontend Support Copy And Go Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("support-copy-and-go.spec.ts", ui=ui, headed=headed, debug=debug, project="", test_names=test_names, coverage=coverage)


def front_header_scroll(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run all-device header geometry and scroll-state regressions."""
    print_section("Frontend Header Scroll Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("layout/header-scroll.spec.ts", ui=ui, headed=headed, debug=debug, project="", test_names=test_names, coverage=coverage)


def front_document_title(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the window-title regression across client-side route changes."""
    print_section("Frontend Document Title Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("layout/document-title.spec.ts", ui=ui, headed=headed, debug=debug, project="", test_names=test_names, coverage=coverage)


def front_theme_roles(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the colour roles of the sign-in page, of its background and of the signed-in app shell, in light and in dark, on desktop and mobile (workstream T, steps T-2, T-3 and T-5)."""
    print_section("Frontend Theme Roles Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("layout/theme-roles.spec.ts", ui=ui, headed=headed, debug=debug, project="", test_names=test_names, coverage=coverage)


def front_pac_allocator_real(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the PAC allocator (beta) end to end on real data (1.2 gap 3) on the desktop project, the runner default."""
    print_section("Frontend PAC Allocator Real-Data Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("pac-allocator-real.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_rebalancer_invest_only(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the portfolio Rebalancer's «Invest only» end to end on real data (S6 of lot T1a, project 67) on the desktop project, the runner default."""
    print_section("Frontend Rebalancer Invest-Only Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("tools/rebalancer-invest-only.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_rebalancer_plans(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the portfolio Rebalancer's plans on real data (S10-S13 and S16 of lot T1a, project 67) on the desktop project, the runner default."""
    print_section("Frontend Rebalancer Plans Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("tools/portfolio-rebalancer.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_broker_operating_profile(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run «Save to broker profile» from the Rebalancer, read back through the API (S15 of lot T1a, project 67), on the desktop project."""
    print_section("Frontend Broker Operating Profile Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("tools/broker-operating-profile.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_rebalancer_sales(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the portfolio Rebalancer's sales and taxes on real data (S7, S18 and S19 of lot T1b, project 67) on the desktop project, the runner default."""
    print_section("Frontend Rebalancer Sales Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("tools/rebalancer-sales.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_rebalancer_limits_banner(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the portfolio Rebalancer's «No solution with these limits» banner end to end on real data (S8 of lot T1a, project 67) on the desktop project, the runner default."""
    print_section("Frontend Rebalancer Limits Banner Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("tools/rebalancer-limits-banner.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_rebalancer_phone_layout(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the portfolio Rebalancer on a phone at 375 px (S9 of lot T1a, project 67) on the desktop project, the runner default: every test sets the phone viewport itself."""
    print_section("Frontend Rebalancer Phone Layout Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("tools/rebalancer-phone-layout.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_rebalancer_position_gain(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the portfolio Rebalancer's gain of a position in another currency on the first pass (PN §9.10) on the desktop project, the runner default."""
    print_section("Frontend Rebalancer Position Gain Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("tools/rebalancer-position-gain.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_planner_pause(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the planner's pause, «Keep searching» / «This is fine» (lot PN-P3 of release 1.5), on the Rebalancer, on the desktop project, the runner default: the phone case sets its viewport itself."""
    print_section("Frontend Planner Pause Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("tools/planner-pause.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_pac_phone_layout(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the PAC allocator's phone-width checks: the Targets and Review steps fit a 375 px screen, no table and no page scrolls sideways (Y-9)."""
    print_section("Frontend PAC Allocator Phone Layout Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("pac-phone-layout.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_changelog_locale(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the changelog modal's chapter languages in the Italian and English UI (lot CL, desktop)."""
    print_section("Frontend Changelog Locale Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("layout/changelog-locale.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_toolbar_width_sweep(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Sweep the five PageToolbar bars 1700 → 320 px in English, French, Italian and Spanish, plus the Assets lifecycle pill at phone widths (K step 13, item 5; lot 51)."""
    print_section("Frontend Toolbar Width Sweep Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("layout/toolbar-width-sweep.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_dropdown_placement(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the fixed dropdowns' geometry: the pager's page-size menu opens above near the bottom edge, the broker filter below near the top, both inside the viewport (lot FS-P1)."""
    print_section("Frontend Dropdown Placement Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("layout/dropdown-placement.spec.ts", ui=ui, headed=headed, debug=debug, project="", test_names=test_names, coverage=coverage)


def front_app_start_auth(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the app-start auth gate: a slow /auth/me is not a sign-out, and the login keeps the requested page (K step 19)."""
    print_section("Frontend App Start Auth Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("layout/app-start-auth.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_connection_security(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the connection-security indicator: localhost, a mapped .lan name and a public name, with and without a public source (plan 36)."""
    print_section("Frontend Connection Security Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("layout/connection-security.spec.ts", ui=ui, headed=headed, debug=debug, project="", test_names=test_names, coverage=coverage)


def front_docs_offline_math(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the documentation's formulas without internet: nested pages in English and Italian, MathJax and its fonts from the site's own copy (M-19)."""
    print_section("Frontend Docs Offline Math Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("layout/docs-offline-math.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_docs_offline_mermaid(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the documentation's diagrams without internet: Mermaid from the site's own pinned copy, jsDelivr and unpkg never asked (H6-3, M-22)."""
    print_section("Frontend Docs Offline Mermaid Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("layout/docs-offline-mermaid.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_docs_diagram_zoom(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the documentation's diagrams full screen: click or Enter opens, wheel/drag/keys zoom and pan, Esc closes, light and dark (H6-4)."""
    print_section("Frontend Docs Diagram Zoom Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("layout/docs-diagram-zoom.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_docs_diagram_colours(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the documentation's diagrams in the app's colours: only the listed roles painted, each name on its box, both themes, the enlarged copy too (GR-10)."""
    print_section("Frontend Docs Diagram Colours Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("layout/docs-diagram-colours.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_docs_search_language(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the documentation's search by language: each language's home page finds its own pages only, the toggle widens it to all four, the preference holds (DOC-2)."""
    print_section("Frontend Docs Search Language Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("docs/search-language.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_docs_shared_nav(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the documentation's shared menu and English-only developer manual in the browser, desktop and phone: the menu put back from its shared file, a group put back toggles as Material draws it, developer links in English with a read-only selector, an old Italian address redirects (lane 84)."""
    print_section("Frontend Docs Shared Navigation Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("docs/shared-nav.spec.ts", ui=ui, headed=headed, debug=debug, project="", test_names=test_names, coverage=coverage)


def front_page_policy(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the page policy of H-42, injected by the spec as the managed profile sends it: positive controls, then the documentation's search, the PDF preview and the Dashboard with no enforced violation."""
    print_section("Frontend Page Policy Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("layout/page-policy.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_unknown_address(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the unknown-address gate: a 404 of the web app leaves by itself, to the Dashboard or, signed out, to the login (FB-23)."""
    print_section("Frontend Unknown Address Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("layout/unknown-address.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_page_back_arrow(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the main pages' back arrow: drawn only after an in-app link, never on a typed address or from the sidebar (B-6)."""
    print_section("Frontend Page Back Arrow Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("layout/page-back-arrow.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_api_docs(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the API documentation pages of H-55 R5: Swagger UI and ReDoc render from the pinned jsDelivr files under the documentation policy, and a changed bundle is refused by its integrity hash."""
    print_section("Frontend API Docs Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("layout/api-docs.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


#: The cloud smoke (H-43): existing specs over the main pages and the surfaces the managed profile's policies touch (the
#: PDF preview, forms, frames), run on a managed lane so that the report-only policy's violations reach the collector of
#: e2e/fixtures/playwright.ts. Desktop only. layout/legal-and-managed.spec.ts stays out until its «lane's answer» tests
#: (LGM-E-01, LGM-E-03) read the lane's profile: they pin a self-hosted lane, and fail on a managed one by design.
CLOUD_SMOKE_SPECS = [
    "auth.spec.ts",
    "layout/page-policy.spec.ts",
    "layout/csp-collector.spec.ts",
    "portfolio/dashboard.spec.ts",
    "portfolio/risk-analysis.spec.ts",
    "assets/asset-modal.spec.ts",
    "transactions/transactions-table.spec.ts",
    "transactions/tx-brim-import.spec.ts",
    "files.spec.ts",
    "brokers/brokers.spec.ts",
    "settings/security-tab.spec.ts",
    "settings/admin-users.spec.ts",
    "ai-export/ai-export-panel.spec.ts",
]


def front_csp_collector(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run H-43's collector of Content-Security-Policy violations: its helpers, synthetic pages with a policy of their own, and the app's pages under the managed report-only policy, their inline scripts allowed by hash (H-52)."""
    print_section("Frontend CSP Collector Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("layout/csp-collector.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_login_reuse(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the tests of how login() signs a user in and what it costs (project 71, steps 3.14 and 3.15): the annotations login-path and login-ms."""
    print_section("Frontend Login Reuse Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("layout/login-reuse.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_js_coverage_sink(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the pure tests of the worker's JS coverage sink and of the stopwatches of the E2E collection (project 71, step 3.6): what a merge and a write cost, one record per test with six fields, the log of a worker, the flag that turns them on."""
    print_section("Frontend JS Coverage Sink Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("layout/js-coverage-sink.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_cloud_smoke(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the cloud smoke (H-43) on a managed lane: CLOUD_SMOKE_SPECS, desktop, the collector failing on a violation of the report-only policy the baseline does not know."""
    print_section("Frontend Cloud Smoke (managed lane)")
    if os.environ.get("LIBREFOLIO_PROFILE") != "managed":
        print_error("cloud-smoke runs on a managed lane: add --lane-setting LIBREFOLIO_PROFILE=managed")
        return False
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright(CLOUD_SMOKE_SPECS, ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_datatable_mobile(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the DataTable's pinned selection and actions columns at phone width: header and cells scroll with the table, the header row still sticks (Y7, D-Y17)."""
    print_section("Frontend DataTable Mobile Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("layout/datatable-mobile.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_phone_no_hscroll(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the 375 px control: no page and no window scrolls sideways (81 U22)."""
    print_section("Frontend Phone No-Sideways-Scroll Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("layout/phone-no-hscroll.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_button_lab(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the standard button on the Button Lab (project 85, BTN-0): a finger on the mobile project, a mouse on the desktop one."""
    print_section("Frontend Button Lab Tests")
    if not _ensure_frontend_build():
        return False
    return _run_playwright("layout/button-lab.spec.ts", ui=ui, headed=headed, debug=debug, project="", test_names=test_names, coverage=coverage)


def front_datatable_resize(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the DataTable column resize: a mouse drag on an auto-layout column edge moves it by the drag, with a fixed-layout control, and a finger drag on a phone (Y7, C-62, D-Y18)."""
    print_section("Frontend DataTable Resize Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("layout/datatable-resize.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_files_destructive(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run files destructive-route E2E tests (single/bulk delete, failure, BRIM)."""
    print_section("Frontend Files Destructive Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("files-destructive.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_select(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run select components E2E tests."""
    print_section("Frontend Select Components Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("select-components.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_press_no_select(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the press-no-select E2E tests: every use:pressable control is unselectable at 390 px."""
    print_section("Frontend Press No-Select Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("press-no-select.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_image_crop(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run image crop & media components E2E tests."""
    print_section("Frontend Image Crop & Media Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("image-crop.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_utilities(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run utilities API E2E tests."""
    print_section("Frontend Utilities API Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("utilities.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_onboarding_tour(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the onboarding tour on desktop and mobile."""
    print_section("Frontend Onboarding Tour Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("onboarding-tour.spec.ts", ui=ui, headed=headed, debug=debug, project="", test_names=test_names, coverage=coverage)


def front_onboarding_guides(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the contextual onboarding guide walks on desktop and mobile."""
    print_section("Frontend Onboarding Guides Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("onboarding-guides.spec.ts", ui=ui, headed=headed, debug=debug, project="", test_names=test_names, coverage=coverage)


def front_tooltip(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run shared Tooltip component E2E tests (pinned hover/click model)."""
    print_section("Frontend Tooltip Component Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("tooltip-component.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_scheduler(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run scheduler settings E2E tests (admin: config modal, log modal, regression)."""
    print_section("Frontend Scheduler Settings Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("settings/scheduler.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_email_tab(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the Settings › Administration › Email E2E tests (admin tab: the lane's own status, and a test email on a simulated server)."""
    print_section("Frontend Email Settings Tab Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("settings/email-tab.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_email_verification(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the email-verification E2E tests (sign-up and sign-in on simulated answers; the Settings › Admin switch with GET /system/instance simulated)."""
    print_section("Frontend Email Verification Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("auth-email-verification.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_email_send_link(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the «send by email» E2E tests (Settings › Users share dialogs, GET /system/instance and POST /email/links simulated)."""
    print_section("Frontend Send Link by Email Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("settings/email-send-link.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_profile_email_change(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the E2E tests of a change of address asked from Profile (project 71): the Profile box, the Users badge, the link page's sign-in."""
    print_section("Frontend Profile Email Change Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("settings/profile-email-change.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_my_data(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the «Download my data» E2E test (a disposable account, its ZIP saved and opened, a broker imported back)."""
    print_section("Frontend My Data Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("settings/my-data.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_forgot_password_email(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the «forgot password» by email E2E tests (the sign-in page's card, GET /system/instance and POST /email/password-reset simulated)."""
    print_section("Frontend Forgot Password by Email Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("auth-forgot-password-email.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_backup(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the Settings › Administration › Backup tab E2E (workstream B, lot B5a) on desktop: the tab for administrators only, a backup created, downloaded, deleted, picked up after a reload."""
    print_section("Frontend Backup Settings Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_test_users():
        return False
    # Desktop only (the default project), like every other serial spec: the tab's mobile rendering is the gallery's to cover.
    return _run_playwright("settings/backup.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_settings_filter_menu(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the filter-menu E2E of the settings pages: the column and the phone box follow the window (81 U38)."""
    print_section("Frontend Settings Filter Menu Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("settings/settings-filter-menu.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_plugin_calls_layout(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the «Calls» boxes layout E2E: label and count never overlap at 1440, 768 and 390 px (81 U47)."""
    print_section("Frontend Plugin Calls Layout Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    return _run_playwright("settings/plugin-calls-layout.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_plugin_settings(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the Settings › Plugins and «Configure» E2E (workstream X, lot CP11c) on desktop: the tab read only, mockprov's settings through the asset dialog, the search's «to configure» row."""
    print_section("Frontend Plugin Settings Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_db_populated():
        return False
    if not _ensure_test_users():
        return False
    # Desktop only (the default project): the member and administrator tests write mockprov fields one account each, which a second project in the same invocation would share.
    return _run_playwright("settings/plugin-settings.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_plugin_call_limits(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Run the «Calls» block E2E (project 76, lot U5) on desktop: an administrator sets mockcount's week limit in «Configure»."""
    print_section("Frontend Plugin Call Limits Tests")
    if not _ensure_frontend_build():
        return False
    if not _ensure_test_users():
        return False
    # Desktop only (the default project): the spec owns mockcount's week limit, which a second project in the same invocation would write too.
    return _run_playwright("settings/plugin-call-limits.spec.ts", ui=ui, headed=headed, debug=debug, test_names=test_names, coverage=coverage)


def front_contract_fields(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, test_names: list = None, coverage: bool = False) -> bool:
    """Warn about response fields that nothing in the frontend reads (CF-12). Red only when the check itself breaks."""
    print_section("Frontend Contract Fields Check")
    script = _common.PROJECT_ROOT / "frontend" / "scripts" / "contract" / "contract-fields.mjs"
    cmd = ["node", str(script), "--warnings-file", str(_common.CONTRACT_FIELDS_WARNINGS_FILE), "--action-name", _common.CONTRACT_FIELDS_ACTION_NAME]
    return _common.run_command(cmd, _common.CONTRACT_FIELDS_ACTION_NAME, verbose=verbose)


def front_utility_all(verbose: bool = False, ui: bool = False, headed: bool = False, debug: bool = False, coverage: bool = False) -> bool:
    """Run all frontend utility/component E2E tests."""
    print_header("Frontend Utility Tests (Playwright)")
    if _common.nothing_left_to_run("front-utility"):
        return _common.consolidated_verdict("front-utility")
    reset_setup_scope()
    # After a consolidated pass, what is left of this category may be the contract-fields check alone: it reads files,
    # so it needs no build and no test users, and the verdict still has to carry the reds of the consolidated pass.
    consolidated_ok = True
    if any(category == "front-utility" for category, _ in _common._SKIP_ACTIONS):
        consolidated_ok = _common.consolidated_verdict("front-utility")
    if _common.actions_left_to_run("front-utility") != ["contract-fields"]:
        if not _ensure_frontend_build():
            return False
        if not _ensure_test_users():
            return False
    suite_ok = _run_test_suite(
        suite_name="Frontend Utility Tests",
        tests=_get_category_tests_for_all("front-utility", verbose, ui=ui, headed=headed, debug=debug, coverage=coverage),
        verbose=verbose,
        header_msg=None,
        summary_title="Frontend Utility Test Summary",
        success_msg="All frontend utility tests passed! 🎉" if consolidated_ok else "What ran here passed; the consolidated pass did not.",
        resume=_common._RESUME_MODE,
    )
    return suite_ok and consolidated_ok


def populate_registry(registry: dict) -> None:
    """Register all frontend utility test entries."""
    cat = make_category(help_text="Frontend utility & component E2E tests (auth, settings, files, select, image-crop)", description="""Frontend Utility & Component Tests\n\nOptions: --ui, --headed, --debug""")
    add_test(cat, "auth", front_auth, name="Auth Tests", desc="Login, register, logout, language change", prereq="Test users created", tests="auth.spec.ts")
    add_test(
        cat,
        "auth-links",
        front_auth_links,
        name="Auth Links Tests",
        desc="The account link pages (accounts lot A5b), on invitations and reset links an administrator issues over the API: the token, in the fragment, leaves the address bar on load; an invitation with an address prefills it (editable), its registration carries the token, ends on the login page with login-success and signs in as an ordinary member, and the same link then reads consumed; an admin invitation shows its notice; revoked and unknown tokens say so; a page without a token reads missing and sends no inspection; a reset link names its account and takes a new password, after which only the new one signs in; link-status-goto-login leads to /; served registration_mode invite (page only) a valid invitation still opens the registration, served disabled it reads closed; every pending invitation revoked and every account self-deleted after each test. The setup page of the initial administrator (A7b), /setup, with a link it cannot use: an unknown token leaves the address bar, is inspected for admin_setup, reads unknown with its own hint and stays on /setup (no-referrer); no token, or a token in the query, reads missing and sends no inspection",
        prereq="Test users created (e2e_test_admin an administrator); registration_mode open on the lane",
        tests="auth-links.spec.ts",
    )
    add_test(
        cat,
        "auth-oidc",
        front_auth_oidc,
        name="Sign-in Provider Tests",
        desc="The login page where a sign-in provider is configured (release 1.5), each page served its own instance: for the three rules on passwords the button leaves the app for the real server, and the page that comes back explains its code once, out of the address; the administrators' form opens by keyboard; nothing overflows a phone",
        prereq="Test users created; the lane has no provider",
        tests="auth-oidc.spec.ts",
    )
    add_test(
        cat,
        "auth-oidc-round",
        front_auth_oidc_round,
        name="Sign-in Round (lane with a provider)",
        desc="Whole sign-ins through the lane's own fake provider (release 1.5): an invitation opens an account and is spent, the ended session says why and the button brings the same person back; an administrator's link joins an existing account to the provider, which then signs it in; a refusal at the provider is explained; Profile links an account after its password and unlinks it; an account without a password takes its new email address from the provider. Refused on a lane whose public address and issuer are not its own",
        prereq="--lane-setting LIBREFOLIO_PUBLIC_URL, LIBREFOLIO_OIDC_ISSUER and LIBREFOLIO_OIDC_CLIENT_ID (the refusal writes them out); --workers 1; test users",
        tests="auth-oidc-round.spec.ts",
        named_only=True,  # refused on the default lane, which has no provider
    )
    add_test(
        cat,
        "sso-account",
        front_sso_account,
        name="Settings with a Sign-in Provider Tests",
        desc="Settings where a sign-in provider is configured (release 1.5), each page served its own instance and its own answers about accounts, on a phone: Profile offers the link after the password, and the real server's refusal stays in the dialog; the end of a round is said once, out of the address; an account without a password has its email from the provider and cannot unlink; the Users tab marks who has no way in, keeps a long address inside its row, and its link says what it does; Global Settings asks before a narrower rule on passwords, naming who stays out, and the last list of the page opens on the screen with the rule in force read whole. Nothing is written",
        prereq="Test users created (e2e_test_admin an administrator, e2e_test_user an ordinary member); the lane has no provider",
        tests="settings/sso-account.spec.ts",
    )
    add_test(
        cat,
        "admin-users",
        front_admin_users,
        name="Admin Users Tab Tests",
        desc="Settings → Users (accounts lot A6b), e2e_test_admin acting on disposable accounts only: the tab for administrators alone (a member has none, ?tab=users opens Profile); the own row with users-self-hint and no action; deactivate/reactivate and promote/demote through users-confirm, with their accounts.user.* events and a server read-back, delete disabled demote-first while admin; a password-reset link and an invitation through LinkShare, each token inspected live, the invitation listed then revoked; the address check on the lane's other loopback origin (match through the real CORS path), a closed port (unverifiable), ftp (invalid, copy off), a stubbed stranger (mismatch), back to the prefill (idle); deletion with preview (one broker with one deposit, typed username, brokers_deleted 1, broker gone); sign-out everywhere (the account's session gets 401) and restart guides (every skipped flow pending again); every invitation it wrote revoked and every account self-deleted after each test",
        prereq="Test users created (e2e_test_admin an administrator, e2e_test_user an ordinary member); registration_mode open on the lane; no user limit on the lane",
        tests="settings/admin-users.spec.ts",
    )
    add_test(
        cat,
        "registration-mode",
        front_registration_mode,
        name="Registration Mode Tests",
        desc="Who can sign up, from Settings → Users (lot N69c), against the real backend and no stub: e2e_test_admin chooses disabled (saved at the choice, no confirmation, one bulk PATCH, settings.global.saved, users-invite-button data-disabled-reason registration-disabled), reads it back from the server (GET /settings/global), from Global settings (data-value) and from the public GET /system/instance; chooses open (users-confirm first, nothing written, cancelled: data-shown back, server unchanged), confirms, and the server, Global settings and the public configuration say open; the mode the lane had is read first and written back through the API in a finally, red or green, then read again; red at once when LIBREFOLIO_REGISTRATION pins the mode",
        prereq="Test users created (e2e_test_admin an administrator); registration_mode not pinned by LIBREFOLIO_REGISTRATION on the lane",
        tests="settings/registration-mode.spec.ts",
        exclusive_because="rewrites global_settings.registration_mode, one row shared by every user and every spec: a concurrent spec that registers or invites anonymously (the lane registers openly) would meet the disabled or invite this test leaves in force while it runs",
    )
    add_test(
        cat,
        "security-tab",
        front_security_tab,
        name="Security Tab E2E",
        desc="Settings › Security (accounts lot A8b) inside the «Administration» group (decision P13 b), read-only on the lane: e2e_test_admin sees a badge of at least 1 on settings-tab-administration before anything of the group is opened (the checks read by the page's prefetch, accounts.login_limit a warning with LIBREFOLIO_LOGIN_LIMIT=off, read first from GET /security/checks as a precondition); Security opened through the group settles data-status ready, lists accounts.login_limit as a warning and folds the passed checks (security-passed), its badge counting exactly the errors and warnings it lists and the group's including it; ?tab=security opens it inside the group, and «check again» re-reads (the request held: loading, busy, the refresh disabled, the last findings still listed; then ready with the warning); e2e_test_user, a member: no «Administration» group at all (N69-2), no settings-subtabs, no settings-tab-security, no badge, no read of the checks, and ?tab=security opens Profile without mounting the tab",
        prereq="Test users created (e2e_test_admin an administrator, e2e_test_user an ordinary member); the lane's server started with LIBREFOLIO_LOGIN_LIMIT=off (dev.py server --test's default)",
        tests="settings/security-tab.spec.ts",
    )
    add_test(
        cat,
        "ui-preferences",
        front_ui_preferences,
        name="UI Preferences E2E",
        desc="Lot UIP, one disposable user in two browser contexts: A sees preference-line-shape-badge-global, preference-theme-badge-global and preference-theme-badge-auto, picks the line shape steps and saves the theme dark; B, a fresh sign-in, finds the picker on steps, dark pressed, no global badge and html dark from the login, resets the line-shape row (setting-reset: badge back, picker segments); A reloads Preferences and finds segments with the badge while its own dark theme is kept (the reset removed one key only); the user is deleted in a finally",
        prereq="Test users created; registration open on the lane (disposable account); global defaults theme auto and line shape segments",
        tests="settings/ui-preferences.spec.ts",
    )
    add_test(
        cat,
        "settings-addresses",
        front_settings_addresses,
        name="Settings Addresses E2E",
        desc="Lot B10, read-only on the lane: e2e_test_admin opens /settings/admin/backup on Backup inside «Administration»; Users writes /settings/admin/users, Preferences /settings/preferences, Back returns to Users; an unknown /settings/nope-… becomes /settings on Profile; /settings?tab=email (1.2) opens Email and becomes /settings/admin/email; a simulated 507 storage_limit_exceeded on an upload from Files offers «Open the settings», which opens /settings/admin/global?setting=storage_limit_mb with the limit's row highlighted and in view, the lock closed until opened by hand (nothing saved); e2e_test_user asking for /settings/admin/users lands on /settings, Profile, no «Administration»",
        prereq="Test users created (e2e_test_admin an administrator, e2e_test_user an ordinary member); LIBREFOLIO_STORAGE_LIMIT_MB unset on the lane",
        tests="settings/settings-addresses.spec.ts",
    )
    add_test(
        cat,
        "legal-managed",
        front_legal_managed,
        name="Legal Notice & Managed Profile E2E",
        desc="The instance's legal notice (F09) and the managed profile's account-side effects (F05), lot A9 of workstream A, desktop, on a self-hosted or a managed lane (A-57): GET /system/instance answered with the real response, observed untouched or patched per page (profile, legal; fixtures/instance-config.ts serveInstanceConfig, checked against the generated schema); LGM-E-01 and LGM-E-03 first read the lane's own answer (page.request: profile and legal) and check its variant, the legal links as the lane sets them; signed out on the lane's answer auth-legal-links under the login card (after it, below it) holding legal-links, then on a self-hosted lane auth-donate-link once the configuration is in, on a managed one forgot-ask-admin in the forgot card as the proof, back to the login card, and no donation link; with legal stubbed to two https pages both links there, href exactly those pages, target _blank, rel noopener noreferrer, never clicked; signed in as e2e_test_user sidebar-legal-links after sidebar-version and Settings › About's about-legal-card holding legal-notice, then on a self-hosted lane header-donate-link and the self-hosted contrast (changelog-check-update, help-donate-link, support-coffee), on a managed one legal stubbed alone and the managed absences below; profile stubbed managed with legal set to the same two pages and signed in: first sidebar-legal-links holding legal-terms-link with exactly the stubbed href (the proof the managed answer is in force: the links come from the stubbed answer alone, which the store applies whole), then the changelog opened from sidebar-version without changelog-check-update, no header-donate-link, no help-donate-link in the open Help menu (its GitHub issues item, found by its link, stays), About's legal-notice linking the same pages and no support-coffee in its support card (its support-share-* buttons stay), no link to the donation page anywhere, the proof and every absence in one app runtime (a mark on window set before the proof); profile stubbed managed and signed out: the forgot card shows forgot-ask-admin, neither forgot-reset-commands nor forgot-email-unavailable, no auth-donate-link",
        prereq="Test users created (e2e_test_user an ordinary member, grandfathered on every onboarding flow); a self-hosted lane, or a managed one (--lane-setting LIBREFOLIO_PROFILE=managed): LGM-E-01 and LGM-E-03 read the lane's own GET /system/instance and check the matching variant (A-57)",
        tests="layout/legal-and-managed.spec.ts",
    )
    add_test(
        cat,
        "whats-new",
        front_whats_new,
        name="What's New E2E",
        desc="«What's new since your last version» (C-54, lot A11 of workstream A), desktop, written red-first: e2e_test_user signs in untouched, then a fresh load of /dashboard has GET /auth/me answered with the real response and user.whats_new replaced (changed, never added: a lane without the field is reported by name; checked against the generated schema), and every request to /auth/whats-new/seen answered by the spec (POST 204, counted) so none reaches the lane; the chapters to expect read from the repository's CHANGELOG.md (released ## [x.y.z] - date chapters with a body, never [Unreleased]: the newest the release, the one before the since); {since, release}: whats-new-modal, deferred-app-popups data-active-popup whats-new, exactly the whats-new-chapter elements with since < data-version ≤ release (the release alone, not the since), whats-new-close, whats-new-full-changelog off the app's origin with rel noopener noreferrer (never clicked), nothing posted while it shows, the close button → the modal hidden, the host released, exactly one POST; after that close a reload whose /auth/me answers null → no modal behind the barrier (the null answer served, the app shell, dashboard-page settled), the host not whats-new, still one POST; {since: null, release} → the release chapter alone; Esc pressed with the modal on screen → closed, one POST; profile stubbed managed (serveInstanceConfig, two legal pages of the spec's own linked by the sidebar as the proof the managed answer is in force) → the same modal, closed by its button, one POST; whats_new null → never shown, nothing posted; the lane's own user.whats_new null checked as a precondition",
        prereq="Test users created (e2e_test_user an ordinary member, grandfathered on every onboarding flow); the lane's server started with LIBREFOLIO_DISABLE_WHATS_NEW=1 (dev.py server --test), so its GET /auth/me carries user.whats_new null; a frontend build bundling the repository's CHANGELOG.md",
        tests="layout/whats-new.spec.ts",
    )
    add_test(
        cat,
        "core-unit",
        front_utility_unit,
        test_names=True,
        name="Core Store Unit Tests",
        desc="entityStore, option filter, date/decimal parsing, request concurrency, bulk request batches (Z-27: planned under the caps, sent in sequence, split after a bulk_too_many_days 422), HTML escaping for hand-built markup, the clipboard gate (only the shared helper reaches navigator.clipboard or execCommand('copy'), so every copy button keeps working over plain HTTP), safe accessors for widened API unions, the discriminated unions of the generated client repaired from the OpenAPI document with no list of names (every member bare with a required tag, else api sync stops naming it), import-wizard dedup/merge/compare pure logic, URL filter round trip for DataTable deep links, an instance-served icon address read back to the one it stands for, trySave error seam (FastAPI detail ladder, pydantic issue unpacking and formatting, toast/prefix/pre-handler), comparison-overlay loader (query shape, resolved series injected back into the signal, currency filter, refused conversions), the comparison loader both detail pages share, with the asset page's dependencies (a view that draws no comparisons asks and keeps nothing, the target currency keys and loads, events that no longer answer the applied request, a failure told to a caller that asks to hear of it, cancel / forget / invalidate / written events, a late answer dropped on a changed subject or orientation, the rates of the fx-pair signals over the period on screen) and their one-sync-per-compared-asset guard, sync toast variants for asset/FX results, the sync dialogs' shared requests (syncRequests: one asset and one FX request and result mapping, the busy pair said as a plain Error, the busy reason and the stored-price warning), the stored prices kept current for a sync dialog (storedPriceCountsLoader: asked on open and on a new range or assets, a late answer dropped, emptied on close, no warning when the count fails), the stored-row question behind the sync dialog's overwrite warning (C-66: hasStoredPointInRange, a point inside [start, end] with both bounds included, a 'min' start unbounded, a point filled backward never a stored row), chart helpers (echarts tooltip/animation/zoom-pan, geography map, the world file fetched and registered once per visit (a failure asked again), two presses on one thing as a double click or tap, price-chart & candlestick series/scale arithmetic and event markers (a partial last week or month keeps its markers on its bar), signal-problem formatting), chart-settings store (per-account hydration, scoped global vs per-item overrides, sanitising, debounced persistence, SSR silence, the storage-version-3 migration that turns a saved observation Rolling Return into the calendar one), signal registry (palette assignment, config creation, round trip), local signal maths (linear/compound/sine benchmarks, measure ruler, asset & FX comparison overlays), signal catalog partition rules and backend renderer slice capping, onboarding tour surface contracts and the tour/guide copy gate (no step names a guide or a tour unless its key is registered with a reason), transaction form-item resolution (paired orientation, hidden-broker sentinel, injected lookups) and image-crop presets/MIME/file-naming with the cropper contract faked, FX tooltip data assembly where a zero rate is the absence sentinel and not a quote, brokerStore.getOwnedBrokers roles×shares matrix (F2 dashboard scope), changelog chapter parsing incl. the canonical-Unreleased known gap, and the update-check probe (version compare, 24h throttle, dismissal memory, never-throw fetch), plus the Asset Global laboratory pure layer (F): correlation banding/symmetric lookup/average-linkage clustering/lower-triangle points where every pair keeps its square even when the payload never mentioned it, and the D19 initial-selection ladder (persisted ∩ existing → owned → a readable handful) with its storage seam, filter composition and mass actions, plus the per-asset comparison arithmetic behind L1° and L3°: a row survives for an asset that could not be measured because a missing row reads as an unselected one, and the scatter can hold no portfolio point at all since the contract has no field to carry one, plus the laboratory's eligibility wording read off the generated reason enum (a reason the engine adds, such as no_price_history, stays red until reasonText words it and all four catalogues carry its sentence, naming only the values reasonText supplies), and the warning-translator gate: every component call of warningSentence, resultReasons or partialNotice, found through the Svelte compiler's AST with aliases and member calls followed, passes a translator as its second argument, and the colour gates of workstream T: the ratchet on the legacy colour classes and literals (no total and no file rises above src/themeRoles.baseline.tsv, a swapped colour is a rise, a move keeps its record and a split is declared), the grammar of the role utilities (no dark: on a role, no unknown role, no element mixing roles with legacy classes, no arbitrary colour value), and the contract of tokens.css (the same base roles in both themes, every utility a declared role, the WCAG contrast pairs in both themes) with the legacy dark remap of app.css exempting migrated elements and losing each rule with its class's last use, and the Settings tab registry (plan A3): today's tabs with unique URL-safe ids and unique orders, their labels in all four catalogues, their icons and tab modules, admin (with canEdit), users (order 110), backup and email for administrators only (N69-2), and visibleSettingsTabs keeping what visible(ctx) allows, sorted by order, without touching its input, and the Email tab's words, colours and API seam (workstream E, lot E2): problem, SMTP and API codes to whole i18n keys present in the four catalogues with exactly the placeholders they are filled with (own entries only: constructor or __proto__ fall back to the unknown key), the minutes of a rate limit rounded up, class maps of declared colour roles only (a positive control proves the detectors), GET /email/status normalized to its five keys (an empty string or an array where the schema allows none dropped to null), and readTestFailure on each refusal of POST /email/test, carried by an AxiosError or an ApiError, also as the generated client really raises it through the real Zodios and axios stack with only the transport faked; the Users tab's pure helpers (lot A6b): linkShare (the prefilled base from url/path or the origin, the link composed) and addressProbe (normalizeBase, probeImageUrl, checkAddress: one image of <base>/api/v1/auth/address-probe.png with no referrer and no CORS, 1x1 match, 2x1 mismatch, anything else, an error or the timeout unverifiable, never throws, H-55 v2); the Content-Security-Policy notice (cspNotice: app.html's early buffer, the live listener, a buffered ReportingObserver, cheetah-grid's probe never reported, one console line per page load, the sources noted in sessionStorage, no request) and the gates of app.html's early listener and of inline event-handler attributes (none in the source); and the rune-free gate (Z-20): from src/lib/api/index.ts and from scripts/ai-export-render-prompt-probe.ts (the graph the AI Export probe bridge loads without Svelte's compiler) no static import reaches a .svelte.ts module or a .svelte component, and zodios-client.ts imports none directly, with synthetic and real-site controls; and the Security tab's data (lot A8b): fetchSecurityChecks (the items of GET /security/checks through the generated client, a failure propagated), securityFindings (the checks not ok sorted error → warning → info in the server's order, the browser's open-registration warning from openRegistrationNoticeFor after the server's warnings, the links to Settings › Administration › Email and Settings › Plugins, the ok checks passed without a link, its inputs untouched) with attentionCount (errors and warnings, never info), and the createSecurityChecks store (idle → loading → ready or error, overlapping ensureLoaded() sharing one request, reload() keeping the last checks, nothing listed before the first answer, the browser's state read from instanceConfig only once it has answered and from the page's host), and the FX route picker's currency graph a multigraph (X-R75: two providers on the same direction are two routes, not a crash; its path search guarded on opposite directions, no edge for MANUAL or a self-loop, unknown currencies, a two-step chain walked either way and a provider on at most two legs of a path), the documentation's search by language (DOC-2: search-language.js, a classic script run as a page runs it — the index request of any base, a URL object or a Request goes to search_index.<lang>.json of <html lang>'s primary subtag, any other request and any other argument untouched, «all languages» in localStorage leaves it alone, a storage that throws means the current language; the toggle is one labelled checkbox first in Material's result area, stored once, its change stores or removes the preference and the query then reloads, a stored query reopens the search), and the restore check's warning users_over_limit (B5-1k2: its own i18n key, shown apart and never a line of the warnings box, accepted by the generated client with the three numbers users_active, users_limit and users_over_limit), and the standard-button ratchet (project 85: no file gains a hand-written <button> over src/button.baseline.tsv, a drop is tightened and never widened, no colour in the class of a Button) with the button recipe on colour roles only, and where a finger's context menu goes (fingerMenuPosition: left of the finger and above it, else centred or below, clamped to the viewport)",
        tests=("src/lib/stores/core/entityStore.test.ts", "src/lib/features/onboarding/onboardingTourSurfaces.test.ts"),
    )
    add_test(
        cat,
        "contract-fields",
        front_contract_fields,
        test_names=False,
        name=_common.CONTRACT_FIELDS_ACTION_NAME,
        desc="A warning, never a red (CF-12): the response fields of the API and of the Tool contracts that nothing in frontend/src reads by name and that have no row in scripts/contract/contract-fields.list.tsv, and the rows that no longer match. The warnings close every suite summary that ran it",
        prereq="openapi.json and tool-contracts.openapi.json (./dev.py api sync)",
        tests="scripts/contract/contract-fields.mjs",
        isolation="pure",
    )
    add_test(
        cat,
        "component-unit",
        front_component_unit,
        test_names=True,
        name="Svelte Component Unit Tests",
        desc="UI primitives mounted in jsdom: CalendarMonth grid/states, the generic icons' fallback chain (the attributes of an HTML string's <img>, FallbackImage and SourceIcon walking their sources, LazyImage keeping its placeholder for a picture that never loads), SingleDatePicker typed/calendar seam, TagInput keyboard model, PasswordInput's decorative icon (aria-hidden, inside the field, no test id when the field has none) and its eye button (K-17: named $_(auth.showPassword) or $_(auth.hidePassword) in aria-label and title, in the tab order, no aria-pressed) and PasswordStrength's checklist (each rule's data-passed, a check or a cross by glyph and by shape, nothing for an empty password, the zxcvbn score in data-strength), SimpleSelect keyboard/unavailable states, FxProviderSelect route picker, DataTableColumnFilter filter modes, DataTable sorting/paging/selection/row actions, ScheduledInvestmentEditor schedule payload round trip, ImportWizardModal shell/open-gating/close, TransactionCompareModal outlier judgement and diff highlighting, TransactionFormModal draft seeding (create-mode empty quantity T1-b, duplicate-mode date preservation T3), CompactCashCell decimal typing through the parent prop loop (T1-a), TransactionBulkModal's open lifecycle (lot K3a: a language change keeps the unsaved edits K-4, the slow path opens the Form or the wizard once K-2, a reset keeps the placeholder of an unreadable partner as the hidden half of its pair, Reset all included K-3/K-3b) and the C-46 guard moved from the E2E PC5 (the selection toolbar never offers to merge two imported legs opposite as doubles only, and does offer an exact pair), SyncModalBase run/timeout/retry/session engine and its overwrite warning before Start (C-66: one per active section whose targets already hold stored data, counting only targets, led by the section title only beside another active section, gone once the run starts and back on a fresh open, the sentence in all four catalogues) with the three sync modals handing that data to their sections, with SyncResultRow the one result line the three sync modals share, MeasurePanel measure add/preview/summary table, RegisterCard sign-up validation gate and server-error ladder, DonationPopupModal deliberate absence of every escape hatch, BrokerSharingPanel role ladder and last-owner guard, the five Setting* controls plus SettingsLayout bulk bar, PasswordChangeModal validation and post-success window, SchedulerConfigModal day/time/timezone payload, SchedulerLogModal run outcomes, PreferencesTab theme/language/currency save payloads and the un-rolled-back optimistic apply, ProfileTab edit lock with its discard dialog plus the per-field save/undo/revert ladder, AboutTab system facts, copy-for-issue payload and plugin discovery status, GlobalSettingsTab admin lock, value_type dispatch, 403 ladder and bulk save, FX card/table/editor rendering an absent rate as absent rather than as 0.0000, plus the beta-feedback batch: AssetTable txCount scope badge palette (F15), KpiSection absolute-vs-period ROI separation (F5), ExposureTable/ContributionTable analyzed-row tint (F9), DataTable header tooltips opening upward via a Tooltip probe (F10), the import wizard's report-issue banner (F11), ChangelogModal chapter rendering, clickable search hits and the header update-check delegation (F12/F14) and UpdateAvailableModal show/later/skip (F12/F14), plus the promoted primitives and the risk metric card: KpiMetricBar and KpiDivergingFlowBar proving their defaults still render the dashboard bars unchanged after the move out of dashboard/, and that a non-finite percentage renders 0% instead of having `width: NaN%` rejected by the CSS parser and leaving the fill at its previous width, and RiskMetricCard proving by node identity across a loading flip — the same DOM object before and after — that the value never leaves the DOM and the card cannot shift layout, and RiskCardGrid proving the risk cards are laid out by auto-fit rather than by enumerated breakpoints, and that the column floor stays capped at the container width so a narrow screen stacks the cards instead of cropping them, and the laboratory's historical replay section mounted over a real, observed panel controller: a replay answer discarded three times running is disclosed as risk.errors.answer_discarded while a discard the re-ask recovered from is not, and a keyed replay warning is worded through its catalogue key and values in all four locales instead of the backend's English sentence, and the Settings page as the runtime of the tab registry (plan A3): the bar and the body from SETTINGS_TABS through visibleSettingsTabs, by order, sm:ml-auto from alignEnd alone, props(ctx) spread and kept in step with the auth store, ?tab= applied at the first render without mounting the default body, again on every change and once per value, unknown or hidden ids ignored, and an administrators' tab appearing with the store and taking a pending ?tab=, and the Email settings tab (workstream E, lot E2): off, invalid with the problem and its variable, ready with the hourly budget left or spent, the configuration notices worth a line (not ok, not email.smtp) with their id and severity, the load error (alone on a first read, above the last state and the outcome on a later one), and the test email offered only when ready, even with the shown budget spent (one request at a time: the button disabled, a click refused even before the DOM catches up, and data-busy true without a break from the click to the end of the status read again; outcome sent or failed worded from state and following the language, refusals read as the generated client raises them (AxiosError) and as an ApiError, email.test.sent/failed events without a toast); and the Users tab (lot A6b): UsersTab (both lists at once, data-busy, usage and billing link, the limit banner, the invite button's reasons, the rows' actions and their disabled reasons, confirmations, events, reloads, errors), LinkShare (prefill, the debounced address check, copy, the extra-action registry), InviteDialog, ResetLinkDialog and AccountDeletionDialog (the preview, deactivate first, the typed username, error codes), ProfileTab through that dialog; and the Security tab (lot A8b): the store it is given asked once on mount (ensureLoaded, never the generated client), data-status, the loading placeholder, one finding per attention finding (most severe first, the browser's warning after the server's, its message with its values, its severity in words, the link to where it is fixed), all clear only with nothing listed, the passed checks in a details counting them, check again disabled while it runs with the last findings kept, the load-error banner (role alert) with retry and the last findings under it, colour roles only, its words in the four catalogues, and the standard Button (project 85: tap, long press, mouse rest, Tab, off with a reason or busy, the one name at a time), CloseButton, Tooltip's external-target mode, a long press on a row control left to the control (D6) and the harness's aria-disabled matchers, the first components moved to Button (BTN-2a: DocsLink as an inline link-muted Button with its sizes, display and localized page; OrderableList's arrows named, the edge one aria-disabled and its click dropped), the origin of a row menu (a finger's long press: finger, left-above; a mouse right click and the ⋮: pointer) and a finger's Copy cell / Copy row (the screen's text, privacy masks kept, the row tab-joined, table.cell.copied / table.row.copied / table.copy.failed, no text selection on rows while touching), the choropleth with ECharts recorded (one world file for every map, two presses on a country report its ISO A3, the country a caller points at highlighted without a redraw) and the allocation chart and table pointing at each other (the row under a mouse, never a finger; reveal opens, flashes and scrolls to a bucket's row)",
        tests="src/lib/components/ui/date/CalendarMonth.test.ts",
    )
    add_test(
        cat,
        "static-demo-unit",
        front_static_demo_unit,
        test_names=True,
        name="Static Demo Unit Tests",
        desc="The static demo (project 32): the late clock and the moved dates, which recorded answers a question asks for and what of them it shows, the list routes read entry by entry, the writes kept in the page and the ones refused, the first script of the page, no trace of the demo in another build, and the recorder's comparison with the live app",
        tests=STATIC_DEMO_UNIT_TEST_PATHS,
    )
    add_test(
        cat,
        "onboarding-component-unit",
        front_onboarding_component_unit,
        test_names=True,
        name="Onboarding Component Unit Tests",
        desc="Isolated welcome, replay, coachmark, header and import-guide behavior",
        tests=(
            "src/lib/features/onboarding/components/OnboardingCoachmark.test.ts",
            "src/lib/features/onboarding/components/OnboardingIntroScene.test.ts",
            "src/lib/features/onboarding/components/OnboardingReplaySection.test.ts",
            "src/lib/features/onboarding/components/WelcomeForm.test.ts",
            "src/lib/features/onboarding/components/WelcomePage.test.ts",
            "src/lib/features/onboarding/components/WelcomePage.legal.test.ts",
            "src/lib/features/onboarding/components/DeferredAppPopups.test.ts",
            "src/lib/features/onboarding/components/OnboardingBootstrapBlock.test.ts",
            "src/lib/features/onboarding/onboardingRouteSettlement.test.ts",
            "src/lib/features/assets/AssetModal.test.ts",
            "src/lib/features/brokers/BrokerModal.test.ts",
            "src/lib/features/fx/FxPairAddModal.test.ts",
            "src/lib/components/layout/Header.test.ts",
            "src/lib/features/settings/tabs/PreferencesTab.test.ts",
            "src/lib/features/transactions/import/ImportWizardModal.test.ts",
        ),
    )
    add_test(cat, "settings", front_settings, name="Settings Tests", desc="User preferences, global settings (admin)", prereq="Login working", tests="settings.spec.ts")
    add_test(cat, "files", front_files, name="Files Tests", desc="Files page, tabs, URL filters", prereq="Login working", tests="files.spec.ts")
    add_test(
        cat,
        "files-backup",
        front_files_backup,
        name="Files Backups Tab E2E",
        desc="Files page Backups tab (lot FB-24), desktop: an administrator has files-tab-backup and ?tab=backup opens files-backup-panel (the section open without a fold button, the list read, the clean-up settings, none of the static tab's controls; the tab is remembered), a regular user has no tab and ?tab=backup (or a remembered backup tab) opens the static tab; a backup made through the API appears in backup-list as the row of its job id with the first twelve characters of its SHA-256 after the page's refresh, its download hands the browser that job's archive (backup.download.started) and its delete removes the row (backup.deleted, the job gone from the server); the clean-up settings are read, changed to a value that deletes nothing, saved (backup.cleanup.saved) and put back; at 375 px in French the kept backups' header (Settings, Backup tab) and the Files page header keep their title and hold every button inside them (FBKF-006). Serial (one backup at a time per instance, two global settings written)",
        prereq="Admin and regular test users created",
        tests="files-backup.spec.ts",
    )
    add_test(
        cat,
        "files-storage",
        front_files_storage,
        name="Files Storage Bar E2E",
        desc="Files page storage bar (lot FB-29), desktop: an administrator has storage-bar, read (data-state ready) and in a recognised data-mode, above the tab bar, on the static, brim and backup tabs; a regular user does not; a backup made through the API makes the storage-segment-backups data-bytes grow (and hold at least the archive's size) when the page's refresh button reads again; the limit editor shows the limit in force, saves a limit (storage.limit.saved with limit_mb, the bar turns to data-mode limit, the server holds it), takes it away with 0 and puts the original back. Serial (one backup at a time per instance, the size of backups/ read before and after, one global setting written)",
        prereq="Admin and regular test users created",
        tests="files-storage.spec.ts",
    )
    add_test(
        cat,
        "chart-line-shape",
        front_chart_line_shape,
        name="Chart Line Shape Tests",
        desc="Line shape of every chart (segments, steps, smooth curve): the welcome page example, Settings Preferences, the asset detail chart settings",
        prereq="Login working, populated DB",
        tests="chart-line-shape.spec.ts",
    )
    add_test(
        cat,
        "chart-comparison-axis",
        front_chart_comparison_axis,
        name="Chart Comparison Axis Tests",
        desc="With All, the asset and FX detail charts start on the older of the page's series and its comparison (the page's own line empty until its first day, the percentage view from each line's first price); a comparison that starts years later leaves the chart as it was",
        prereq="Login working, populated DB",
        tests="chart-comparison-axis.spec.ts",
    )
    add_test(
        cat,
        "chart-tooltip-days",
        front_chart_tooltip_days,
        name="Chart Tooltip Days Tests",
        desc="Issue #63: every chart with a time axis opens its tooltip on the day under the pointer (a served day, at two widths, with steps) and reaches its newest and oldest day, at the edge of the plot and a little outside it",
        prereq="Login working, populated DB",
        tests="chart-tooltip-days.spec.ts",
    )
    add_test(
        cat,
        "files-pdf-offline",
        front_files_pdf_offline,
        name="Files PDF Offline Tests",
        desc="The PDF preview without internet (1.2 gap 7): every origin but the lane's refused and every browser request recorded from before the first navigation; signed in through the API as an ordinary member, a one-page Latin PDF (Helvetica, not embedded) uploaded and previewed from the Files list reaches file-preview-pdf data-state=ready with not one request to another origin; positive controls: the engine's worker fetched /_app/immutable/assets/pdfium.<hash>.wasm from the lane (GET, 200), every viewer fallback font asked for is a 200 from the lane, a jsDelivr probe from the page is refused and recorded",
        prereq="Test users created (TEST_USER an ordinary member)",
        tests="files-pdf-offline.spec.ts",
    )
    add_test(cat, "files-uploader", front_files_uploader, name="Files Uploader Tests", desc="Uploader URL/list-grid/reload parity, unknown/null identities and avatar geometry with synthetic APIs", tests="files-uploader.spec.ts")
    add_test(
        cat,
        "support-copy-and-go",
        front_support_copy_and_go,
        name="Support Copy And Go Tests",
        desc="Icon-to-dialog, fixed public clipboard payload, native blank-tab reservation, safe navigation and denied-copy cleanup; a refused secure write falls back once to the legacy copy, which fails explicitly because opening the share tab already consumed the click's user activation (known limit)",
        tests="support-copy-and-go.spec.ts",
    )
    add_test(
        cat,
        "header-scroll",
        front_header_scroll,
        name="Header Scroll Tests",
        desc="Desktop/mobile document-scroll geometry, retained layout, menu pins and reduced motion with synthetic APIs; a mouse click on a header control leaves the header free to hide, keyboard focus pins it; signed out, the sign-in page's top bar (auth-page-controls) is fixed on desktop and, on a phone, scrolls away with the page instead of covering the card (T-8b)",
        tests="layout/header-scroll.spec.ts",
    )
    add_test(cat, "document-title", front_document_title, name="Document Title Tests", desc="No page changes the tab title: direct landing on every main page and a tool page, sidebar hops in one runtime, a Files query change", prereq="Test users created", tests="layout/document-title.spec.ts")
    add_test(
        cat,
        "theme-roles",
        front_theme_roles,
        name="Theme Roles Tests",
        desc="Colour roles as the browser resolves them, in light and in dark (a probe element per role, never a hex), a positive control first (the probe resolves, the two themes differ, the page is drawn in the theme set): (a) signed out on /, the login card in relief (--lf-border-raised, in dark its own colour and proof that the legacy rounded-container rule of app.css exempts it), the username field's border at rest and in focus, its text and its placeholder (proof that the legacy input rule exempts it), the primary action; on desktop the username and password fields under the pointer (--lf-border-input-hover, D-T18) and focused there (--lf-focus beats the hover); the register card's password requirements once every rule passes (the box on --lf-surface-panel with a --lf-border-subtle border, each rule's ✓ in --lf-success and its text in --lf-text-secondary); the forgot-password card in relief, its terminal box on --lf-terminal-bg with a --lf-terminal-border border, its commands in --lf-terminal-prompt and its comment lines in --lf-terminal-comment (Q6); (b) signed in as TEST_USER on /dashboard, --lf-surface-app resolving to --lf-surface-page, the app shell on --lf-surface-app; the green sidebar from its own roles (D-T17): on --lf-surface-bar in --lf-bar-text with no right border (D-T23), its logo block with no surface of its own and its text in --lf-on-brand, its active item (nav-dashboard, whose href is the page on view) on --lf-bar-active-bg in --lf-bar-active-text with a --lf-bar-indicator left border, an inactive item (nav-settings, read at rest) in --lf-bar-text, its connection-security line once the server has answered (the icon in the bar's status role of the level: secure --lf-bar-success, local --lf-bar-warning, insecure --lf-bar-danger; the label in --lf-bar-text), and a sidebar item reached by Tab drawing a solid --lf-bar-focus ring; the neutral header from the page's roles (D-T23): on --lf-surface-header with a --lf-border-subtle bottom border, theme-toggle in --lf-text-secondary, the donation link in --lf-donate, on mobile the burger in --lf-text-primary, and a header control reached by Tab drawing a solid --lf-focus ring; (c) in dark, the negative control: a probe container in the page content without a role utility still takes the remap's structural border (var(--theme-border-primary)), its twin with one escapes it (--lf-border-subtle), while the language menu opened over the page draws --lf-surface-card with a --lf-border-raised border; (d) signed out on /, the login background (AnimatedBackground) on --lf-surface-page, its three waves (rendered after mount, waited for) each a gradient with a stop in its own --lf-art-hill-N in DOM order and no opacity on top, its three chart lines stroked in --lf-art-line, and in dark none of the retired literals (#11151c, #00ff9a, #4ade80) drawn again — workstream T, steps T-2, T-3, T-5, T-8 and T-8b (decisions D-T17, D-T18, D-T23)",
        prereq="Test users created (TEST_USER grandfathered on onboarding)",
        tests="layout/theme-roles.spec.ts",
    )
    add_test(
        cat,
        "pac-allocator-real",
        front_pac_allocator_real,
        name="PAC Allocator Real-Data Tests",
        desc="The PAC allocator (beta) end to end on real data (1.2 gap 3): a disposable account holds two priced positions and cash in its own broker; the Tools hub opens the planner (tool code read from the catalogue), «copy from LibreFolio» brings the broker's cash, the positions with their stored prices and their current distribution as the targets, a budget is typed and «Calculate plan» runs the real engine; the tool's own request carries the copied facts, its answer is a proven optimum, and the screen prints it — run state, result state and proof the answer's, per Asset the value after the plan, the ideal value and the signed gap, per order the amount and the fee, on sign and digits at the currency's minor unit — within the budget",
        prereq="Populated DB + test users (registration enabled)",
        tests="pac-allocator-real.spec.ts",
    )
    add_test(
        cat,
        "rebalancer-invest-only",
        front_rebalancer_invest_only,
        name="Rebalancer Invest-Only Real-Data Tests",
        desc="The portfolio Rebalancer, «Invest only», end to end on real data (S6 of lot T1a, project 67): a disposable account holds two priced positions and a fifth of its wealth in cash in its own broker, one position above the target typed; the Tools hub opens the Rebalancer (tool code read from the catalogue by its interface), «copy from LibreFolio» brings the broker's cash and the positions with their quantities and stored prices, the targets are typed and «Calculate plan» runs the real engine; the request carries the strategy invest_only, the positions with their quantities and no cost basis, the default fidelity «Balanced»; the answer buys only (no sell row, no position reduced, the overweight one still above its target), and the screen prints it — per row of the allocation before, target and after as weights and values and the signed gap, the key figures, per order the amount and the fee, no order beyond the answer's — on sign and digits at the currency's minor unit",
        prereq="Populated DB + test users (registration enabled)",
        tests="tools/rebalancer-invest-only.spec.ts",
    )
    add_test(
        cat,
        "rebalancer-plans",
        front_rebalancer_plans,
        name="Rebalancer Plans Real-Data Tests",
        desc="The portfolio Rebalancer, «Invest only», end to end on real data (S10-S13 and S16 of lot T1a, project 67), each test with its own account, Brokers and manual Assets copied from LibreFolio: cash with a target is an entry with a weight and a maximum, on the wire and on the result row; money on one Broker and a purchase allowed only on another give one transfer numbered before it; a dollar Asset bought with euros gives one numbered conversion at the rate typed in the draft; cash too small to pay an order and its fee gives «nothing to do» with no order or step; a custom fidelity sends its lambda, and a zero or empty field stops «Continue»",
        prereq="Populated DB + test users (registration enabled)",
        tests="tools/portfolio-rebalancer.spec.ts",
    )
    add_test(
        cat,
        "broker-operating-profile",
        front_broker_operating_profile,
        name="Broker Operating Profile From The Rebalancer Tests",
        desc="«Save to broker profile» from the Rebalancer's Broker editor, read back through the Broker's API (S15 of lot T1a, project 67): on a Broker with rules in euros and dollars a new euro purchase fee is announced as updated, written, and the dollar rule stays as it was; on a Broker with no profile the euros are announced as created and written",
        prereq="Populated DB + test users (registration enabled)",
        tests="tools/broker-operating-profile.spec.ts",
    )
    add_test(
        cat,
        "rebalancer-sales",
        front_rebalancer_sales,
        name="Rebalancer Sales Real-Data Tests",
        desc="The portfolio Rebalancer, «Invest and sell», end to end on real data (S7, S18 and S19 of lot T1b, project 67), each test with its own account, Broker and three held manual Assets, no cash: the loss is sold before the gain and the figures on screen are the answer's; the tax step appears only with «Invest and sell», starts at 26 % and «Apply to all…» reaches every Asset; losses of earlier years are sent for the Broker and shown used.",
        prereq="Populated DB + test users (registration enabled)",
        tests="tools/rebalancer-sales.spec.ts",
    )
    add_test(
        cat,
        "rebalancer-limits-banner",
        front_rebalancer_limits_banner,
        name="Rebalancer Limits Banner Real-Data Tests",
        desc="The portfolio Rebalancer, «No solution with these limits», end to end on real data (S8 of lot T1a, project 67): a disposable account holds two priced positions and cash in its own broker, copied from LibreFolio; on the Targets step the broker's cash becomes a target entry of its own and every entry gets limits whose maxima sum below the wealth, under «Invest only»; the request carries the limits typed, per entry and side, as an amount or a share; the answer is a proven «no solution» (ready_infeasible) naming every limited entry; the banner says the limits are the cause, lists one line per limited entry of the request with its minimum and maximum exactly where the request has them, and its «go to» leads back to the Targets step; the same draft with the limits cleared has a plan and no such banner",
        prereq="Populated DB + test users (registration enabled)",
        tests="tools/rebalancer-limits-banner.spec.ts",
    )
    add_test(
        cat,
        "rebalancer-phone-layout",
        front_rebalancer_phone_layout,
        name="Rebalancer Phone Layout Tests",
        desc="The portfolio Rebalancer on a phone at 375 px (S9 of lot T1a, project 67): a disposable account per test with a wide seed (long Asset names, amounts of six digits, the broker's cash as a target entry, a minimum and a maximum on every entry); on the Targets, Strategy and Review steps and on the «Invest only» plan the page never scrolls sideways, every table lies inside the page, the tables that fit keep fitting their card and the wide ones («Maximum acceptable cost», the allocation, the orders, the balances per broker) scroll inside their card, not the page; on the Assets step of the Rebalancer and of the PAC the search and its help take the row and «Your Assets» and «Manual Asset» sit under it half and half across the row",
        prereq="Populated DB + test users (registration enabled)",
        tests="tools/rebalancer-phone-layout.spec.ts",
    )
    add_test(
        cat,
        "rebalancer-position-gain",
        front_rebalancer_position_gain,
        name="Rebalancer Position Gain Real-Data Tests",
        desc="The portfolio Rebalancer (PN §9.10 of release 1.5): a disposable account holds a dollar Asset bought at 80 and quoted at 100 plus dollar cash in its own broker, the plan is valued in euros; cash and position are copied from LibreFolio and the test stops on the Assets step, never opening the FX step: the preview carries the EUR/USD rate read on that step and the unrealized gain on screen is the preview's own figure, signed and positive, with no reason left to show",
        prereq="Populated DB (mock EUR/USD rates) + test users (registration enabled)",
        tests="tools/rebalancer-position-gain.spec.ts",
    )
    add_test(
        cat,
        "planner-pause",
        front_planner_pause,
        name="Planner Pause Tests",
        desc="The planner's pause (lot PN-P3 of release 1.5) on the portfolio Rebalancer: a disposable account, the draft copied from LibreFolio and the plan computed by the real engine, whose answer the page receives on a stream the test holds open, as a round not proven; «Keep searching» sends its answer, the panel of the second round keeps the plan and its margin, and the round's result takes its place with its two rounds; «This is fine» sends its answer, closes the stream and leaves the plan on screen with the focus on its title; at 375 px neither the pause nor the panel scrolls the page sideways and both buttons are reached and pressed from the keyboard",
        prereq="Populated DB + test users (registration enabled)",
        tests="tools/planner-pause.spec.ts",
    )
    add_test(
        cat,
        "pac-phone-layout",
        front_pac_phone_layout,
        name="PAC Allocator Phone Layout Tests",
        desc="The PAC allocator on a 375 px screen (Y-9): the Targets and Review steps fit the card, measured as the sideways overflow of every table of the step and of the page (0 px), on the gallery's draft; a screenshot of each step is attached",
        prereq="Populated DB + test users",
        tests="pac-phone-layout.spec.ts",
    )
    add_test(
        cat,
        "changelog-locale",
        front_changelog_locale,
        name="Changelog Locale Tests",
        desc="The changelog modal opened from the sidebar version: in the Italian UI each chapter is Italian when the repository's CHANGELOG.it.md translates it and English with the Italian not-translated pill otherwise; in the English UI every chapter is English with no pill (content-agnostic, desktop, lot CL). One window for every entry point (A-CL1): the version in Settings → About opens the sidebar's window, in the same element, never one inside the tab (E2); in the Italian UI, the window closed while its translation chunk is held at the network shows the translated chapters, not «loading», when reopened from About once the chunk has loaded (E1)",
        prereq="Test users created",
        tests="layout/changelog-locale.spec.ts",
    )
    add_test(
        cat,
        "toolbar-width-sweep",
        front_toolbar_width_sweep,
        name="Toolbar Width Sweep",
        desc="The five PageToolbar bars (assets list and detail, dashboard, broker detail, FX list) swept 1700 → 320 px every 10 px in English, French, Italian and Spanish: no box past its bar, no sideways page scroll, every violation in one table per bar and language; then the Assets Active/Inactive pill from 390 to 320 px in the same four languages, both labels whole inside it and Search still usable beside it (K step 13, item 5; lot 51)",
        prereq="Populated DB + test users",
        tests="layout/toolbar-width-sweep.spec.ts",
    )
    add_test(
        cat,
        "dropdown-placement",
        front_dropdown_placement,
        name="Dropdown Placement",
        desc="The toolbars' fixed dropdowns on the one placement engine, measured on desktop and mobile: the pager's page-size menu near the window's bottom edge opens 4 px above its trigger, the dashboard broker filter near the top 4 px below, both at least 8 px inside every viewport edge; an option click keeps the broker filter open, an outside click closes both (lot FS-P1)",
        prereq="Populated DB + test users",
        tests="layout/dropdown-placement.spec.ts",
    )
    add_test(
        cat,
        "app-start-auth",
        front_app_start_auth,
        name="App Start Auth",
        desc="Only a 401 signs out: a GET /auth/me silent past 5 s shows the server-unreachable panel on the requested page instead of leaving it, and its late answer loads that page; signed out, an app page goes to /?redirect=<path+query> and signing in there lands on it; a 401 mid-session goes to the login carrying the page it happened on (K step 19)",
        prereq="Populated DB + test users",
        tests="layout/app-start-auth.spec.ts",
    )
    add_test(
        cat,
        "connection-security",
        front_connection_security,
        name="Connection Security Indicator",
        desc="The sidebar's connection indicator from the browser's view and the server's (GET /system/connection): secure on localhost, local network on a mapped .lan name, uncertain on a public name the server sees as local, not secure with the menu dot when the server sees a public source; details, docs link (plan 36); for an administrator, the security dot of the checks on the line and on the burger, its count and severity, the link to Settings › Security (N69-1, ADOT-E-01…05)",
        prereq="Populated DB + test users",
        tests="layout/connection-security.spec.ts",
    )
    add_test(
        cat,
        "docs-offline-math",
        front_docs_offline_math,
        name="Docs Offline Math",
        desc="The documentation draws its formulas without internet: on a nested page in English and its Italian twin a folder deeper, every origin but the lane's refused, lib-loader.js loads MathJax from the site's root (/mkdocs/javascripts/vendor/mathjax/tex-mml-chtml.js, 200), every formula gets its mjx-container, every MathJax font is a 200 from the site's copy (vendor/mathjax/output/chtml/fonts/woff-v2/) with at least one MJX face loaded and none in error, MathJax is never asked of another origin (jsDelivr included), and mathjax.js raises no typesetPromise page error (M-19, batch 25)",
        prereq="Docs site built with the MathJax copy and its fonts (dev.py cache js, then dev.py mkdocs build)",
        tests="layout/docs-offline-math.spec.ts",
    )
    add_test(
        cat,
        "docs-offline-mermaid",
        front_docs_offline_mermaid,
        name="Docs Offline Mermaid",
        desc="The documentation draws its diagrams without internet: on a page with a default-layout diagram and one whose frontmatter asks for layout: elk (ELK from the site's own copy too, javascripts/vendor/mermaid-layout-elk/), every origin but the lane's refused, the template writes the site's own pinned Mermaid copy before Material's bundle (/mkdocs/javascripts/vendor/mermaid/mermaid.min.js, 200), Material's rendered SVG is visible with nodes and is not Mermaid's error drawing, no source block is left as code, and neither cdn.jsdelivr.net nor unpkg.com is ever requested (H6-3, M-22)",
        prereq="Docs site built with the Mermaid copy (dev.py cache js, then dev.py mkdocs build)",
        tests="layout/docs-offline-mermaid.spec.ts",
    )
    add_test(
        cat,
        "docs-diagram-zoom",
        front_docs_diagram_zoom,
        name="Docs Diagram Zoom",
        desc="A Mermaid diagram of the documentation opens full screen (H6-4): Material's closed shadow root is opened by diagram-zoom.js (attachShadow patch, written in <head> ahead of Material's bundle); every diagram is a focusable button with a label in the page's language (English, Italian); a click opens a flowchart and a sequence diagram in a dialog; the wheel zooms around the pointer (the point under it stays still), + and - zoom, 0 and a double click fit; a drag pans without closing, a click on the diagram keeps it open, a click on the backdrop closes; Esc closes and the focus returns to the diagram; Enter and Space open, Tab and Shift+Tab stay on the four buttons and wrap; light and dark, the stage takes the page's background of that scheme and the diagram still opens after the palette toggle; every request to another origin refused and none made, no console or page error",
        prereq="Docs site built with the script and the stylesheet (dev.py mkdocs build)",
        tests="layout/docs-diagram-zoom.spec.ts",
    )
    add_test(
        cat,
        "docs-diagram-colours",
        front_docs_diagram_colours,
        name="Docs Diagram Colours",
        desc="The documentation's diagrams wear the app's colours (GR-10), read from what the browser paints, in the light and the dark theme: on seven pages (flowcharts, sequence diagrams, an ER diagram, two XY charts) every fill, stroke and text is one of a short list of roles of lf-tokens.css, and no diagram is Mermaid's error drawing; each of lf-ok, lf-no, lf-warn and lf-main gives its box its own fill, border and label colour (lf-main thick), a box with no name is neutral; a control proves the reading sees a foreign colour; the palette toggle recolours the drawing that is there without drawing it again; the copy enlarged by diagram-zoom.js has the colours of the page. Callouts (GR-11): each of the theme's twelve types, every name the guide's pages write, an unknown name and a <details> with none takes tint, border, icon and arrow from the roles of its meaning, open and closed, on the boxes of two real pages too, and the halo of a focused one takes its tint. Home page: the version dates of the download box, drawn from invented data, are not faded",
        prereq="Docs site built from these sources (dev.py mkdocs build)",
        tests="layout/docs-diagram-colours.spec.ts",
    )
    add_test(
        cat,
        "docs-search-language",
        front_docs_search_language,
        name="Docs Search Language",
        desc="The documentation's search by language (DOC-2, route B), written red-first and run in a slot: on the home page of each language (it, fr, es, en) a search for «sharpe» finds pages of that language only, from that language's own index (search_index.<lang>.json answered 200, the full search_index.json never fetched), with the toggle in the search dialog there and unchecked; on the Italian page the toggle reloads the page with the query kept and checked, results in all four languages and the full index; the toggle off again goes back to Italian only from the Italian index; the stored preference holds on the French home page",
        prereq="Docs site built after the hook and the script are in (dev.py mkdocs build): search/search_index.<lang>.json and javascripts/search-language.js in the site",
        tests="docs/search-language.spec.ts",
    )
    add_test(
        cat,
        "docs-shared-nav",
        front_docs_shared_nav,
        name="Docs Shared Navigation",
        desc="The documentation's shared menu in the browser (lane 84, lots D and E), on the English and the Italian page of user/fx/: the page as the lane serves it is the shrunk one (data-lf-nav, links standing for groups), the lane answers the language's menu file javascripts/nav/nav.<lang>.<hash>.js 200 and immutable, and the page ends with no such link left: each is the group it replaced, its first page the one the link led to, the groups of the page's own branch open and the current page the one active link; a group put back starts indeterminate (md-toggle--indeterminate: shown expanded, as navigation.expand draws a group outside the page's branch), on a desktop the first click on its label folds it and the second opens it with its first page on screen, on a phone (drawer) the first click opens it; both Playwright projects (desktop, mobile) run; from the Italian page every menu link to the developer manual leads to /developer/ (never /it/developer/), the page it reaches is English with a read-only language selector that does not open and the stored language still Italian; an old /it/developer/ address ends on the English page with its query and anchor; every origin but the lane's refused, no console or page error",
        prereq="Docs site built after the shared_nav, developer_english_only and minify_html hooks and nav-enhance.js are in (dev.py mkdocs build)",
        tests="docs/shared-nav.spec.ts",
    )
    add_test(
        cat,
        "page-policy",
        front_page_policy,
        name="Page Policy",
        desc="The page policy of H-42, enforced by every lane since H-55 v2 (security_headers.py): each main document read as the browser got it, exactly one Content-Security-Policy field with object-src 'none', base-uri 'self', form-action 'self', and frame-ancestors 'self' with X-Frame-Options SAMEORIGIN, 'self' and the listed origins without it, or absent with the protection off; a page on another port of the lane's host name frames the app and signs in when the lane allows it, and is refused otherwise (PV-F1), with service workers blocked; positive controls on the sign-in page (a <base>, a form aimed at another origin and an <object> each raising an enforced violation, nothing else); the documentation with its search, the PDF viewer and the Dashboard with no enforced violation",
        prereq="Docs site built (dev.py mkdocs build), populated DB + test users (TEST_USER with no onboarding due)",
        tests="layout/page-policy.spec.ts",
    )
    add_test(
        cat,
        "unknown-address",
        front_unknown_address,
        name="Unknown Address",
        desc="FB-23: an address the web app does not know (the SPA fallback renders its 404 view) leaves by itself: signed in it ends on /dashboard, signed out on the login, and the error card (data-testid error-page) is no longer on screen",
        prereq="Populated DB + test users",
        tests="layout/unknown-address.spec.ts",
    )
    add_test(
        cat,
        "page-back-arrow",
        front_page_back_arrow,
        name="Page Back Arrow",
        desc="B-6: Brokers, Transactions, Assets and FX draw a back arrow only after an in-app link (Brokers → a broker → view in Transactions: the arrow returns to the broker with its period); none on a typed address, none from the sidebar even from deep inside the app, none once the arrow itself returned to the section root",
        prereq="Populated DB + test users",
        tests="layout/page-back-arrow.spec.ts",
    )
    add_test(
        cat,
        "api-docs",
        front_api_docs,
        name="API Docs",
        desc="H-55 R5: /api/v1/docs (Swagger UI) and /api/v1/redoc as the lane serves them (test mode turns them on): 200 text/html with one Content-Security-Policy field (script-src 'self' https://cdn.jsdelivr.net, worker-src 'self' blob:, connect-src 'self', the trio, frame-ancestors iff frame protection); the only requests leaving the lane are GETs to the pinned jsDelivr files, each 200, none to Google Fonts or validator.swagger.io; the library draws the API from /api/v1/openapi.json with no enforced CSP violation; a changed Swagger bundle is refused by its SRI hash",
        prereq="Internet access to cdn.jsdelivr.net (the render tests fail naming it); populated DB + test users",
        tests="layout/api-docs.spec.ts",
    )
    add_test(
        cat,
        "csp-collector",
        front_csp_collector,
        name="CSP Collector",
        desc="H-43 and H-55 v2: the collector of Content-Security-Policy violations of e2e/fixtures/playwright.ts (e2e/fixtures/csp.ts, e2e/csp-baseline.json, F1 only): its pure logic and a reading of a policy with an accept table and refusals; on any lane, the enforced header of every page of the build and /dashboard directive by directive (hashes read from the build, connect-src by profile, frame-ancestors iff frame protection), the report-only one where present, the trio alone on /mkdocs, no policy or frame-ancestors alone on an API answer; the sign-in and offline pages under the server's own policy with no violation, the global probe blocked and known by F1 alone; an injected inline script blocked, recorded, noted in sessionStorage and told in one console line",
        prereq="Populated DB + test users",
        tests="layout/csp-collector.spec.ts",
    )
    add_test(
        cat,
        "login-reuse",
        front_login_reuse,
        name="Login Reuse",
        desc="Project 71 steps 3.14-3.15 (D7): login() annotates every test with login-path (form) and login-ms (its milliseconds), which Playwright's JSON report carries per test",
        prereq="Populated DB + test users",
        tests="layout/login-reuse.spec.ts",
    )
    add_test(
        cat,
        "js-coverage-sink",
        front_js_coverage_sink,
        name="JS Coverage Sink",
        desc="Project 71 step 3.6: the worker's JS coverage sink (e2e/fixtures/js-coverage-sink.ts) and the stopwatches of the E2E coverage collection, all pure: with a write every two tests the sink returns the merge and write times (the second add has a write time, the first none), a record has exactly evaluate_ms, payload_bytes, merge_ms, flush_ms, rss_mb and heap_mb, the log appends one JSON line per test to coverage-js/timing/worker-<index>-<pid>.jsonl, only LF_COV_TIMING=1 turns them on and the size is counted in bytes",
        prereq="Frontend build + test users",
        tests="layout/js-coverage-sink.spec.ts",
    )
    add_test(
        cat,
        "cloud-smoke",
        front_cloud_smoke,
        name="Cloud Smoke (managed lane)",
        desc="H-43: CLOUD_SMOKE_SPECS (sign-in, page policy, CSP collector, dashboard, risk, asset modal, transactions, BRIM import, files, brokers, security and users settings, AI Export) on desktop, on a lane started with --lane-setting LIBREFOLIO_PROFILE=managed (refused otherwise): frame protection and the report-only policy for real, the collector failing on any violation e2e/csp-baseline.json does not know",
        prereq="--lane-setting LIBREFOLIO_PROFILE=managed; populated DB + test users",
        tests=CLOUD_SMOKE_SPECS,
        named_only=True,  # refused on a self-hosted lane, the default; every spec it runs has an action of its own
    )
    add_test(
        cat,
        "datatable-mobile",
        front_datatable_mobile,
        name="DataTable Mobile Pinned Columns",
        desc="At 390 px, read-only on seeded data, on Transactions (stickyActions false) and the Files static list (sticky actions): scrolled half an actions cell short of the far right, the actions header sits over its row's actions cell and both end with the table; the selection header and cell have scrolled out past the scroll area's left edge; and, the scroll area bounded to the header and two rows and scrolled down, every header cell stays on its top while the body passes under (Y7, D-Y17; needs the dt-scroll / dt-select-* / dt-actions-* test ids); and the message of an empty Transactions table lies inside the scroll area at both ends of its sideways scroll",
        prereq="Populated DB + test users",
        tests="layout/datatable-mobile.spec.ts",
    )
    add_test(
        cat,
        "phone-no-hscroll",
        front_phone_no_hscroll,
        name="Phone No Sideways Scroll",
        desc="At 375 px, read-only on seeded data: the Dashboard, Brokers, a broker, Assets, an asset, FX, an FX pair, Transactions, Files and Settings do not scroll sideways, and neither do the transaction window (view and new), the import window, the relink-events window and the new asset, broker and FX-pair windows; a box that ends past the edge is named in the failure, containers that scroll or clip on purpose and fixed popups are out of the measure, and a box hung past the edge on purpose must come back by name (81 U22)",
        prereq="Populated DB + test users",
        tests="layout/phone-no-hscroll.spec.ts",
    )
    add_test(
        cat,
        "button-lab",
        front_button_lab,
        name="Button Lab (standard button)",
        desc="Project 85, BTN-0, on the debug-only /button-lab, no API and no data: on mobile, a finger through Chromium CDP Input.dispatchTouchEvent — a long press on an icon shows its name and logs no action, a tap acts; a long press on a button inside a table row shows the button's name and leaves lab-selection alone (D6) while a long press on a cell of the row selects it; a tap on a button off with a reason shows the reason and logs no ERROR (each absence behind a tap on another icon that must land in the log first); on desktop, a click acts and no name shows for 700 ms after it while the pointer stays (leaving and coming back shows it), a mouse rest shows an icon's name; on mobile too, a button's name is a compact box (< 288 px, the widths of a name, a name with its reason and a help annotated), a finger's row menu (Chromium's own long-press contextmenu, or one dispatched at the point while the finger is down, annotated) opens left of the finger and above it near the row's right end and centred near its left end, and ends with Copy cell then Copy row after every row action, Copy row publishing table.row.copied; on desktop, a right click opens a pointer's menu at the click with no copy item, and the auto buttons' words show at a 900 px box and hide at 240 px (data-labels, the toolbar's showActionLabels); BTN-2·0 on desktop: a cut word (truncate) shows its name on a rest, a chip and a coloured ghost act, a ButtonGroup segment toggles aria-pressed, a disclosure toggles aria-expanded and its details",
        prereq="A debug frontend build (dev.py server --test builds one)",
        tests="layout/button-lab.spec.ts",
    )
    add_test(
        cat,
        "datatable-resize",
        front_datatable_resize,
        name="DataTable Column Resize",
        desc="Read-only on seeded data. The contract: a drag of a column's resize handle (found by cursor: col-resize under the title cell's right edge, pressed at its centre) by Δ px changes the column's drawn width by Δ ±4 px. Files static list (tableLayout auto), by mouse: at 1280 px the File name column +80 then -40 px; at 390 px, where the table is wider than its box and draws every column at its minimum, +60 px, and the table's scroll width grows by as much (a resized column keeps its width as min-width, so the other columns are not squeezed back). Control: the Transactions Date column (fixed layout, table wider than its dt-scroll area) by mouse, +80 then -40 px. The input path alone, independent of the layout: at 390 x 844 with isMobile and hasTouch, a finger (Chromium CDP Input.dispatchTouchEvent: touchStart on the handle's centre, touchMove in 6 steps, touchEnd) drags the Date handle +60 px on that fixed table (Y7, C-62, D-Y18)",
        prereq="Populated DB + test users",
        tests="layout/datatable-resize.spec.ts",
    )
    add_test(cat, "files-destructive", front_files_destructive, name="Files Destructive Tests", desc="Single + bulk file delete, confirm/cancel, delete failure, BRIM delete + empty state (disposable rows, self-restoring)", prereq="Login working", tests="files-destructive.spec.ts")
    add_test(cat, "select", front_select, name="Select Components Tests", desc="SimpleSelect, SearchSelect, keyboard nav", prereq="Login working", tests="select-components.spec.ts")
    add_test(
        cat,
        "press-no-select",
        front_press_no_select,
        name="Press No-Select Tests",
        desc="85 testlist 02/12 item 2.6, phone 390 px: the computed user-select and -webkit-user-select are none on a TabBar tab (Files), a SearchSelect option and a FxProviderSelect route row (FX add pair, stubbed providers), an AssetPickerPanel row (Dashboard Risk benchmark, an owned asset) and the AssetPickerModal tabs (new broker icon); a standard Button on each screen is the control. Nothing saved",
        prereq="Login working",
        tests="press-no-select.spec.ts",
    )
    add_test(cat, "image-crop", front_image_crop, name="Image Crop & Media Tests", desc="ImageEditModal, AssetPicker, FileGrid, avatar", prereq="Login working", tests="image-crop.spec.ts")
    add_test(cat, "utilities", front_utilities, name="Utilities API E2E", desc="Currencies, countries, sectors API", prereq="Login working", tests="utilities.spec.ts")
    add_test(cat, "onboarding-tour", front_onboarding_tour, name="Onboarding Tour Tests", desc="Welcome handoff, semantic intro tour and contextual import guide on desktop/mobile", prereq="Test users created", tests="onboarding-tour.spec.ts")
    add_test(
        cat,
        "onboarding-guides",
        front_onboarding_guides,
        name="Onboarding Guides Tests",
        desc="The nine broker/FX/asset contextual guides walked step by step against their real pages (anchored, stable, one described target, completed on the server), pause-on-leave/resume-on-return with the Add-modal restart contrast, and replay persistence across tabs, logout and cross-tab close on desktop/mobile",
        prereq="Test users created",
        tests="onboarding-guides.spec.ts",
    )
    add_test(cat, "tooltip", front_tooltip, name="Tooltip Component Tests", desc="Pinned hover/click model: hover-only, click-to-pin, grace dismiss, click-outside", prereq="Login working", tests="tooltip-component.spec.ts")
    add_test(cat, "scheduler", front_scheduler, name="Scheduler Settings E2E", desc="ConfigModal, LogModal, status row, fetch_interval regression", prereq="Admin user + populated DB", tests="settings/scheduler.spec.ts")
    add_test(
        cat,
        "email-tab",
        front_email_tab,
        name="Email Settings Tab E2E",
        desc="Settings › Administration › Email (workstream E, lot E2b): on the lane's backend an administrator opens ?tab=email and finds email off (no SMTP server on the lane, asserted first through GET /api/v1/email/status), explained, the docs link opening admin/email/; a user has no Email tab and ?tab=email opens profile instead; on a simulated server (page.route on /email/status and /email/test, owned and unrouted by each test) ready with 48 of 50 left and a warning notice, a test email sent (200, busy and disabled while held, email.test.sent), refused by the SMTP server (502 EMAIL_DELIVERY_FAILED AUTH_FAILED) and by the hourly limit (429 EMAIL_RATE_LIMITED, retry_after), each read as the generated client rejects (email.test.failed) and followed by a second status read",
        prereq="Admin user + test users; no SMTP server on the lane (LIBREFOLIO_SMTP_HOST unset)",
        tests="settings/email-tab.spec.ts",
    )
    add_test(
        cat,
        "email-verification",
        front_email_verification,
        name="Email Verification E2E",
        desc="E5b (developer decision 44), signed out on simulated answers: a 201 with verification_required goes back to the sign-in with a success line of its own and signs nobody in; a 409 EMAIL_VERIFICATION_UNAVAILABLE stays on the register card with words of its own; a 403 EMAIL_NOT_VERIFIED draws the verification notice instead of the danger box, and «send the link again» goes with the typed credentials (email.verification.resent). As e2e_test_admin with GET /system/instance simulated: the require_email_verification switch of Settings › Admin disabled with email.links false (not the lock: the sibling switch usable; no placeholder badge), usable with true; nothing saved",
        prereq="Admin user + test users; no SMTP server on the lane; require_email_verification saved off",
        tests="auth-email-verification.spec.ts",
    )
    add_test(
        cat,
        "email-send-link",
        front_email_send_link,
        name="Send Link by Email E2E",
        desc="«Send by email» in Settings › Users (workstream E, lots E4b and E-8): the invitation and reset dialogs on the lane's backend, GET /system/instance answered with the real response and email.links true or false, POST /email/links on a simulated server: offered only with links, an invitation prefilled with its address posting {purpose, token, to} with no language by default, or with language: it chosen in its select, a reset link posting {purpose, token} without to or language, no select, «sent» and email.link.sent, a 429 with its wait in email.link.sendFailed; every invitation and disposable account it creates removed after it",
        prereq="Admin user + test users; registration open on the lane; no SMTP server on the lane (LIBREFOLIO_SMTP_HOST unset)",
        tests="settings/email-send-link.spec.ts",
    )
    add_test(
        cat,
        "profile-email-change",
        front_profile_email_change,
        name="Profile Email Change E2E",
        desc="A change of address asked from Profile (project 71), every route simulated per test with page.route and checked against the generated schemas, the fixture user's address never changed: saving a new address gives settings.profile.email.pending, an info toast and the pending box, the field keeping the account's address; Send again and Cancel the request call their routes, cancelled the box goes; on a 375 px phone the box's buttons go under its text; the administrator sees the pending badge on the account and revokes its open link (DELETE /users/account-links/{id}, accounts.link.revoked); the link page answered 403 EMAIL_CHANGE_SIGN_IN_REQUIRED shows signin, its button opens the sign-in with the way back, and after the fixture user signs in the page is back ready and sends the same token",
        prereq="Test users created; no SMTP server on the lane (LIBREFOLIO_SMTP_HOST unset)",
        tests="settings/profile-email-change.spec.ts",
    )
    add_test(
        cat,
        "my-data",
        front_my_data,
        name="My Data E2E",
        desc="«Download my data» in Profile (PV-X1), on a disposable account deleted at the end: the press saves librefolio-<username>-<day>.zip through a plain link, the ZIP opens and holds the README, the account and the broker's transactions and report (byte by byte); a second press at once is refused as recent, with the wait, and saves nothing; transactions.csv imported to a second broker with the wizard reads the same operations without a notice",
        prereq="Test users created; registration open",
        tests="settings/my-data.spec.ts",
    )
    add_test(
        cat,
        "forgot-password-email",
        front_forgot_password_email,
        name="Forgot Password by Email E2E",
        desc="«Forgot password» on the sign-in page (workstream E, lot E4b), signed out: GET /system/instance answered with the real response and email.links true or false, POST /email/password-reset on a simulated server; with links the card shows E's form in the warning's place and no server command (no forgot-commands-panel, no forgot-reset-commands; lot UA1), an accepted request disables the submit with a countdown (forgot-email-countdown, data-seconds in (0, 300]) that a reload keeps (sessionStorage), two identifiers get the same accepted notice and go once each, trimmed, a 429 is «failed» with its wait in email.forgot.refused and starts no countdown; without links the warning (forgot-email-unavailable) instead of the form, the card and its commands there; nothing written",
        prereq="Test users created; no SMTP server on the lane (LIBREFOLIO_SMTP_HOST unset)",
        tests="auth-forgot-password-email.spec.ts",
    )
    add_test(
        cat,
        "backup",
        front_backup,
        name="Backup Settings E2E",
        desc="Settings › Administration › Backup (lot B5a), desktop: a regular user has no Backup tab and ?tab=backup opens the first tab, an administrator has it and it opens the card idle; from ?tab=backup a backup started and followed to done (backup.created with its 32-hex job id), the card naming the archive, a link to that job's file, the download a zip as large as the job reports under librefolio-backup-YYYYMMDD-HHMMSS.zip (backup.download.started); the delete back to idle (backup.deleted, GET of the job 404 backup_job_not_found); a reload picks the finished job up again without a second backup.created; the table of the kept backups, the password check of the restore's report and the choice of the owner measured from 320 to 1366 px in the four languages. Serial (one backup at a time per instance); every job deleted and the followed job id cleared after each test",
        prereq="Admin user + populated DB",
        tests="settings/backup.spec.ts",
    )
    add_test(
        cat,
        "settings-filter-menu",
        front_settings_filter_menu,
        name="Settings Filter Menu Follows The Window",
        desc="The filter menu of Plugins, Preferences and Global settings follows the window (81 U38), read only: at 1280×720 the Plugins column (plugin-settings-category-nav) scrolled to 2500 px stays 16 px from the top edge while the header is hidden (--lf-header-offset 0px) and 16 px under it after a scroll up (offset = the header's height), always whole in the window, the page's tab bar being out of it as the control; at 768×220 the column is taller than the window leaves it, header shown or hidden and scrolls on its own; choosing a filter from 3000 px brings the list start back to 16 px under the header; Global settings as an administrator keeps its column (global-settings-category-nav) at 16 px; at 430 px the phone box (plugin-settings-mobile-category-box) is stuck at the top of the window with data-stuck true and its label (…-mobile-category-label) scrolled away, the header does NOT come back by itself over four frames and the page does not move (the layout-shift correction), a scroll up slides the box under the header, the open list is whole in the window, a choice from 3000 px brings the list start back under the header, and Global settings box (global-settings-mobile-category-box) is stuck as well",
        prereq="Populated DB + test users (e2e_test_user, e2e_test_admin)",
        tests="settings/settings-filter-menu.spec.ts",
    )
    add_test(
        cat,
        "plugin-calls-layout",
        front_plugin_calls_layout,
        name="Plugin Calls Boxes Fit",
        desc="The five «Calls» boxes of every plugin card in Settings › Plugins (81 U47), read only, at 1440, 768 and 390 px, as a member (count and «no limit» as text) and as an administrator (count and an input), in English, Italian, French and Spanish: in each box the rectangle of the label's text and the rectangle of the count's text do not intersect, each is on one line and neither ends past its box (rectangles of the text, from a Range, not of the element); a label and a count hung on the same spot must come back as an overlap (presence control); the language is the browser context's localStorage only and goes back to English",
        prereq="Populated DB + test users (e2e_test_user, e2e_test_admin)",
        tests="settings/plugin-calls-layout.spec.ts",
    )
    add_test(
        cat,
        "plugin-settings",
        front_plugin_settings,
        name="Plugin Settings E2E",
        desc="Settings › Plugins and «Configure» (workstream X, lot CP11c), desktop: as a member and as an administrator ?tab=plugins selects the tab and its read settles (data-busy); the asset family lists justETF and Borsa Italiana, configured, each personal select (preferred_currency all/EUR/USD/CHF/GBP, preferred_language all/it/en) on its default and editable, its list opened and closed with Escape, nothing chosen, and never the test-only mockprov; «Configure» on mockprov from the edit dialog of an asset of the test's own (mockprov assigned over the API under the identifier the mock refuses to quote: the provider select never offers mockprov), no «not configured» badge; the dialog over mockprov's seven fields scrolls its body between title and «Close» at 1280×720 (precondition: the body overflows; «Close» whole in the window, Save reached by scrolling the body): a member finds the four instance fields read only (data-editable false, note adminOnly) and the instance secret only set or unset with no control, saves results_limit 25 and a personal_token (the PATCH sends the number as a number and the secret only in secret_value; pluginSettings.saved names the fields, never a value), reads them back (data-source db, the secret «set» and its field gone, the API never returning it), then «Use the default» and Clear, saved, back to default and unset on screen and through the API; an administrator saves mockprov's instance api_key the same way, finds «Replace» opening an empty field and cancels it, clears it; search on a simulated stream (page.route; the REST fallback aborted and recorded): justETF reported NOT_CONFIGURED gets its «to configure» row (data-provider), a 👑 result brings asset-search-crown-legend, and the row's «Configure» opens justETF's settings over the asset dialog, closed without saving (the preference still the default through the API). Every mockprov field a test may write is recorded before its Save and cleared over the API by its owner after each test, whatever happened, and the asset deleted",
        prereq="Populated DB + test users (e2e_test_user a member, e2e_test_admin an administrator); no environment variable sets a mockprov field on the lane (LIBREFOLIO_MOCKPROV_API_KEY, LIBREFOLIO_PLUGIN_ASSET_MOCKPROV_*); the justETF and Borsa Italiana search preferences of both users on their default",
        tests="settings/plugin-settings.spec.ts",
    )
    add_test(
        cat,
        "plugin-call-limits",
        front_plugin_call_limits,
        name="Plugin Call Limits E2E",
        desc="The «Calls» block of a plugin's card (project 76, lot U5), desktop: e2e_test_admin reads the test-only counted provider mockcount over the API (precondition: call_limit_week unset, not locked, editable; a call_usage with the five windows), creates an asset of its own priced by mockcount, opens «Configure» from the asset dialog's provider panel, finds the block (data-managed false, five boxes, the week an input with no limit and a count), types 1 000 000 in the week's box (data-edit text), saves (the PATCH one system item with the number as a number, pluginSettings.saved naming call_limit_week), and after the read-back sees data-limit 1000000 and «/ limit» on the box, the field saved (source db) and the usage window's limit through the API; never mockprov, never CoinGecko's key; the week limit cleared over the API by the administrator and the asset deleted after the test, whatever happened",
        prereq="Test users (e2e_test_admin an administrator); the backend in test mode (mockcount is test-only); no LIBREFOLIO_PLUGIN_ASSET_MOCKCOUNT_* variable on the lane",
        tests="settings/plugin-call-limits.spec.ts",
    )
    add_test(cat, "all", front_utility_all, test_names=False, name="All Frontend Utility Tests", desc="Run all utility/component E2E tests")
    registry["front-utility"] = cat
