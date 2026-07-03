import client from "./client";
import type { ChatMessage, ChatResponse, PaginatedResponse } from "../types";

export async function sendMessage(
  message: string
): Promise<ChatResponse> {
  const { data } = await client.post("/chat", { message });
  return data;
}

export async function sendMessageStream(
  message: string,
  onToken: (token: string) => void,
  onDone: () => void,
  onError: (err: Error) => void,
  signal?: AbortSignal
): Promise<void> {
  const token = localStorage.getItem("access_token");
  const response = await fetch("/api/v1/chat/stream", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
    body: JSON.stringify({ message }),
    signal,
  });

  if (!response.ok) {
    const errBody = await response.text();
    onError(new Error(errBody || "Stream request failed"));
    return;
  }

  const reader = response.body?.getReader();
  if (!reader) {
    onError(new Error("No response body"));
    return;
  }

  const decoder = new TextDecoder();
  let buffer = "";

  try {
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      const lines = buffer.split("\n");
      buffer = lines.pop() || "";

      for (const line of lines) {
        if (line.startsWith("data: ")) {
          const data = line.slice(6);
          if (data.trim() === "[DONE]") {
            onDone();
            return;
          }
          onToken(data);
        }
      }
    }
    onDone();
  } catch (err) {
    if ((err as Error)?.name !== "AbortError") {
      onError(err instanceof Error ? err : new Error(String(err)));
    }
  }
}

export async function listChatHistory(params?: {
  page?: number;
  page_size?: number;
}): Promise<PaginatedResponse<ChatMessage>> {
  const { data } = await client.get("/chat", { params });
  return data;
}
