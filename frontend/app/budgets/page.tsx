"use client";

import { useEffect, useState } from "react";
import { apiFetch, Budget } from "@/lib/api";
import { useRequireAuth } from "@/lib/useRequireAuth";

export default function BudgetsPage() {
  const ready = useRequireAuth();
  const [budgets, setBudgets] = useState<Budget[]>([]);
  const [category, setCategory] = useState("food_dining");
  const [limit, setLimit] = useState("");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!ready) return;
    apiFetch<Budget[]>("/budgets").then(setBudgets).catch((e) => setError(e.message));
  }, [ready]);

  async function handleCreate(e: React.FormEvent) {
    e.preventDefault();
    try {
      await apiFetch("/budgets", {
        method: "POST",
        body: JSON.stringify({ category, monthly_limit: parseFloat(limit), is_adaptive: true }),
      });
      setLimit("");
      const updated = await apiFetch<Budget[]>("/budgets");
      setBudgets(updated);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create budget");
    }
  }

  if (!ready) return null;

  return (
    <div>
      <header className="mb-8">
        <h1 className="font-display text-3xl text-ink">Budgets</h1>
        <p className="text-sm text-muted mt-1">Adaptive category limits with explainable alerts.</p>
      </header>

      <form onSubmit={handleCreate} className="mb-8 flex flex-wrap gap-3 rounded-lg border border-hairline bg-surface p-4">
        <select
          className="rounded-md border border-hairline bg-paper px-3 py-2 text-sm"
          value={category}
          onChange={(e) => setCategory(e.target.value)}
        >
          {["food_dining", "groceries", "transport", "shopping", "utilities", "entertainment", "healthcare"].map((c) => (
            <option key={c} value={c}>{c.replace("_", " ")}</option>
          ))}
        </select>
        <input
          required
          type="number"
          placeholder="Monthly limit ₹"
          className="rounded-md border border-hairline bg-paper px-3 py-2 text-sm w-40"
          value={limit}
          onChange={(e) => setLimit(e.target.value)}
        />
        <button type="submit" className="rounded-md bg-accent px-4 py-2 text-sm font-medium text-white">Add budget</button>
      </form>

      {error && <p className="text-sm text-danger mb-4">{error}</p>}

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {budgets.map((b) => (
          <div key={b.id} className="rounded-lg border border-hairline bg-surface p-5">
            <p className="text-sm text-muted capitalize">{b.category.replace("_", " ")}</p>
            <p className="font-display text-2xl text-ink mt-1">₹{b.monthly_limit.toLocaleString("en-IN")}</p>
            <p className="text-xs text-muted mt-2">{b.is_adaptive ? "Adaptive" : "Fixed"} limit / month</p>
          </div>
        ))}
      </div>
    </div>
  );
}
