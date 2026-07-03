import { useState, useRef, useEffect, useCallback } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Send } from "lucide-react";
import { sendMessageStream, listChatHistory } from "../api/chat";

export default function Chat() {
  const qc = useQueryClient();
  const [input, setInput] = useState("");
  const [streaming, setStreaming] = useState(false);
  const [streamText, setStreamText] = useState("");
  const [error, setError] = useState("");
  const bottomRef = useRef<HTMLDivElement>(null);
  const abortRef = useRef<AbortController | null>(null);

  const { data } = useQuery({
    queryKey: ["chat"],
    queryFn: () => listChatHistory({ page_size: 100 }),
  });

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [data?.items, streamText]);

  const handleSubmit = useCallback(
    async (e: React.FormEvent) => {
      e.preventDefault();
      const msg = input.trim();
      if (!msg || streaming) return;
      setInput("");
      setError("");
      setStreamText("");
      setStreaming(true);

      const controller = new AbortController();
      abortRef.current = controller;

      try {
        await sendMessageStream(
          msg,
          (token) => setStreamText((prev) => prev + token),
          () => {
            setStreaming(false);
            qc.invalidateQueries({ queryKey: ["chat"] });
          },
          (err) => {
            setError(err.message || "Stream failed");
            setStreaming(false);
          },
          controller.signal
        );
      } catch {
        setStreaming(false);
      }
    },
    [input, streaming, qc]
  );

  return (
    <div className="flex flex-col h-[calc(100vh-8rem)]">
      <div className="flex-1 overflow-y-auto space-y-4 mb-4">
        {data?.items?.length ? (
          data.items.map((msg) => (
            <div
              key={msg.id}
              className={`flex ${msg.sender === "user" ? "justify-end" : "justify-start"}`}
            >
              <div
                className={`max-w-[70%] rounded-xl px-4 py-2.5 text-sm ${
                  msg.sender === "user"
                    ? "bg-indigo-600 text-white"
                    : "bg-gray-100 text-gray-900"
                }`}
              >
                <p className="whitespace-pre-wrap">{msg.message}</p>
                <p
                  className={`text-xs mt-1 ${
                    msg.sender === "user" ? "text-indigo-200" : "text-gray-400"
                  }`}
                >
                  {new Date(msg.created_at).toLocaleTimeString()}
                </p>
              </div>
            </div>
          ))
        ) : (
          <div className="text-center py-12">
            <p className="text-gray-400 mb-2">No messages yet</p>
            <p className="text-sm text-gray-400">
              Ask your AI stylist for fashion advice!
            </p>
          </div>
        )}

        {streaming && (
          <div className="flex justify-start">
            <div className="bg-gray-100 rounded-xl px-4 py-2.5 text-sm text-gray-900">
              <p className="whitespace-pre-wrap">
                {streamText || "Thinking..."}
              </p>
            </div>
          </div>
        )}

        {error && (
          <div className="bg-red-50 text-red-600 text-sm rounded-lg px-3 py-2">
            {error}
          </div>
        )}

        <div ref={bottomRef} />
      </div>

      <form onSubmit={handleSubmit} className="flex gap-2">
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask your stylist..."
          disabled={streaming}
          className="flex-1 rounded-lg border border-gray-300 px-4 py-2.5 text-sm outline-none focus:ring-2 focus:ring-indigo-500 disabled:opacity-50"
        />
        <button
          type="submit"
          disabled={!input.trim() || streaming}
          className="bg-indigo-600 text-white rounded-lg px-4 py-2.5 hover:bg-indigo-700 disabled:opacity-50 transition-colors"
        >
          <Send className="w-4 h-4" />
        </button>
      </form>
    </div>
  );
}
