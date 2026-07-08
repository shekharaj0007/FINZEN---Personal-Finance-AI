"""
Parses decrypted FI data payloads into the flat transaction shape the rest
of the app expects. Schema follows ReBIT's DEPOSIT FI type JSON structure —
see https://api.rebit.org.in for the full spec across all 23 FI types.
This scaffold only handles DEPOSIT (bank account) data; TERM_DEPOSIT,
MUTUAL_FUNDS, etc. would each need their own parser function here.
"""
import json


def parse_deposit_transactions(decrypted_payload: bytes) -> list[dict]:
    """Expects a JSON payload shaped like:
    {
      "Transactions": {
        "Transaction": [
          {"type": "DEBIT", "amount": "450.00", "narration": "SWIGGY ORDER", "valueDate": "2026-07-01"},
          ...
        ]
      }
    }
    Returns a list of {"amount": float, "narration": str, "date": "YYYY-MM-DD"}
    with DEBIT amounts negative and CREDIT amounts positive, matching the
    sign convention used by app.models.finance.Transaction.
    """
    try:
        data = json.loads(decrypted_payload)
    except json.JSONDecodeError:
        # Real FIP responses can also come back as XML depending on the
        # consent's requested format — an XML parser branch would go here.
        return []

    raw_txns = data.get("Transactions", {}).get("Transaction", [])
    parsed = []
    for t in raw_txns:
        try:
            amount = float(t.get("amount", 0))
        except (TypeError, ValueError):
            continue
        if str(t.get("type", "")).upper() == "DEBIT":
            amount = -abs(amount)
        else:
            amount = abs(amount)

        parsed.append(
            {
                "amount": amount,
                "narration": t.get("narration", "Unknown"),
                "date": (t.get("valueDate") or t.get("transactionTimestamp") or "")[:10],
            }
        )
    return parsed
