import client from "./client";
import type { Category } from "../types";

export async function listCategories(): Promise<Category[]> {
  const { data } = await client.get("/wardrobe/categories");
  return data;
}
