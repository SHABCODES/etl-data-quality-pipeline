import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.config import RAW_DIR
from src.pipeline.etl import run_pipeline


def main():
    csv_path = RAW_DIR / "orders_legacy_export.csv"
    json_path = RAW_DIR / "orders_api_feed.json"

    result = run_pipeline(csv_path, json_path)

    print("Pipeline run complete.")
    print(f"  run_id:           {result['run_id']}")
    print(f"  total_records:    {result['total_records']}")
    print(f"  valid_count:      {result['valid_count']}")
    print(f"  invalid_count:    {result['invalid_count']}")
    print(f"  duplicate_count:  {result['duplicate_count']}")
    print(f"  pass_rate:        {result['pass_rate']:.1%}")
    print(f"  duration_seconds: {result['duration_seconds']:.2f}")


if __name__ == "__main__":
    main()
