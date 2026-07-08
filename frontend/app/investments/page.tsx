"use client";

import { useEffect, useState } from "react";
import { apiFetch, Investment, InvestmentInsights } from "@/lib/api";
import { useRequireAuth } from "@/lib/useRequireAuth";

export default function InvestmentsPage() {
  const ready = useRequireAuth();
  const [investments, setInvestments] = useState<Investment[]>([]);
  const [insights, setInsights] = useState<InvestmentInsights | null>(null);
  const [name, setName] = useState("");
  const [amount, setAmount] = useState("");
  const [type, setType] = useState("mutual_fund");
  const [error, setError] = useState<string | null>(null);

  async function load() {
    const [inv, ins] = await Promise.all([
      apiFetch<Investment[]>("/investments"),
      apiFetch<InvestmentInsights>("/investments/insights"),
    ]);
    setInvestments(inv);
    setInsights(ins);
  }

  useEffect(() => {
    if (ready) load().catch((e) => setError(e.message));
  }, [ready]);

  async function handleAdd(e: React.FormEvent) {
    e.preventDefault();
    await apiFetch("/investments", {
      method: "POST",
      body: JSON.stringify({ name, type, amount: parseFloat(amount) }),
    });
    setName("");
    setAmount("");
    await load();
  }

  if (!ready) return null;

  return (
    <div>
      <header className="mb-8">
        <h1 className="font-display text-3xl text-ink">Investments</h1>
        <p className="text-sm text-muted mt-1">Portfolio tracking with tax hints (informational only).</p>
      </header>

      {insights && (
        <div className="grid grid-cols-3 gap-4 mb-8">
          <div className="rounded-lg border border-hairline bg-surface p-4">
            <p className="text-xs text-muted">Portfolio</p>
            <p className="font-display text-2xl text-accent">₹{insights.total_portfolio_value.toLocaleString("en-IN")}</p>
          </div>
          <div className="rounded-lg border border-hairline bg-surface p-4">
            <p className="text-xs text-muted">Invested</p>
            <p className="font-display text-2xl text-ink">₹{insights.total_invested.toLocaleString("en-IN")}</p>
          </div>
          <div className="rounded-lg border border-hairline bg-surface p-4">
            <p className="text-xs text-muted">Returns</p>
            <p className={`font-display text-2xl ${insights.total_returns >= 0 ? "text-accent" : "text-danger"}`}>
              {insights.total_returns >= 0 ? "+" : ""}₹{insights.total_returns.toLocaleString("en-IN")}
            </p>
          </div>
        </div>
      )}

      <form onSubmit={handleAdd} className="mb-8 flex flex-wrap gap-3 rounded-lg border border-hairline bg-surface p-4">
        <input required placeholder="Name" className="rounded-md border border-hairline bg-paper px-3 py-2 text-sm flex-1 min-w-[140px]" value={name} onChange={(e) => setName(e.target.value)} />
        <select className="rounded-md border border-hairline bg-paper px-3 py-2 text-sm" value={type} onChange={(e) => setType(e.target.value)}>
          {["mutual_fund", "equity", "debt", "gold", "crypto"].map((t) => (
            <option key={t} value={t}>{t.replace("_", " ")}</option>
          ))}
        </select>
        <input required type="number" placeholder="Amount ₹" className="rounded-md border border-hairline bg-paper px-3 py-2 text-sm w-32" value={amount} onChange={(e) => setAmount(e.target.value)} />
        <button type="submit" className="rounded-md bg-accent px-4 py-2 text-sm font-medium text-white">Add</button>
      </form>

      {error && <p className="text-sm text-danger mb-4">{error}</p>}

      <div className="rounded-lg border border-hairline bg-surface divide-y divide-hairline">
        {investments.map((inv) => {
          const ret = inv.current_value - inv.amount;
          const pct = inv.amount ? (ret / inv.amount) * 100 : 0;
          return (
            <div key={inv.id} className="flex justify-between items-center px-4 py-3">
              <div>
                <p className="text-sm font-medium text-ink">{inv.name}</p>
                <p className="text-xs text-muted capitalize">{inv.type.replace("_", " ")}</p>
              </div>
              <div className="text-right">
                <p className="font-mono-tab text-sm">₹{inv.current_value.toLocaleString("en-IN")}</p>
                <p className={`text-xs ${ret >= 0 ? "text-accent" : "text-danger"}`}>{pct >= 0 ? "+" : ""}{pct.toFixed(1)}%</p>
              </div>
            </div>
          );
        })}
      </div>

      {insights?.recommendations && insights.recommendations.length > 0 && (
        <section className="mt-8">
          <h2 className="font-display text-lg mb-3">AI Recommendations</h2>
          {insights.recommendations.map((r, i) => (
            <div key={i} className="rounded-md border border-accent/20 bg-accent-soft px-4 py-3 mb-2">
              <p className="text-sm font-medium text-ink">{r.title}</p>
              <p className="text-xs text-muted">{r.description}</p>
            </div>
          ))}
          <p className="text-xs text-muted mt-2">{insights.disclaimer}</p>
        </section>
      )}
    </div>
  );
}
