"""
Trains the transaction categorization model: character n-gram TF-IDF
(robust to the messy, code-like narrations in real bank/UPI data) feeding
a multinomial Logistic Regression classifier.

Character n-grams (not word tokens) matter here because real narrations
often glue merchant name + handle + IFSC + reference number together with
no spaces (e.g. 'UPI-SWIGGY-swiggy@icici-ICIC0000104-...') — a word
tokenizer would treat that whole blob as one out-of-vocabulary token.
"""
import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline

from generate_dataset import generate_dataset


def build_pipeline() -> Pipeline:
    return Pipeline(
        [
            (
                "tfidf",
                TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4), min_df=2, max_features=5000),
            ),
            (
                "clf",
                LogisticRegression(max_iter=1000, C=5.0),
            ),
        ]
    )


def main():
    rows = generate_dataset(samples_per_category=150)
    narrations = [r[0] for r in rows]
    categories = [r[1] for r in rows]

    X_train, X_test, y_train, y_test = train_test_split(
        narrations, categories, test_size=0.2, random_state=42, stratify=categories
    )

    pipeline = build_pipeline()
    pipeline.fit(X_train, y_train)

    y_pred = pipeline.predict(X_test)
    print(classification_report(y_test, y_pred))

    joblib.dump(pipeline, "categorizer_model.joblib")
    print("Saved model to categorizer_model.joblib")


if __name__ == "__main__":
    main()
