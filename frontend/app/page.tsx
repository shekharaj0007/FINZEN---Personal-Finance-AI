"use client";

import { useEffect, useState } from "react";
import { apiFetch, Transaction, BudgetAlert, ForecastResponse, DashboardSummary } from "@/lib/api";
import { useRequireAuth } from "@/lib/useRequireAuth";
import StatCard from "@/components/StatCard";
import CategoryDot from "@/components/CategoryDot";

export default function DashboardPage() {
  const ready = useRequireAuth();
  const [transactions, setTransactions] = useState<Transaction[]>([]);
  const [alerts, setAlerts] = useState<BudgetAlert[]>([]);
  const [forecast, setForecast] = useState<ForecastResponse | null>(null);
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!ready) return;
    (async () => {
      try {
        const [txns, alertData, forecastData, summaryData] = await Promise.all([
          apiFetch<Transaction[]>("/transactions?limit=8"),
          apiFetch<{ alerts: BudgetAlert[] }>("/budgets/alerts"),
          apiFetch<ForecastResponse>("/analytics/forecast"),
          apiFetch<DashboardSummary>("/analytics/summary"),
        ]);
        setTransactions(txns);
        setAlerts(alertData.alerts);
        setForecast(forecastData);
        setSummary(summaryData);
      } catch (err) {
        setError(err instanceof Error ? err.message : "Could not load your ledger.");
      }
    })();
  }, [ready]);

  if (!ready) return null;

  return (
    <div>
      <header className="mb-8">
        <p className="text-xs uppercase tracking-wide text-muted">
          {new Date().toLocaleDateString("en-IN", { month: "long", year: "numeric" })}
        </p>
        <h1 className="font-display text-3xl text-ink mt-1">Overview</h1>
      </header>

      {error && (
        <div className="mb-6 rounded-md border border-danger/30 bg-danger-soft px-4 py-3 text-sm text-danger">
          {error} — make sure the backend is running at NEXT_PUBLIC_API_URL.
        </div>
      )}

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4 mb-8">
        <StatCard label="Balance" value={summary ? `₹${summary.balance.toLocaleString("en-IN")}` : "—"} sub={`${summary?.savings_rate ?? 0}% savings rate`} tone="accent" />
        <StatCard label="Monthly spend" value={summary ? `₹${summary.monthly_expenses.toLocaleString("en-IN")}` : "—"} sub="This month" />
        <StatCard
          label="Month-end projection"
          value={forecast?.projected_month_end_balance != null ? `₹${forecast.projected_month_end_balance.toLocaleString("en-IN")}` : "—"}
          sub={forecast?.message}
          tone={forecast?.projected_shortfall ? "danger" : "accent"}
        />
        <StatCard label="Health score" value={summary ? String(summary.financial_health_score) : "—"} sub="Financial wellness" tone={summary && summary.financial_health_score >= 70 ? "accent" : "warm"} />
      </div>

      {alerts.length > 0 && (
        <section className="mb-8">
          <h2 className="font-display text-lg text-ink mb-3">Budget alerts</h2>
          <div className="space-y-2">
            {alerts.map((a, i) => (
              <div key={i} className="rounded-md border border-warm/30 bg-warm-soft px-4 py-3">
                <p className="text-sm text-ink">{a.summary}</p>
                <p className="text-xs text-muted mt-1">{a.top_factors.join(" · ")}</p>
              </div>
            ))}
          </div>
        </section>
      )}

      <section>
        <div className="mb-3 flex items-baseline justify-between">
          <h2 className="font-display text-lg text-ink">Recent activity</h2>
          <a href="/transactions" className="text-xs text-accent hover:underline">View all</a>
        </div>
        <div className="rounded-lg border border-hairline bg-surface divide-y divide-hairline">
          {transactions.length === 0 && (
            <p className="px-4 py-6 text-sm text-muted">No transactions yet — log one to get started.</p>
          )}
          {transactions.map((t) => (
            <div key={t.id} className="ledger-row px-4 py-3">
              <CategoryDot category={t.category} />
              <span className="text-sm text-ink">{t.merchant || "Unknown"}</span>
              <span className="leader" />
              <span className="text-xs text-muted">{t.txn_date}</span>
              <span className={`font-mono-tab text-sm ${t.amount < 0 ? "text-ink" : "text-accent"}`}>
                {t.amount < 0 ? "-" : "+"}₹{Math.abs(t.amount).toLocaleString("en-IN")}
              </span>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
