import client from "./client";
import type { Profile, ProfileUpdate } from "../types";

export async function getProfile(): Promise<Profile> {
  const { data } = await client.get("/profile");
  return data;
}

export async function updateProfile(
  body: ProfileUpdate
): Promise<Profile> {
  const { data } = await client.patch("/profile", body);
  return data;
}

export async function getSettings() {
  const { data } = await client.get("/profile/settings");
  return data;
}

export async function updateSettings(body: Record<string, unknown>) {
  const { data } = await client.patch("/profile/settings", body);
  return data;
}
