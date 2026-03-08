"""I/O helpers for the rainfall cleaning pipeline.

Handles loading raw CSV data, persisting cleaned outputs, and orchestrating
the full end-to-end pipeline via :func:`clean_rainfall`.
"""

from __future__ import annotations

import logging
from pathlib import Path

import pandas as pd

from rainfall_cleaner.cleaning import (
    clean_text_columns,
    deduplicate,
    normalize_numeric,
    parse_dates,
)

logger = logging.getLogger(__name__)


def load_raw(path: Path) -> pd.DataFrame:
    """Load a raw CSV file into a DataFrame.

    Args:
        path: Filesystem path to the CSV file to read.

    Returns:
        A DataFrame containing all rows and columns from the CSV.

    Raises:
        FileNotFoundError: If *path* does not exist.
    """
    path = Path(path)
    logger.info("Loading raw data from: %s", path)
    return pd.read_csv(path)


def save_cleaned(df: pd.DataFrame, path: Path) -> None:
    """Write a cleaned DataFrame to CSV.

    Args:
        df: Cleaned DataFrame to persist.
        path: Destination file path (parent directory must exist).
    """
    path = Path(path)
    df.to_csv(path, index=False)
    logger.info("Saved cleaned CSV to: %s", path)


def save_summary(df: pd.DataFrame, path: Path) -> None:
    """Write descriptive statistics for a DataFrame to a text file.

    Args:
        df: DataFrame whose statistics should be written.
        path: Destination file path (parent directory must exist).
    """
    path = Path(path)
    summary = df.describe(include="all").to_string()
    path.write_text(summary, encoding="utf-8")
    logger.info("Saved summary to: %s", path)


def clean_rainfall(input_path: Path, output_dir: Path) -> pd.DataFrame:
    """Full pipeline: load → clean → save.  Returns the cleaned DataFrame.

    The pipeline performs the following steps in order:

    1. Load the raw CSV from *input_path*.
    2. Strip whitespace and standardise casing on text columns.
    3. Parse the ``Date`` column; drop rows with unparseable dates.
    4. Normalise the ``Rainfall(mm)`` column (comma decimals, median imputation).
    5. Deduplicate on ``(Date, Region)``.
    6. Select and sort the final columns.
    7. Save ``cleaned_rainfall.csv`` and ``summary.txt`` to *output_dir*.

    Args:
        input_path: Path to the raw messy CSV file.
        output_dir: Directory where cleaned outputs will be written.  Created
            automatically if it does not exist.

    Returns:
        The cleaned DataFrame with columns ``Date``, ``Region``, and
        ``Rainfall(mm)``.
    """
    input_path = Path(input_path)
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    df = load_raw(input_path)
    df = clean_text_columns(df)
    df = parse_dates(df, "Date")
    df = normalize_numeric(df, "Rainfall(mm)")
    df = deduplicate(df, subset=["Date", "Region"])

    # Select and tidy the final columns
    clean = df[["Date", "Region", "Rainfall(mm)"]].copy()
    clean = clean.sort_values(["Date", "Region"]).reset_index(drop=True)

    save_cleaned(clean, output_dir / "cleaned_rainfall.csv")
    save_summary(clean, output_dir / "summary.txt")

    logger.info("Pipeline complete.  %d rows in cleaned output.", len(clean))
    return clean
