import client from "./client";
import type { LoginResponse, SignupResponse, User } from "../types";

export async function signup(
  email: string,
  password: string
): Promise<SignupResponse> {
  const { data } = await client.post("/auth/signup", { email, password });
  return data;
}

export async function login(
  email: string,
  password: string
): Promise<LoginResponse> {
  const { data } = await client.post("/auth/login", { email, password });
  return data;
}

export async function refresh(refreshToken: string) {
  const { data } = await client.post("/auth/refresh", {
    refresh_token: refreshToken,
  });
  return data;
}

export async function logout(): Promise<void> {
  await client.post("/auth/logout");
}

export async function getMe(): Promise<User> {
  const { data } = await client.get("/auth/me");
  return data;
}

export async function forgotPassword(email: string): Promise<void> {
  await client.post("/auth/forgot-password", { email });
}

export async function resetPassword(
  token: string,
  newPassword: string
): Promise<void> {
  await client.post("/auth/reset-password", {
    token,
    new_password: newPassword,
  });
}
