"use client";

import { useEffect, useState } from "react";
import { apiFetch, Transaction } from "@/lib/api";
import { useRequireAuth } from "@/lib/useRequireAuth";
import CategoryDot from "@/components/CategoryDot";

export default function TransactionsPage() {
  const ready = useRequireAuth();
  const [transactions, setTransactions] = useState<Transaction[]>([]);
  const [merchant, setMerchant] = useState("");
  const [amount, setAmount] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  async function loadTransactions() {
    const txns = await apiFetch<Transaction[]>("/transactions?limit=100");
    setTransactions(txns);
  }

  useEffect(() => {
    if (ready) loadTransactions().catch((e) => setError(e.message));
  }, [ready]);

  async function handleAdd(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      const value = parseFloat(amount);
      if (Number.isNaN(value)) throw new Error("Enter a valid amount.");
      await apiFetch("/transactions", {
        method: "POST",
        body: JSON.stringify({
          amount: -Math.abs(value),
          merchant,
          raw_description: merchant,
          source: "manual",
        }),
      });
      setMerchant("");
      setAmount("");
      await loadTransactions();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not add transaction.");
    } finally {
      setSubmitting(false);
    }
  }

  if (!ready) return null;

  return (
    <div>
      <header className="mb-8">
        <h1 className="font-display text-3xl text-ink">Transactions</h1>
        <p className="text-sm text-muted mt-1">Auto-categorized as you log or sync them.</p>
      </header>

      <form onSubmit={handleAdd} className="mb-8 flex flex-wrap items-end gap-3 rounded-lg border border-hairline bg-surface p-4">
        <div className="flex-1 min-w-[180px]">
          <label className="text-xs text-muted">Merchant / description</label>
          <input
            required
            className="mt-1 w-full rounded-md border border-hairline bg-paper px-3 py-2 text-sm outline-none focus:border-accent"
            placeholder="e.g. Swiggy, Uber, BigBasket"
            value={merchant}
            onChange={(e) => setMerchant(e.target.value)}
          />
        </div>
        <div className="w-36">
          <label className="text-xs text-muted">Amount (₹)</label>
          <input
            required
            type="number"
            step="0.01"
            className="mt-1 w-full rounded-md border border-hairline bg-paper px-3 py-2 text-sm outline-none focus:border-accent font-mono-tab"
            placeholder="450"
            value={amount}
            onChange={(e) => setAmount(e.target.value)}
          />
        </div>
        <button
          type="submit"
          disabled={submitting}
          className="rounded-md bg-accent px-4 py-2 text-sm font-medium text-white hover:opacity-90 disabled:opacity-50"
        >
          {submitting ? "Adding…" : "Add expense"}
        </button>
      </form>

      {error && <p className="mb-4 text-sm text-danger">{error}</p>}

      <div className="rounded-lg border border-hairline bg-surface divide-y divide-hairline">
        {transactions.length === 0 && (
          <p className="px-4 py-6 text-sm text-muted">No transactions yet.</p>
        )}
        {transactions.map((t) => (
          <div key={t.id} className="ledger-row px-4 py-3">
            <CategoryDot category={t.category} />
            <span className="text-sm text-ink">{t.merchant || "Unknown"}</span>
            {t.is_anomaly && (
              <span className="text-[10px] uppercase tracking-wide text-danger border border-danger/30 bg-danger-soft rounded px-1.5 py-0.5">
                unusual
              </span>
            )}
            <span className="leader" />
            <span className="text-xs text-muted">{t.category?.replace("_", " ") || "uncategorized"}</span>
            <span className="text-xs text-muted">{t.txn_date}</span>
            <span className={`font-mono-tab text-sm ${t.amount < 0 ? "text-ink" : "text-accent"}`}>
              {t.amount < 0 ? "-" : "+"}₹{Math.abs(t.amount).toLocaleString("en-IN")}
            </span>
          </div>
        ))}
      </div>
    </div>
  );
}
