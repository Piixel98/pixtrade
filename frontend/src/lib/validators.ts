import { z } from "zod";

export const strategyFormSchema = z.object({
  strategy: z.string().min(1),
  symbol: z.string().regex(/^[A-Z]{3}_[A-Z]{3}$/),
  timeframe: z.enum(["M1", "M5", "M15", "M30", "H1", "H4", "D"]),
  riskFraction: z.coerce.number().min(0.001).max(0.05),
  confirmLive: z.boolean().default(false),
});

export type StrategyFormValues = z.infer<typeof strategyFormSchema>;

