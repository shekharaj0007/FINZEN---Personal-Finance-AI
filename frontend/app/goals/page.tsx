"use client";

import { useEffect, useState } from "react";
import { apiFetch, Goal } from "@/lib/api";
import { useRequireAuth } from "@/lib/useRequireAuth";

export default function GoalsPage() {
  const ready = useRequireAuth();
  const [goals, setGoals] = useState<Goal[]>([]);
  const [name, setName] = useState("");
  const [targetAmount, setTargetAmount] = useState("");
  const [targetDate, setTargetDate] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  async function loadGoals() {
    const data = await apiFetch<Goal[]>("/goals");
    setGoals(data);
  }

  useEffect(() => {
    if (ready) loadGoals().catch((e) => setError(e.message));
  }, [ready]);

  async function handleAdd(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      await apiFetch("/goals", {
        method: "POST",
        body: JSON.stringify({
          name,
          target_amount: parseFloat(targetAmount),
          target_date: targetDate,
        }),
      });
      setName("");
      setTargetAmount("");
      setTargetDate("");
      await loadGoals();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not create goal.");
    } finally {
      setSubmitting(false);
    }
  }

  if (!ready) return null;

  return (
    <div>
      <header className="mb-8">
        <h1 className="font-display text-3xl text-ink">Goals</h1>
        <p className="text-sm text-muted mt-1">Set a target — FinZen breaks it into a daily pace.</p>
      </header>

      <form onSubmit={handleAdd} className="mb-8 grid grid-cols-1 gap-3 rounded-lg border border-hairline bg-surface p-4 sm:grid-cols-4 sm:items-end">
        <div className="sm:col-span-2">
          <label className="text-xs text-muted">Goal name</label>
          <input
            required
            className="mt-1 w-full rounded-md border border-hairline bg-paper px-3 py-2 text-sm outline-none focus:border-accent"
            placeholder="e.g. Emergency fund"
            value={name}
            onChange={(e) => setName(e.target.value)}
          />
        </div>
        <div>
          <label className="text-xs text-muted">Target (₹)</label>
          <input
            required
            type="number"
            className="mt-1 w-full rounded-md border border-hairline bg-paper px-3 py-2 text-sm outline-none focus:border-accent font-mono-tab"
            placeholder="50000"
            value={targetAmount}
            onChange={(e) => setTargetAmount(e.target.value)}
          />
        </div>
        <div>
          <label className="text-xs text-muted">By date</label>
          <input
            required
            type="date"
            className="mt-1 w-full rounded-md border border-hairline bg-paper px-3 py-2 text-sm outline-none focus:border-accent"
            value={targetDate}
            onChange={(e) => setTargetDate(e.target.value)}
          />
        </div>
        <button
          type="submit"
          disabled={submitting}
          className="sm:col-span-4 rounded-md bg-accent px-4 py-2 text-sm font-medium text-white hover:opacity-90 disabled:opacity-50"
        >
          {submitting ? "Saving…" : "Create goal"}
        </button>
      </form>

      {error && <p className="mb-4 text-sm text-danger">{error}</p>}

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
        {goals.length === 0 && <p className="text-sm text-muted">No goals yet — create your first one above.</p>}
        {goals.map((g) => {
          const pct = Math.min(100, (g.saved_so_far / g.target_amount) * 100 || 0);
          const daysLeft = Math.max(
            0,
            Math.ceil((new Date(g.target_date).getTime() - Date.now()) / (1000 * 60 * 60 * 24))
          );
          const remaining = g.target_amount - g.saved_so_far;
          const dailyPace = daysLeft > 0 ? remaining / daysLeft : remaining;

          return (
            <div key={g.id} className="rounded-lg border border-hairline bg-surface p-5">
              <div className="flex items-baseline justify-between">
                <h3 className="font-display text-lg text-ink">{g.name}</h3>
                <span className="text-xs text-muted">{daysLeft} days left</span>
              </div>
              <p className="font-mono-tab text-sm text-muted mt-1">
                ₹{g.saved_so_far.toLocaleString("en-IN")} of ₹{g.target_amount.toLocaleString("en-IN")}
              </p>
              <div className="mt-3 h-1.5 w-full rounded-full bg-hairline">
                <div className="h-1.5 rounded-full bg-accent" style={{ width: `${pct}%` }} />
              </div>
              <p className="text-xs text-muted mt-3">
                Save <span className="font-mono-tab text-ink">₹{Math.max(0, dailyPace).toLocaleString("en-IN", { maximumFractionDigits: 0 })}</span>/day to hit this goal.
              </p>
            </div>
          );
        })}
      </div>
    </div>
  );
}
