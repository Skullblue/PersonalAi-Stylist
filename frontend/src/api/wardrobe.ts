import client from "./client";
import type {
  PaginatedResponse,
  WardrobeItem,
  WardrobeItemCreate,
  WardrobeItemUpdate,
} from "../types";

export async function listWardrobe(params?: {
  page?: number;
  page_size?: number;
  season?: string;
  occasion?: string;
  category_id?: number;
  color?: string;
  search?: string;
}): Promise<PaginatedResponse<WardrobeItem>> {
  const { data } = await client.get("/wardrobe", { params });
  return data;
}

export async function getWardrobeItem(
  id: number
): Promise<WardrobeItem> {
  const { data } = await client.get(`/wardrobe/${id}`);
  return data;
}

export async function createWardrobeItem(
  item: WardrobeItemCreate
): Promise<WardrobeItem> {
  const { data } = await client.post("/wardrobe", item);
  return data;
}

export async function updateWardrobeItem(
  id: number,
  item: WardrobeItemUpdate
): Promise<WardrobeItem> {
  const { data } = await client.patch(`/wardrobe/${id}`, item);
  return data;
}

export async function deleteWardrobeItem(id: number): Promise<void> {
  await client.delete(`/wardrobe/${id}`);
}

export async function uploadWardrobeImage(
  id: number,
  file: File
): Promise<WardrobeItem> {
  const form = new FormData();
  form.append("file", file);
  const { data } = await client.post(`/wardrobe/${id}/image`, form, {
    headers: { "Content-Type": "multipart/form-data" },
  });
  return data;
}
