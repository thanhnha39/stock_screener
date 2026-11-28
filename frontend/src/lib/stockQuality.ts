export type PriceObservation = {
  trade_date: string;
  open: number | null; high: number | null; low: number | null; close: number | null;
  ref_price: number | null; volume: number | null; f_net_val: number | null; f_missing: number | null;
};

export function dailyReturn(price: PriceObservation, previous?: PriceObservation): number | null {
  const base = price.ref_price != null && price.ref_price > 0 ? price.ref_price : previous?.close;
  return price.close != null && base != null && base > 0 ? (price.close / base - 1) * 100 : null;
}

export function foreignNetBillions(price: PriceObservation): number | null {
  return price.f_missing || price.f_net_val == null ? null : price.f_net_val / 1e9;
}

export function qualityWindow(prices: PriceObservation[]) {
  const recent = prices.slice(-20);
  return {
    sessions: recent.length,
    zeroVolume: recent.filter(p => p.volume === 0).length,
    locked: recent.filter(p => p.high != null && p.low != null && p.high === p.low).length,
    missingVolume: recent.filter(p => p.volume == null).length,
    missingRange: recent.filter(p => p.high == null || p.low == null).length,
  };
}
