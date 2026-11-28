import { describe, it, expect } from 'vitest';
import { movingAverage20 } from '../lib/stockInsights';
describe('trailing MA20', () => {
  it('uses preceding observations even when the chart shows only the last 20', () => {
    const prices = Array.from({length: 40}, (_, i) => ({close: i + 1}));
    const result = movingAverage20(prices);
    expect(result.slice(0,19).every(v => v === null)).toBe(true);
    expect(result[19]).toBe(10.5);
    expect(result.slice(-20)[0]).toBe(11.5);
    expect(movingAverage20([...prices, {close: 10000}]).slice(0,40)).toEqual(result);
  });
  it('does not invent missing closes or average a partial window', () => {
    expect(movingAverage20([{close: 5}])).toEqual([null]);
    expect(movingAverage20(Array.from({length:20}, (_,i) => ({close:i === 2 ? null : 5})))[19]).toBeNull();
  });
});
