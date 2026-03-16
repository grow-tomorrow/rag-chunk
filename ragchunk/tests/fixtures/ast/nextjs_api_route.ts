import type { NextApiRequest, NextApiResponse } from 'next';

export default function handler(req: NextApiRequest, res: NextApiResponse) {
  res.status(200).json({ users: [] });
}

export async function GET() {
  return Response.json({ users: [] });
}

export async function POST() {
  'use server';
  return Response.json({ created: true });
}

