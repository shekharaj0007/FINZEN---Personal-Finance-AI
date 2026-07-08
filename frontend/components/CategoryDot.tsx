const CATEGORY_COLORS: Record<string, string> = {
  food_dining: "#b5854b",
  groceries: "#0f6e5c",
  transport: "#3b6ea5",
  shopping: "#9b5de5",
  utilities: "#6b7280",
  entertainment: "#c2478a",
  rent_housing: "#14171f",
  healthcare: "#b23a2e",
  investment: "#0f6e5c",
  income: "#0f6e5c",
  uncategorized: "#a3a3a3",
};

export function categoryColor(category: string | null): string {
  return CATEGORY_COLORS[category || "uncategorized"] || CATEGORY_COLORS.uncategorized;
}

export default function CategoryDot({ category }: { category: string | null }) {
  return (
    <span
      className="inline-block h-2 w-2 rounded-full shrink-0"
      style={{ backgroundColor: categoryColor(category) }}
      title={category || "uncategorized"}
    />
  );
}
