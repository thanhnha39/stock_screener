import { describe, expect, it } from 'vitest';
import { dailyReturn, foreignNetBillions, qualityWindow, type PriceObservation } from '../lib/stockQuality';
const price: PriceObservation = { trade_date:'2026-11-23',open:100,high:110,low:99,close:105,ref_price:100,volume:1000,f_net_val:-2e9,f_missing:0 };
describe('EOD detail metrics',()=>{
 it('uses reference price before previous close',()=>{ expect(dailyReturn(price,{...price,close:90})).toBeCloseTo(5); });
 it('falls back only to the preceding close and leaves unknown changes missing',()=>{ expect(dailyReturn({...price,ref_price:null},{...price,close:100})).toBeCloseTo(5); expect(dailyReturn({...price,ref_price:null})).toBeNull(); });
 it('preserves negative foreign flow and does not replace missing flow with zero',()=>{ expect(foreignNetBillions(price)).toBe(-2); expect(foreignNetBillions({...price,f_missing:1})).toBeNull(); expect(foreignNetBillions({...price,f_net_val:null})).toBeNull(); });
 it('distinguishes unknown observations from zero-volume and locked sessions',()=>{ const q=qualityWindow([price,{...price,volume:0,high:100,low:100},{...price,volume:null,high:null,low:null}]); expect(q).toEqual({sessions:3,zeroVolume:1,locked:1,missingVolume:1,missingRange:1}); });
 it('limits checks to the last twenty available sessions',()=>{ const q=qualityWindow([{...price,volume:0},...Array.from({length:20},()=>price)]); expect(q.zeroVolume).toBe(0); expect(q.sessions).toBe(20); });
});
