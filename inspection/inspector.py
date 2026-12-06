
from pathlib import Path
import re
import csv
import fitz


SECTION_KEYWORDS = {
    "financial_statements": [
        "statement of profit or loss",
        "statement of financial position",
        "balance sheet",
        "profit and loss",
        "income statement",
        "total assets",
        "total liabilities",
    ],
    "cash_flow": [
        "statement of cash flows",
        "cash flows from operating activities",
        "cash generated from operations",
        "cash and cash equivalents",
        "capital expenditure",
    ],
    "financial_highlights": [
        "financial highlights",
        "financial performance",
        "six years at a glance",
        "six year summary",
        "key financial indicators",
    ],
    "operations": [
        "production",
        "oil production",
        "gas production",
        "hydrocarbon production",
        "barrels of oil equivalent",
        "boe",
    ],
    "reserves": [
        "proved reserves",
        "proven reserves",
        "probable reserves",
        "2p reserves",
        "reserves replacement ratio",
        "reserve replacement",
    ],
    "exploration": [
        "exploration wells",
        "exploratory wells",
        "wells drilled",
        "discoveries",
        "exploration activities",
    ],
    "development": [
        "development wells",
        "development expenditure",
        "development activities",
        "field development",
    ],
    "risk_management": [
        "risk management",
        "principal risks",
        "risk factors",
        "commodity price risk",
        "foreign exchange risk",
        "operational risk",
    ],
    "management_discussion": [
        "chairman's review",
        "chief executive",
        "management discussion",
        "future outlook",
        "business outlook",
        "operational performance",
    ],
}


def clean_text(text):
    text = text.lower()
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def extract_preview(text, keywords, max_length=350):
    normalized = clean_text(text)

    for keyword in keywords:
        position = normalized.find(keyword.lower())

        if position >= 0:
            start = max(0, position - 100)
            end = min(len(normalized), position + max_length)
            return normalized[start:end]

    return normalized[:max_length]


def inspect_report(company, pdf_path, output_dir):

    print(f"\nInspecting {company}")
    print(f"PDF: {pdf_path}")

    if not pdf_path.exists():
        raise FileNotFoundError(f"PDF not found: {pdf_path}")

    document = fitz.open(pdf_path)

    inventory = []
    candidates = []

    print(f"Total PDF pages: {len(document)}")

    for page_index, page in enumerate(document):

        pdf_page = page_index + 1
        text = page.get_text("text")
        normalized = clean_text(text)

        inventory.append({
            "company": company,
            "pdf_page": pdf_page,
            "character_count": len(text),
            "has_text": bool(normalized),
            "text_preview": text[:250].replace("\n", " ").strip(),
        })

        if not normalized:
            continue

        for section, keywords in SECTION_KEYWORDS.items():

            matched = [
                keyword for keyword in keywords
                if keyword.lower() in normalized
            ]

            if matched:
                candidates.append({
                    "company": company,
                    "section": section,
                    "pdf_page": pdf_page,
                    "matched_keywords": "; ".join(matched),
                    "preview": extract_preview(text, matched),
                })

    document.close()

    output_dir.mkdir(parents=True, exist_ok=True)

    save_csv(
        output_dir / "page_inventory.csv",
        inventory,
        [
            "company",
            "pdf_page",
            "character_count",
            "has_text",
            "text_preview",
        ],
    )

    save_csv(
        output_dir / "candidate_pages.csv",
        candidates,
        [
            "company",
            "section",
            "pdf_page",
            "matched_keywords",
            "preview",
        ],
    )

    print(f"Pages inspected: {len(inventory)}")
    print(f"Candidate matches: {len(candidates)}")
    print(f"Results saved to: {output_dir}")


def save_csv(file_path, rows, fieldnames):

    with file_path.open(
        "w",
        newline="",
        encoding="utf-8-sig"
    ) as file:

        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
