
from pathlib import Path
import re
import pdfplumber
import pandas as pd

PDF_PATH = Path("data/annual_reports/MARI/2025.pdf")
OUTPUT_DIR = Path("data/raw/MARI/balance_sheet")
OUTPUT_FILE = OUTPUT_DIR / "balance_sheet.csv"

PDF_PAGE = 177

METRICS = [
    # Equity and liabilities
    "Share capital",
    "Other reserves",
    "Unappropriated profit",
    "Non-controlling interests",
    "Long term financing",
    "Lease liabilities",
    "Deferred liabilities",
    "Deferred tax liability",
    "Trade and other payables",
    "Current portion of long term financing",
    "Current portion of lease liabilities",
    "Unclaimed dividend",
    "Provision for income tax",

    # Assets
    "Property, plant and equipment",
    "Development and production assets",
    "Exploration and evaluation assets",
    "Long term investments",
    "Right-of-use asset receivable from joint operating partners",
    "Long term loans and advances",
    "Long term deposits and prepayments",
    "Stores and spares",
    "Trade debts",
    "Short term loans and advances",
    "Short term prepayments",
    "Other receivables",
    "Current portion of right-of-use asset receivable from joint operating partners",
    "Short term investments",
    "Interest accrued",
    "Cash and bank balances",
    "Asset classified as held for sale",
]

NOTE_MAP = {
    "Share capital": "4",
    "Other reserves": "5",
    "Long term financing": "6",
    "Lease liabilities": "7",
    "Deferred liabilities": "8",
    "Deferred tax liability": "9",
    "Trade and other payables": "10",
    "Current portion of long term financing": "6",
    "Current portion of lease liabilities": "7",
    "Unclaimed dividend": "11",
    "Property, plant and equipment": "13",
    "Development and production assets": "14",
    "Exploration and evaluation assets": "15",
    "Long term investments": "16",
    "Right-of-use asset receivable from joint operating partners": "17",
    "Current portion of right-of-use asset receivable from joint operating partners": "17",
    "Long term loans and advances": "18",
    "Long term deposits and prepayments": "19",
    "Stores and spares": "20",
    "Trade debts": "21",
    "Short term loans and advances": "22",
    "Other receivables": "23",
    "Short term investments": "24",
    "Cash and bank balances": "25",
    "Asset classified as held for sale": "13",
}

# Match financial numbers, including commas and parentheses.
NUMBER_PATTERN = re.compile(
    r"\(?-?\d[\d,]*(?:\.\d+)?\)?"
)

def parse_number(token):
    if not token:
        return None

    token = token.replace(",", "").strip()
    negative = token.startswith("(") and token.endswith(")")

    token = token.strip("()")
    value = float(token) if "." in token else int(token)

    return -value if negative else value


def normalize(text):
    return re.sub(r"\s+", " ", text).strip().lower()


def extract_half(page, section):
    rows = []

    crop = (
        (0, 0, page.width / 2, page.height)
        if section == "equity_and_liabilities"
        else (page.width / 2, 0, page.width, page.height)
    )

    cropped = page.crop(crop)
    text = cropped.extract_text(
        x_tolerance=2,
        y_tolerance=3,
        layout=True
    ) or ""

    for line in text.splitlines():
        clean_line = normalize(line)

        if not clean_line:
            continue

        for metric in METRICS:
            metric_normalized = normalize(metric)

            if clean_line.startswith(metric_normalized):
                remainder = clean_line[len(metric_normalized):]

                tokens = NUMBER_PATTERN.findall(remainder)

                values = [
                    parse_number(token)
                    for token in tokens
                ]

                # Remove the note number when it is included in the extracted values.
                expected_note = NOTE_MAP.get(metric)

                if expected_note and values:
                    if values[0] == int(expected_note):
                        values = values[1:]

                # Skip rows that contain only a label or note number.
                if not values:
                    continue

                if len(values) >= 2:
                    fy2025, fy2024 = values[-2:]
                else:
                    fy2025 = values[0]
                    fy2024 = None

                # The final two numeric values are FY2025 and FY2024.
                if len(values) >= 2:
                    fy2025, fy2024 = values[-2:]
                elif len(values) == 1:
                    fy2025, fy2024 = values[0], None
                else:
                    fy2025, fy2024 = None, None

                rows.append({
                    "particulars": metric,
                    "note": NOTE_MAP.get(metric),
                    "fy2025": fy2025,
                    "fy2024": fy2024,
                    "section": section,
                    "company": "MARI",
                    "basis": "consolidated",
                    "pdf_page": PDF_PAGE,
                })

                break

    return rows


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    with pdfplumber.open(PDF_PATH) as pdf:
        page = pdf.pages[PDF_PAGE - 1]

        rows = []
        rows.extend(
            extract_half(page, "equity_and_liabilities")
        )
        rows.extend(
            extract_half(page, "assets")
        )

    df = pd.DataFrame(rows)

    df.to_csv(OUTPUT_FILE, index=False)

    print(f"Extracted rows: {len(df)}")
    print(f"Output: {OUTPUT_FILE}")
    print(df.to_string(index=False))


if __name__ == "__main__":
    main()
