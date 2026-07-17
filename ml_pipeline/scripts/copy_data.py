"""Copy CSV files from the project Data/ folder into ml_pipeline/data/."""

import shutil
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[2] / "Data"
DEST = Path(__file__).resolve().parents[1] / "data"


def main():
    DEST.mkdir(parents=True, exist_ok=True)
    for csv_path in SOURCE.glob("*.csv"):
        shutil.copy2(csv_path, DEST / csv_path.name)
        print(f"[OK] Copied {csv_path.name}")
    print(f"Done — {len(list(DEST.glob('*.csv')))} files in {DEST}")


if __name__ == "__main__":
    main()
