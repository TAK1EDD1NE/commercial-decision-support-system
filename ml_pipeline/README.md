# ML Pipeline — GICA Commercial Team

Revenue prediction, client segmentation, and discount recommendation for GICA cement company.

## Setup

```bash
pip install -r requirements.txt
```

## Usage

```bash
# Copy raw data
python -m scripts.copy_data

# Load all CSVs
python -c "from ml_pipeline.preprocessing.loader import load_all_csvs; tables = load_all_csvs('data')"
```

## Project Structure

```
ml_pipeline/
├── ml_pipeline/          # Main package
│   ├── config.py         # Paths, constants, column mappings
│   ├── preprocessing/    # Data loading and cleaning
│   └── utils/            # Utility functions
├── tests/                # Pytest test suite
├── scripts/              # Standalone scripts
├── data/                 # Copied CSV data
├── feature_store/        # Generated features
└── outputs/              # Forecasts, segments, discounts
```
