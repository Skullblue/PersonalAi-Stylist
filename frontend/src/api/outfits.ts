import client from "./client";
import type { GenerateResponse, OutfitResponse } from "../types";

export async function generateOutfits(params?: {
  season?: string;
  occasion?: string;
  count?: number;
}): Promise<GenerateResponse> {
  const { data } = await client.post("/outfits/generate", params || {});
  return data;
}

export async function listOutfits(): Promise<OutfitResponse[]> {
  const { data } = await client.get("/outfits");
  return data;
}

export async function getOutfit(id: number): Promise<OutfitResponse> {
  const { data } = await client.get(`/outfits/${id}`);
  return data;
}

export async function updateOutfit(
  id: number,
  body: Partial<{ status: string; score: number }>
): Promise<OutfitResponse> {
  const { data } = await client.patch(`/outfits/${id}`, body);
  return data;
}

export async function deleteOutfit(id: number): Promise<void> {
  await client.delete(`/outfits/${id}`);
}

export async function confirmWorn(id: number): Promise<OutfitResponse> {
  const { data } = await client.post(`/outfits/${id}/confirm-worn`);
  return data;
}
