# rainfall_cleaner

A production-ready Python package for cleaning messy rainfall CSV data.

## Description

`rainfall_cleaner` transforms raw, messy rainfall datasets — which often contain
mixed date formats, comma decimal separators, duplicate rows, inconsistent casing,
and junk entries — into clean, analysis-ready CSV files.

The package extracts the cleaning logic from an exploratory Jupyter notebook into
fully typed, documented, and tested Python modules.

## Installation

```bash
pip install -e .
```

To also install development dependencies (pytest):

```bash
pip install -e ".[dev]"
```

## Quick Start

```python
from pathlib import Path
from rainfall_cleaner import clean_rainfall

cleaned_df = clean_rainfall(
    input_path=Path("data/messy_rainfall.csv"),
    output_dir=Path("results/"),
)
print(cleaned_df)
```

The pipeline writes two artifacts to `output_dir`:
- `cleaned_rainfall.csv` — the cleaned dataset
- `summary.txt` — descriptive statistics (`DataFrame.describe()`)

## Usage Example

Given a raw CSV such as:

```
Date,Rainfall(mm),Region,Note
2024-01-01, 12.5 ,North,ok
01/02/2024,NaN,south,error
2024/01/03,15.0,EAST,ok
,,,missing
2024-01-05,"20,3",north,ok
junk_row,junk_value,??,not needed
2024-01-05,"20,3",north,ok
```

Running the pipeline produces:

```
        Date Region  Rainfall(mm)
0 2024-01-01  North          12.5
1 2024-01-05  North          20.3
```

## API Reference

### `rainfall_cleaner.clean_rainfall(input_path, output_dir)`

Full end-to-end pipeline.

| Parameter | Type | Description |
|-----------|------|-------------|
| `input_path` | `pathlib.Path` | Path to the raw messy CSV |
| `output_dir` | `pathlib.Path` | Directory for output files (created if absent) |

**Returns:** `pd.DataFrame` — the cleaned DataFrame with columns `Date`, `Region`, `Rainfall(mm)`.

---

### `rainfall_cleaner.cleaning` module

| Function | Signature | Description |
|----------|-----------|-------------|
| `clean_text_columns` | `(df) → DataFrame` | Strip whitespace; title-case `Region` |
| `parse_dates` | `(df, col) → DataFrame` | Parse dates; drop unparseable rows |
| `normalize_numeric` | `(df, col) → DataFrame` | Comma→dot, coerce to float, median imputation |
| `deduplicate` | `(df, subset) → DataFrame` | Drop duplicate rows on key columns |

### `rainfall_cleaner.io` module

| Function | Signature | Description |
|----------|-----------|-------------|
| `load_raw` | `(path) → DataFrame` | Read a raw CSV file |
| `save_cleaned` | `(df, path)` | Write cleaned DataFrame to CSV |
| `save_summary` | `(df, path)` | Write descriptive statistics to text file |

### `rainfall_cleaner.plotting` module

| Function | Signature | Description |
|----------|-----------|-------------|
| `plot_rainfall` | `(df, path)` | Save a per-region rainfall line plot (PNG) |

## Running Tests

```bash
python -m pytest tests/ -v
```

## Project Structure

```
rainfall_cleaner/
    __init__.py      # Public API
    cleaning.py      # Text, date, numeric, dedup transforms
    io.py            # Load/save helpers + pipeline entry point
    plotting.py      # Matplotlib visualisation
tests/
    test_cleaning.py
    test_io.py
pyproject.toml
README.md
```
