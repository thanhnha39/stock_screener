/** Trailing mean: require 20 consecutive available closes; never use future prices. */
export function movingAverage20(prices: readonly { close: number | null }[]): (number | null)[] {
  return prices.map((_, index) => {
    if (index < 19) return null;
    const values = prices.slice(index - 19, index + 1).map(p => p.close);
    return values.some(v => v == null || !Number.isFinite(v)) ? null : values.reduce<number>((sum, v) => sum + v!, 0) / 20;
  });
}
