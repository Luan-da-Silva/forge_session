"""Core cleaning pipeline for rainfall data.

Provides individual, composable transformation functions for text columns,
date parsing, numeric normalisation, and deduplication.
"""

from __future__ import annotations

import logging

import pandas as pd

logger = logging.getLogger(__name__)


def clean_text_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Strip whitespace from all object columns and title-case the Region column.

    Args:
        df: Raw DataFrame whose object-dtype columns may contain leading/trailing
            whitespace and inconsistently cased region names.

    Returns:
        A copy of *df* with whitespace stripped from every string column and the
        ``Region`` column (if present) converted to title case.
    """
    df = df.copy()
    for col in df.select_dtypes(include="object").columns:
        df[col] = df[col].astype(str).str.strip()
    if "Region" in df.columns:
        df["Region"] = df["Region"].str.title()
    logger.debug("clean_text_columns: stripped whitespace and title-cased Region.")
    return df


def parse_dates(df: pd.DataFrame, col: str) -> pd.DataFrame:
    """Parse a date column and drop rows where parsing fails.

    Converts the column in-place (within a copy) using ``pd.to_datetime`` with
    ``errors='coerce'`` so that unparseable values become ``NaT``; those rows are
    then removed.

    Args:
        df: DataFrame containing the date column to parse.
        col: Name of the column to convert to ``datetime64``.

    Returns:
        A copy of *df* with *col* replaced by parsed datetimes and all rows that
        contained invalid dates removed.
    """
    df = df.copy()
    before = len(df)
    df[col] = pd.to_datetime(df[col], errors="coerce")
    df = df[df[col].notna()].copy()
    after = len(df)
    logger.debug("parse_dates: dropped %d rows with invalid '%s' values.", before - after, col)
    return df


def normalize_numeric(df: pd.DataFrame, col: str) -> pd.DataFrame:
    """Normalise a numeric column stored as strings.

    Performs the following transformations in order:

    1. Cast to ``str`` (handles any residual float ``NaN`` objects).
    2. Replace comma decimal separators with dots (e.g. ``"20,3"`` → ``"20.3"``).
    3. Remove all space characters.
    4. Coerce to ``float``; values that cannot be converted become ``NaN``.
    5. Impute remaining ``NaN`` values with the column median.

    Args:
        df: DataFrame containing the column to normalise.
        col: Name of the column to normalise.

    Returns:
        A copy of *df* with *col* replaced by clean ``float64`` values.
    """
    df = df.copy()
    series = (
        df[col]
        .astype(str)
        .str.replace(",", ".", regex=False)
        .str.replace(" ", "", regex=False)
    )
    series = pd.to_numeric(series, errors="coerce")
    median_val = series.median(skipna=True)
    df[col] = series.fillna(median_val)
    logger.debug("normalize_numeric: normalised '%s'; median=%.4f.", col, median_val)
    return df


def deduplicate(df: pd.DataFrame, subset: list[str]) -> pd.DataFrame:
    """Remove duplicate rows based on a column subset.

    Args:
        df: DataFrame that may contain duplicate rows.
        subset: List of column names to use as the uniqueness key.

    Returns:
        A copy of *df* with duplicate rows removed, keeping the first occurrence,
        and the index reset.
    """
    before = len(df)
    df = df.drop_duplicates(subset=subset).reset_index(drop=True)
    after = len(df)
    logger.debug("deduplicate: removed %d duplicate rows.", before - after)
    return df
