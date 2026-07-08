"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import { apiFetch, DashboardSummary, isLoggedIn } from "@/lib/api";

const NAV_ITEMS = [
  { href: "/", label: "Overview" },
  { href: "/transactions", label: "Transactions" },
  { href: "/budgets", label: "Budgets" },
  { href: "/investments", label: "Investments" },
  { href: "/goals", label: "Goals" },
  { href: "/advisor", label: "Advisor" },
];

export default function Sidebar() {
  const pathname = usePathname();
  const [healthScore, setHealthScore] = useState<number | null>(null);

  useEffect(() => {
    if (!isLoggedIn()) return;
    apiFetch<DashboardSummary>("/analytics/summary")
      .then((s) => setHealthScore(s.financial_health_score))
      .catch(() => {});
  }, [pathname]);

  return (
    <aside className="w-60 shrink-0 border-r border-hairline bg-surface px-6 py-8">
      <div className="mb-10">
        <span className="font-display text-2xl tracking-tight text-ink">FinZen</span>
        <div className="mt-1 h-px w-8 bg-accent" />
        <p className="mt-2 text-xs text-muted">Your financial ledger</p>
      </div>

      <nav className="flex flex-col gap-1">
        {NAV_ITEMS.map((item) => {
          const active = pathname === item.href;
          return (
            <Link
              key={item.href}
              href={item.href}
              className={`rounded-md px-3 py-2 text-sm transition-colors ${
                active
                  ? "bg-accent-soft text-accent font-medium"
                  : "text-ink/70 hover:bg-paper hover:text-ink"
              }`}
            >
              {item.label}
            </Link>
          );
        })}
      </nav>

      <div className="mt-12 rounded-lg border border-hairline bg-paper p-4">
        <p className="text-xs text-muted">Financial Health Score</p>
        <p className="font-display text-3xl text-accent mt-1">{healthScore ?? "—"}</p>
        <p className="text-xs text-muted mt-1">{healthScore != null && healthScore >= 70 ? "Good — keep it up" : "Track more to improve"}</p>
      </div>
    </aside>
  );
}
