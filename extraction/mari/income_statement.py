from pathlib import Path
import re
import pdfplumber
import pandas as pd

PDF_PATH = Path("data/annual_reports/MARI/2025.pdf")
OUTPUT_DIR = Path("data/raw/MARI/income_statement")

PDF_PAGE = 178

# Matches financial values, including negatives, parentheses and dashes.
NUMBER_PATTERN = re.compile(
    r'\(?-?\d[\d,]*(?:\.\d+)?\)?|(?<!\S)-(?!\S)'
)


def extract_income_statement():

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    extracted_rows = []

    with pdfplumber.open(PDF_PATH) as pdf:

        page = pdf.pages[PDF_PAGE - 1]

        # Isolate the left-hand statement.
        left_page = page.crop((
            0,
            0,
            page.width / 2,
            page.height
        ))

        text = left_page.extract_text(
            x_tolerance=2,
            y_tolerance=3,
            layout=True
        )

        if not text:
            raise ValueError("No text extracted from the PDF page.")

        # Save the original extracted text for debugging.
        (OUTPUT_DIR / "left_statement.txt").write_text(
            text,
            encoding="utf-8"
        )

        started = False

        for line in text.splitlines():

            line = line.strip()

            if not line:
                continue

            # Start reading after the financial statement headings.
            if "Rupees in thousand" in line:
                started = True
                continue

            if not started:
                continue

            # Stop before the notes/signature section.
            if "annexed notes" in line.lower():
                break

            matches = list(NUMBER_PATTERN.finditer(line))

            # We need two financial-year values.
            if len(matches) < 2:
                continue

            # Last two numeric values are FY2025 and FY2024.
            fy2025 = matches[-2].group().strip()
            fy2024 = matches[-1].group().strip()

            # Everything before the first financial value
            # contains the particulars and possibly the note.
            prefix = line[:matches[-2].start()].strip()

            # Identify a note number at the end of the particulars.
            note = ""

            note_match = re.search(
                r'\s+(\d+(?:\.\d+)?)\s*$',
                prefix
            )

            if note_match:
                note = note_match.group(1)
                particulars = prefix[:note_match.start()].strip()
            else:
                particulars = prefix

            extracted_rows.append({
                "particulars": particulars,
                "note": note,
                "fy2025": fy2025,
                "fy2024": fy2024,
                "company": "MARI",
                "basis": "consolidated",
                "pdf_page": PDF_PAGE
            })

    df = pd.DataFrame(extracted_rows)

    output_file = OUTPUT_DIR / "income_statement.csv"

    df.to_csv(output_file, index=False)

    print("\nExtracted Income Statement:\n")
    print(df.to_string(index=False))

    print(f"\nTotal rows extracted: {len(df)}")
    print(f"CSV saved to: {output_file}")


if __name__ == "__main__":
    extract_income_statement()