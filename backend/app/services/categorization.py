"""
Categorization Service (see architecture diagram).

Loads a trained TF-IDF (char n-gram) + Logistic Regression classifier —
see /ml/categorization/train.py for the training script and
/ml/categorization/generate_dataset.py for how the training data was built.

Falls back to keyword matching when:
  - the model file isn't present (e.g. fresh clone before running train.py), or
  - the model's own confidence is below CONFIDENCE_FLOOR — better to give a
    lower-confidence keyword-based guess (or "uncategorized") than a
    confident-looking wrong answer from a model that's never seen this
    merchant before.

NOTE ON TRAINING DATA: the shipped model was trained on synthetically
generated narrations (realistic UPI/NEFT formatting, but templated
merchant names). It generalizes reasonably to unseen merchants that share
vocabulary with training categories (e.g. new pharmacy chains still say
"PHARMACY"), but will be less confident on genuinely novel merchant types.
Retrain on real, labeled transaction narrations as soon as you have them —
see /ml/categorization/README.md.
"""
from dataclasses import dataclass
from pathlib import Path

CONFIDENCE_FLOOR = 0.40
MODEL_PATH = Path(__file__).resolve().parent.parent / "ml_models" / "categorizer_model.joblib"

CATEGORY_KEYWORDS: dict[str, list[str]] = {
    "food_dining": ["zomato", "swiggy", "restaurant", "cafe", "dominos", "starbucks"],
    "groceries": ["bigbasket", "blinkit", "zepto", "dmart", "grocery", "dunzo"],
    "transport": ["uber", "ola", "rapido", "irctc", "petrol", "fuel", "metro"],
    "shopping": ["amazon", "flipkart", "myntra", "ajio"],
    "utilities": ["electricity", "airtel", "jio", "vodafone", "water bill", "broadband"],
    "entertainment": ["netflix", "hotstar", "spotify", "bookmyshow", "prime video"],
    "rent_housing": ["rent", "landlord", "housing society"],
    "healthcare": ["pharmacy", "apollo", "hospital", "clinic", "practo", "pharmeasy", "pharm"],
    "investment": ["sip", "mutual fund", "zerodha", "groww", "nps"],
    "income": ["salary", "credit interest", "refund"],
    "cash_withdrawal": ["atm", "cash wdl"],
    "loan_emi": ["emi", "loan"],
    "insurance": ["premium", "lic", "insurance", "policybazaar"],
}


@dataclass
class CategorizationResult:
    category: str
    confidence: float
    method: str  # "ml" | "keyword" | "none"


def _keyword_categorize(merchant: str | None, description: str | None) -> CategorizationResult:
    haystack = f"{merchant or ''} {description or ''}".lower()
    for category, keywords in CATEGORY_KEYWORDS.items():
        for kw in keywords:
            if kw in haystack:
                return CategorizationResult(category=category, confidence=0.75, method="keyword")
    return CategorizationResult(category="uncategorized", confidence=0.30, method="none")


class MLCategorizer:
    def __init__(self):
        self._model = None
        self._load_model()

    def _load_model(self):
        if MODEL_PATH.exists():
            import joblib

            self._model = joblib.load(MODEL_PATH)

    def categorize(self, merchant: str | None, description: str | None) -> CategorizationResult:
        text = f"{merchant or ''} {description or ''}".strip()

        if self._model is not None and text:
            proba = self._model.predict_proba([text])[0]
            best_idx = proba.argmax()
            category = self._model.classes_[best_idx]
            confidence = float(proba[best_idx])

            if confidence >= CONFIDENCE_FLOOR:
                return CategorizationResult(category=category, confidence=confidence, method="ml")

        # Model unavailable, empty input, or low-confidence ML prediction —
        # fall back to keyword matching rather than trust a shaky guess.
        return _keyword_categorize(merchant, description)


categorizer = MLCategorizer()
