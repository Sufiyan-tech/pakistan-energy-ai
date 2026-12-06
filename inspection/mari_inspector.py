
from pathlib import Path
from inspector import inspect_report


PROJECT_ROOT = Path(__file__).resolve().parent.parent

PDF_PATH = (
    PROJECT_ROOT
    / "data"
    / "annual_reports"
    / "MARI"
    / "2025.pdf"
)

OUTPUT_DIR = (
    PROJECT_ROOT
    / "data"
    / "raw"
    / "inspection"
    / "MARI"
)


if __name__ == "__main__":
    inspect_report("MARI", PDF_PATH, OUTPUT_DIR)
