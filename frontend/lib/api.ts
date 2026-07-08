const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

function getToken(): string | null {
  if (typeof window === "undefined") return null;
  return window.localStorage.getItem("finzen_token");
}

export async function apiFetch<T>(
  path: string,
  options: RequestInit = {}
): Promise<T> {
  const token = getToken();
  let res: Response;
  try {
    res = await fetch(`${API_URL}${path}`, {
      ...options,
      headers: {
        "Content-Type": "application/json",
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
        ...(options.headers || {}),
      },
    });
  } catch {
    throw new Error("Connection failed — start the backend: cd backend && uvicorn app.main:app --reload --port 8000");
  }

  if (!res.ok) {
    const detail = await res.text();
    throw new Error(`API error ${res.status}: ${detail}`);
  }
  return res.json() as Promise<T>;
}

export function saveToken(token: string) {
  window.localStorage.setItem("finzen_token", token);
}

export function clearToken() {
  window.localStorage.removeItem("finzen_token");
}

export function isLoggedIn(): boolean {
  return !!getToken();
}

// ---- Types matching backend schemas ----
export type Transaction = {
  id: string;
  amount: number;
  merchant: string | null;
  category: string | null;
  category_confidence: number | null;
  source: string;
  txn_date: string;
  is_anomaly: boolean;
};

export type Budget = {
  id: string;
  category: string;
  monthly_limit: number;
  is_adaptive: boolean;
};

export type Goal = {
  id: string;
  name: string;
  target_amount: number;
  target_date: string;
  saved_so_far: number;
};

export type ForecastResponse = {
  projected_month_end_balance?: number;
  projected_shortfall?: number | null;
  message: string;
  current_balance?: number;
};

export type DashboardSummary = {
  total_income: number;
  total_expenses: number;
  balance: number;
  monthly_income: number;
  monthly_expenses: number;
  monthly_balance: number;
  savings_rate: number;
  financial_health_score: number;
};

export type Investment = {
  id: string;
  name: string;
  type: string;
  amount: number;
  current_value: number;
  notes: string | null;
  purchase_date: string;
};

export type InvestmentInsights = {
  total_invested: number;
  total_portfolio_value: number;
  total_returns: number;
  allocation: Record<string, number>;
  recommendations: { title: string; description: string; priority: string }[];
  tax_hints: { section: string; instrument: string; limit: number; used: number }[];
  disclaimer: string;
};

export type BudgetAlert = {
  category: string;
  summary: string;
  top_factors: string[];
};
