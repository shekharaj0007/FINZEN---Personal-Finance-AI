"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { apiFetch, saveToken } from "@/lib/api";

export default function LoginPage() {
  const router = useRouter();
  const [mode, setMode] = useState<"login" | "signup">("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [fullName, setFullName] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      if (mode === "signup") {
        await apiFetch("/auth/signup", {
          method: "POST",
          body: JSON.stringify({ email, password, full_name: fullName }),
        });
      }
      const form = new URLSearchParams();
      form.set("username", email);
      form.set("password", password);
      const res = await fetch(
        `${process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1"}/auth/login`,
        { method: "POST", headers: { "Content-Type": "application/x-www-form-urlencoded" }, body: form }
      );
      if (!res.ok) throw new Error("Invalid email or password.");
      const data = await res.json();
      saveToken(data.access_token);
      router.push("/");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Something went wrong.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="flex min-h-screen items-center justify-center bg-paper px-6">
      <div className="w-full max-w-sm">
        <div className="mb-8 text-center">
          <span className="font-display text-3xl text-ink">FinZen</span>
          <div className="mx-auto mt-2 h-px w-8 bg-accent" />
          <p className="mt-3 text-sm text-muted">
            {mode === "login" ? "Sign in to your ledger" : "Open your ledger"}
          </p>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4 rounded-lg border border-hairline bg-surface p-6">
          {mode === "signup" && (
            <div>
              <label className="text-xs text-muted">Full name</label>
              <input
                className="mt-1 w-full rounded-md border border-hairline bg-paper px-3 py-2 text-sm outline-none focus:border-accent"
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
              />
            </div>
          )}
          <div>
            <label className="text-xs text-muted">Email</label>
            <input
              type="email"
              required
              className="mt-1 w-full rounded-md border border-hairline bg-paper px-3 py-2 text-sm outline-none focus:border-accent"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
            />
          </div>
          <div>
            <label className="text-xs text-muted">Password</label>
            <input
              type="password"
              required
              minLength={8}
              className="mt-1 w-full rounded-md border border-hairline bg-paper px-3 py-2 text-sm outline-none focus:border-accent"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
            />
          </div>

          {error && <p className="text-sm text-danger">{error}</p>}

          <button
            type="submit"
            disabled={loading}
            className="w-full rounded-md bg-accent py-2 text-sm font-medium text-white transition-opacity hover:opacity-90 disabled:opacity-50"
          >
            {loading ? "Please wait…" : mode === "login" ? "Sign in" : "Create account"}
          </button>
        </form>

        <p className="mt-4 text-center text-sm text-muted">
          Demo: <button type="button" className="text-accent hover:underline" onClick={() => { setEmail("demo@finzen.app"); setPassword("finzen123"); }}>demo@finzen.app</button> / finzen123
        </p>

        <p className="mt-2 text-center text-sm text-muted">
          {mode === "login" ? "New to FinZen?" : "Already have an account?"}{" "}
          <button
            className="text-accent hover:underline"
            onClick={() => setMode(mode === "login" ? "signup" : "login")}
          >
            {mode === "login" ? "Create an account" : "Sign in"}
          </button>
        </p>
      </div>
    </div>
  );
}
