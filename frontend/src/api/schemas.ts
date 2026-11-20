import {z} from 'zod';
const n=z.number().nullable();
export const rowSchema=z.object({symbol:z.string(),exchange:z.string().nullable(),rank:n,pct:n,composite:n,eligible:z.boolean().or(z.number()),explanation:z.string().nullable(),regime:z.string().nullable(),avg_value_20d:n,exclusion_reason:z.string().nullable(),G_momentum:n,G_liquidity:n,G_foreign:n,G_supply_demand:n,mom_20:n,fnet_10:n,clv_5:n,bp_5:n,sharpe_20:n,vol_surge_20:n,flag_exrights_suspect:z.boolean().or(z.number()).nullable()}).passthrough();
export type RankRow=z.infer<typeof rowSchema>;
export const rankSchema=z.object({date:z.string(),n:z.number(),weights:z.record(z.number()),data:z.array(rowSchema)});
export const healthSchema=z.object({state:z.string(),latest_trade_date:z.string().nullable(),latest_scored_date:z.string().nullable(),last_collected_at:z.string().nullable(),sources:z.array(z.object({source:z.string(),n:z.number()}))});
export const marketSchema=z.array(z.object({index_id:z.string(),trade_date:z.string(),index_value:n,ratio_change:n}));
export const stockSchema=z.object({symbol:z.string(),prices:z.array(z.object({trade_date:z.string(),close:n,volume:n,f_net_val:n,f_missing:n})),scores:z.array(z.unknown()),latest_factors:z.array(z.unknown())});
export const quotesSchema=z.object({dates:z.array(z.string()),data:z.array(z.object({symbol:z.string(),close:n,previous_close:n}))});
