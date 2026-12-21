/**
 * Types for ECharts' own translations, `echarts/lib/i18n/lang<XX>.js`: plain ES modules that export one locale object
 * (month and day names, the texts of the toolbox, the dataZoom and the aria description) and ship without a declaration.
 * `echarts.ts` reads four of them and hands one to every chart it creates.
 */
declare module 'echarts/lib/i18n/*.js' {
    const locale: Exclude<import('echarts').EChartsInitOpts['locale'], string | undefined>;
    export default locale;
}
