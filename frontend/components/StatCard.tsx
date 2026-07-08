export default function StatCard({
  label,
  value,
  sub,
  tone = "neutral",
}: {
  label: string;
  value: string;
  sub?: string;
  tone?: "neutral" | "accent" | "danger" | "warm";
}) {
  const toneColor =
    tone === "accent" ? "text-accent" : tone === "danger" ? "text-danger" : tone === "warm" ? "text-warm" : "text-ink";

  return (
    <div className="rounded-lg border border-hairline bg-surface p-5">
      <p className="text-xs uppercase tracking-wide text-muted">{label}</p>
      <p className={`font-mono-tab font-display text-3xl mt-2 ${toneColor}`}>{value}</p>
      {sub && <p className="text-xs text-muted mt-2">{sub}</p>}
    </div>
  );
}
