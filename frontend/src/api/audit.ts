import {z} from 'zod';
export const auditEnvelopeSchema=z.object({run_id:z.string(),generated_at:z.string(),data:z.record(z.any())});
