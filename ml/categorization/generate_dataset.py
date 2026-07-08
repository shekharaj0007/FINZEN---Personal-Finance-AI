"""
Generates a synthetic but realistically-shaped training set for the
transaction categorization model — bank/UPI narration strings the way they
actually look in AA data and SMS (merchant codes, reference numbers, noise),
not clean merchant names. This matters: a model trained only on clean
merchant names would fail hard on real narrations like
'UPI-SWIGGY-swiggy@icici-ICIC0000104-450112233-Payment'.

Swap this for real (anonymized, labeled) transaction narrations as soon as
you have production data — synthetic data gets the pipeline working end to
end but will not match the vocabulary of real user narrations perfectly.
"""
import csv
import random

random.seed(42)

MERCHANTS: dict[str, list[str]] = {
    "food_dining": [
        "SWIGGY", "ZOMATO", "DOMINOS PIZZA", "MCDONALDS", "STARBUCKS COFFEE",
        "CAFE COFFEE DAY", "BARBEQUE NATION", "HALDIRAM", "SUBWAY", "KFC INDIA",
        "BURGER KING", "FAASOS", "BEHROUZ BIRYANI", "THEOBROMA", "CHAI POINT",
    ],
    "groceries": [
        "BIGBASKET", "BLINKIT", "ZEPTO", "DMART", "MORE SUPERMARKET",
        "RELIANCE FRESH", "NATURES BASKET", "GROFERS", "SPENCERS RETAIL", "JIOMART GROCERY",
    ],
    "transport": [
        "UBER INDIA", "OLA CABS", "RAPIDO", "IRCTC", "INDIAN OIL PETROL",
        "HP PETROL PUMP", "BPCL FUEL", "DELHI METRO", "BMTC BUS", "REDBUS",
    ],
    "shopping": [
        "AMAZON.IN", "FLIPKART", "MYNTRA", "AJIO", "NYKAA",
        "TATA CLIQ", "MEESHO", "H AND M", "ZARA INDIA", "DECATHLON",
    ],
    "utilities": [
        "BSES ELECTRICITY", "AIRTEL POSTPAID", "JIO RECHARGE", "VODAFONE IDEA",
        "TATA POWER BILL", "ACT FIBERNET", "MAHANAGAR GAS", "DELHI JAL BOARD", "ADANI ELECTRICITY",
    ],
    "entertainment": [
        "NETFLIX", "HOTSTAR", "SPOTIFY", "BOOKMYSHOW", "PRIME VIDEO",
        "SONY LIV", "ZEE5", "PVR CINEMAS", "INOX MOVIES", "YOUTUBE PREMIUM",
    ],
    "rent_housing": [
        "RENT PAYMENT", "NOBROKER RENT", "HOUSING SOCIETY MAINTENANCE",
        "MAGICBRICKS RENT", "NESTAWAY RENT",
    ],
    "healthcare": [
        "APOLLO PHARMACY", "PRACTO", "FORTIS HOSPITAL", "MAX HEALTHCARE",
        "1MG PHARMACY", "NETMEDS", "MEDPLUS", "AIIMS HOSPITAL", "CULT FIT",
    ],
    "investment": [
        "ZERODHA", "GROWW", "SIP MUTUAL FUND", "NPS CONTRIBUTION", "UPSTOX",
        "ICICI DIRECT", "HDFC SECURITIES", "PAYTM MONEY", "KUVERA MF",
    ],
    "income": [
        "SALARY CREDIT", "NEFT SALARY", "INTEREST CREDIT", "REFUND CREDIT",
        "IMPS SALARY CREDIT", "BONUS CREDIT",
    ],
    "cash_withdrawal": [
        "ATM WDL", "ATM CASH WITHDRAWAL", "CASH WDL NEFT", "SBI ATM", "HDFC ATM CASH",
    ],
    "loan_emi": [
        "HOME LOAN EMI", "PERSONAL LOAN EMI", "CAR LOAN EMI", "BAJAJ FINSERV EMI", "HDFC EMI",
    ],
    "insurance": [
        "LIC PREMIUM", "HDFC LIFE PREMIUM", "ICICI PRUDENTIAL", "STAR HEALTH INSURANCE", "POLICYBAZAAR",
    ],
}

NARRATION_TEMPLATES = [
    "UPI-{merchant}-{handle}@{bank}-{ifsc}-{ref}-Payment",
    "{merchant} PURCHASE {ref}",
    "POS {merchant} {city} {ref}",
    "NEFT-{ref}-{merchant}",
    "IMPS/{ref}/{merchant}",
    "{merchant}",
    "{merchant} ORDER {ref}",
    "BILLPAY {merchant} {ref}",
    "{merchant}-{ref}",
    "TXN {ref} {merchant}",
]

BANKS = ["icici", "hdfc", "sbi", "axis", "kotak"]
IFSCS = ["ICIC0000104", "HDFC0001234", "SBIN0005678", "UTIB0009876", "KKBK0002345"]
CITIES = ["BANGALORE", "MUMBAI", "DELHI", "PUNE", "HYDERABAD", "CHENNAI"]


def random_ref() -> str:
    return "".join(random.choices("0123456789", k=random.choice([9, 10, 12])))


def random_handle(merchant: str) -> str:
    return merchant.lower().replace(" ", "").replace(".", "")[:10]


def generate_narration(merchant: str) -> str:
    template = random.choice(NARRATION_TEMPLATES)
    return template.format(
        merchant=merchant,
        handle=random_handle(merchant),
        bank=random.choice(BANKS),
        ifsc=random.choice(IFSCS),
        ref=random_ref(),
        city=random.choice(CITIES),
    )


def generate_dataset(samples_per_category: int = 120) -> list[tuple[str, str]]:
    rows = []
    for category, merchants in MERCHANTS.items():
        for _ in range(samples_per_category):
            merchant = random.choice(merchants)
            narration = generate_narration(merchant)
            rows.append((narration, category))
    random.shuffle(rows)
    return rows


if __name__ == "__main__":
    rows = generate_dataset()
    with open("transactions_dataset.csv", "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["narration", "category"])
        writer.writerows(rows)
    print(f"Wrote {len(rows)} rows to transactions_dataset.csv")
