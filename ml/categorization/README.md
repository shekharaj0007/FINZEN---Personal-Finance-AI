# Transaction Categorization Model

Trains the classifier used by `backend/app/services/categorization.py`.

## Files
- `generate_dataset.py` — builds a synthetic but realistically-formatted
  training set (UPI/NEFT/POS-style narrations, not clean merchant names).
- `train.py` — trains a char n-gram TF-IDF + Logistic Regression pipeline,
  prints a classification report, saves `categorizer_model.joblib`.

## Retraining

```bash
cd ml/categorization
python3 -m venv venv && source venv/bin/activate
pip install scikit-learn joblib
python3 generate_dataset.py   # writes transactions_dataset.csv
python3 train.py              # writes categorizer_model.joblib
cp categorizer_model.joblib ../../backend/app/ml_models/
```

## Known limitation — read before trusting the accuracy numbers

`train.py`'s classification report will show ~100% accuracy. That's
expected and *not* a meaningful production accuracy number — the test
split is drawn from the same synthetic templates as the training set, so
it mostly proves the pipeline runs, not that the model generalizes.

What actually matters is behavior on **unseen merchants**, which is more
mixed — a completely novel merchant (not in any training template) can
land anywhere from correct-with-low-confidence to wrong. This is why
`categorization.py` enforces a confidence floor (0.40) and falls back to
keyword matching below it, rather than trusting every model prediction.

**Before shipping this to real users**: retrain on real, labeled
transaction narrations from actual AA/bank data as soon as you have a few
thousand of them. The synthetic generator gets the end-to-end pipeline
(featurization, confidence thresholding, fallback logic) working and
testable today, but it is not a substitute for real training data.
