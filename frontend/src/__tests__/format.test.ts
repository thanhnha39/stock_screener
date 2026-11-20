import {describe,it,expect} from 'vitest';
import {num,dateLabel,csvCell} from '../lib/format';
describe('Vietnamese formatting',()=>{
 it('preserves missing values',()=>{expect(num(null)).toBe('—');expect(num(NaN)).toBe('—')});
 it('formats positive and negative values',()=>{expect(num(1234.56)).toBe('1.234,56');expect(num(-2.5)).toBe('-2,5')});
 it('formats ISO dates in Vietnam',()=>expect(dateLabel('2026-11-17')).toBe('17/11/2026'));
 it('escapes CSV and spreadsheet formulas',()=>{expect(csvCell('=1+1')).toBe('"\'=1+1"');expect(csvCell('a"b')).toBe('"a""b"')});
});
