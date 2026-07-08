"use client";

import { useState } from "react";
import { apiFetch } from "@/lib/api";
import { useRequireAuth } from "@/lib/useRequireAuth";

type ChatMessage = { role: "user" | "advisor"; text: string };

const SUGGESTIONS = [
  "How much can I save this month?",
  "Where did most of my money go?",
  "Am I over budget anywhere?",
];

export default function AdvisorPage() {
  const ready = useRequireAuth();
  const [messages, setMessages] = useState<ChatMessage[]>([
    { role: "advisor", text: "Ask me anything about your spending — I'll answer from your own transaction history." },
  ]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);

  async function send(message: string) {
    if (!message.trim()) return;
    setMessages((m) => [...m, { role: "user", text: message }]);
    setInput("");
    setLoading(true);
    try {
      const res = await apiFetch<{ answer: string }>("/advisor/chat", {
        method: "POST",
        body: JSON.stringify({ message }),
      });
      setMessages((m) => [...m, { role: "advisor", text: res.answer }]);
    } catch {
      setMessages((m) => [...m, { role: "advisor", text: "I couldn't reach the advisory service just now." }]);
    } finally {
      setLoading(false);
    }
  }

  if (!ready) return null;

  return (
    <div className="flex h-[calc(100vh-5rem)] flex-col">
      <header className="mb-6">
        <h1 className="font-display text-3xl text-ink">Advisor</h1>
        <p className="text-sm text-muted mt-1">Grounded in your real transactions — not generic advice.</p>
      </header>

      <div className="flex-1 overflow-y-auto rounded-lg border border-hairline bg-surface p-5 space-y-4">
        {messages.map((m, i) => (
          <div key={i} className={`flex ${m.role === "user" ? "justify-end" : "justify-start"}`}>
            <div
              className={`max-w-[75%] rounded-lg px-4 py-2.5 text-sm ${
                m.role === "user" ? "bg-accent text-white" : "bg-paper text-ink border border-hairline"
              }`}
            >
              {m.text}
            </div>
          </div>
        ))}
        {loading && <p className="text-xs text-muted">Advisor is thinking…</p>}
      </div>

      <div className="mt-3 flex flex-wrap gap-2">
        {SUGGESTIONS.map((s) => (
          <button
            key={s}
            onClick={() => send(s)}
            className="rounded-full border border-hairline bg-surface px-3 py-1 text-xs text-muted hover:border-accent hover:text-accent"
          >
            {s}
          </button>
        ))}
      </div>

      <form
        onSubmit={(e) => {
          e.preventDefault();
          send(input);
        }}
        className="mt-3 flex gap-2"
      >
        <input
          className="flex-1 rounded-md border border-hairline bg-surface px-3 py-2 text-sm outline-none focus:border-accent"
          placeholder="Type a question about your money…"
          value={input}
          onChange={(e) => setInput(e.target.value)}
        />
        <button
          type="submit"
          disabled={loading}
          className="rounded-md bg-accent px-4 py-2 text-sm font-medium text-white hover:opacity-90 disabled:opacity-50"
        >
          Send
        </button>
      </form>
    </div>
  );
}
