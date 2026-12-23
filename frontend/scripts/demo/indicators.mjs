/** The six indicators of the demo (S4), by their code in the signal catalogue, at its default parameters. */
export const INDICATORS = ['EMA', 'SMA', 'MACD', 'RSI', 'BOLLINGER', 'RISK_DRAWDOWN'];

/** The ones a pair of currencies has: the drawdown is an asset's. */
export const RATE_INDICATORS = INDICATORS.filter((code) => code !== 'RISK_DRAWDOWN');
