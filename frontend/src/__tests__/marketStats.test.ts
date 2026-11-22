import {it,expect} from 'vitest';
import {correlation} from '../lib/marketStats';
it('calculates signed Pearson correlation and ignores paired nulls',()=>{expect(correlation([1,2,null,3],[3,2,99,1])).toBeCloseTo(-1)});
it('does not invent correlations for small or constant samples',()=>{expect(correlation([1,2],[1,2])).toBeNull();expect(correlation([1,1,1],[1,2,3])).toBeNull()});
