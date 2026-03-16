import { z } from 'zod';

export const UserSchema = z.object({
  id: z.string(),
  name: z.string(),
  email: z.string().email(),
});

export const DiscountSchema = z.object({
  code: z.string(),
  amount: z.number(),
  valid: z.boolean(),
});

const InternalSchema = z.string();

