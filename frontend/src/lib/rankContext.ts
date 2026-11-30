const contextKeys = ['date', 'min_value', 'w_momentum', 'w_liquidity', 'w_foreign', 'w_supply_demand'];

export function rankContext(query: URLSearchParams) {
  const result = new URLSearchParams();
  contextKeys.forEach(key => {
    const value = query.get(key);
    if (value !== null) result.set(key, value);
  });
  return result;
}

export function stockDetailLink(query: URLSearchParams, symbol: string, date?: string | null) {
  const result = rankContext(query);
  result.set('symbol', symbol);
  if (date) result.set('date', date);
  return '/stock?' + result.toString();
}

// Match the right-closed intervals used by the locked backend pd.cut.
export function matchesRankLabel(pct: number | null, label: string) {
  if (label === 'all') return true;
  if (pct === null) return false;
  if (label === 'high') return pct > 90;
  if (label === 'above') return pct > 70 && pct <= 90;
  return label === 'low' && pct <= 70;
}
