import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.config import PROCESSED_DIR
from src.reporting.quality_report import generate_report


def main():
    report = generate_report()
    print(report)
    out_path = PROCESSED_DIR / "data_quality_report.md"
    out_path.write_text(report)
    print(f"\nReport written to {out_path}")


if __name__ == "__main__":
    main()
