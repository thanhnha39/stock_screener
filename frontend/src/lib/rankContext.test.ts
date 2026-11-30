import { describe, expect, it } from 'vitest';
import { matchesRankLabel, rankContext, stockDetailLink } from './rankContext';

describe('ranking context and backend label boundaries', () => {
  it('pins the resolved session and preserves custom scoring when opening a stock', () => {
    const query = new URLSearchParams('min_value=2000000000&w_momentum=0.4&w_foreign=0.1&q=VIC');
    const link = stockDetailLink(query, 'VIC', '2026-11-10');
    const context = rankContext(new URLSearchParams(link.split('?')[1]));
    expect(context.get('date')).toBe('2026-11-10');
    expect(context.get('min_value')).toBe('2000000000');
    expect(context.get('w_momentum')).toBe('0.4');
    expect(context.get('q')).toBeNull();
    expect(link).toContain('symbol=VIC');
  });
  it.each([[70, 'low'], [70.01, 'above'], [90, 'above'], [90.01, 'high']] as const)('classifies %s as %s', (pct, expected) => {
    for (const label of ['low', 'above', 'high']) expect(matchesRankLabel(pct, label)).toBe(label === expected);
  });
  it('does not classify missing percentiles', () => expect(matchesRankLabel(null, 'low')).toBe(false));
});
