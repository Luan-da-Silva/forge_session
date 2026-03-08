"""Tests for rainfall_cleaner.cleaning module."""

from __future__ import annotations

import pandas as pd
import pytest

from rainfall_cleaner.cleaning import (
    clean_text_columns,
    deduplicate,
    normalize_numeric,
    parse_dates,
)


class TestCleanTextColumns:
    def test_strips_whitespace_from_string_columns(self) -> None:
        df = pd.DataFrame({"Note": ["  ok  ", " error ", "  ok"]})
        result = clean_text_columns(df)
        assert result["Note"].tolist() == ["ok", "error", "ok"]

    def test_title_cases_region(self) -> None:
        df = pd.DataFrame({"Region": ["  north  ", "SOUTH", " east"]})
        result = clean_text_columns(df)
        assert result["Region"].tolist() == ["North", "South", "East"]

    def test_no_region_column_is_harmless(self) -> None:
        df = pd.DataFrame({"Note": [" a ", " b "]})
        result = clean_text_columns(df)
        assert result["Note"].tolist() == ["a", "b"]

    def test_returns_copy_not_inplace(self) -> None:
        df = pd.DataFrame({"Region": ["north"]})
        result = clean_text_columns(df)
        assert df["Region"].iloc[0] == "north", "Original should be unchanged."
        assert result["Region"].iloc[0] == "North"

    def test_mixed_whitespace_stripped(self) -> None:
        df = pd.DataFrame({"Region": ["\tnorth\t", "  SOUTH  "]})
        result = clean_text_columns(df)
        # str.strip removes tabs and spaces; title-case applied after
        assert result["Region"].tolist() == ["North", "South"]


class TestParseDates:
    def test_valid_dates_are_parsed(self) -> None:
        df = pd.DataFrame({"Date": ["2024-01-01", "2024-01-05"]})
        result = parse_dates(df, "Date")
        assert len(result) == 2
        assert pd.api.types.is_datetime64_any_dtype(result["Date"])

    def test_invalid_dates_are_dropped(self) -> None:
        df = pd.DataFrame({"Date": ["2024-01-01", "junk_row", "", "2024-01-05"]})
        result = parse_dates(df, "Date")
        assert len(result) == 2
        assert "junk_row" not in result["Date"].astype(str).tolist()

    def test_no_nat_values_remain(self) -> None:
        df = pd.DataFrame({"Date": ["2024-01-01", "not-a-date"]})
        result = parse_dates(df, "Date")
        assert result["Date"].isna().sum() == 0

    def test_returns_copy_not_inplace(self) -> None:
        df = pd.DataFrame({"Date": ["2024-01-01", "bad"]})
        result = parse_dates(df, "Date")
        assert len(df) == 2, "Original DataFrame should be unchanged."
        assert len(result) == 1

    def test_custom_column_name(self) -> None:
        df = pd.DataFrame({"timestamp": ["2024-06-15", "nope"]})
        result = parse_dates(df, "timestamp")
        assert len(result) == 1
        assert pd.api.types.is_datetime64_any_dtype(result["timestamp"])


class TestNormalizeNumeric:
    def test_comma_decimal_converted(self) -> None:
        df = pd.DataFrame({"Rainfall(mm)": ["20,3"]})
        result = normalize_numeric(df, "Rainfall(mm)")
        assert result["Rainfall(mm)"].iloc[0] == pytest.approx(20.3)

    def test_spaces_removed(self) -> None:
        df = pd.DataFrame({"Rainfall(mm)": [" 12.5 "]})
        result = normalize_numeric(df, "Rainfall(mm)")
        assert result["Rainfall(mm)"].iloc[0] == pytest.approx(12.5)

    def test_nan_imputed_with_median(self) -> None:
        # median of [20.3, 12.5, 15.0] = 15.0
        df = pd.DataFrame({"Rainfall(mm)": ["20,3", "12.5", "nan", "15.0"]})
        result = normalize_numeric(df, "Rainfall(mm)")
        assert result["Rainfall(mm)"].isna().sum() == 0
        assert result["Rainfall(mm)"].iloc[2] == pytest.approx(15.0)

    def test_no_nan_remaining(self) -> None:
        df = pd.DataFrame({"Rainfall(mm)": ["1.0", "junk", "3.0"]})
        result = normalize_numeric(df, "Rainfall(mm)")
        assert result["Rainfall(mm)"].isna().sum() == 0

    def test_returns_copy_not_inplace(self) -> None:
        df = pd.DataFrame({"Rainfall(mm)": ["20,3"]})
        normalize_numeric(df, "Rainfall(mm)")
        assert df["Rainfall(mm)"].iloc[0] == "20,3", "Original should be unchanged."

    def test_result_is_float_dtype(self) -> None:
        df = pd.DataFrame({"Rainfall(mm)": ["1.5", "2.0"]})
        result = normalize_numeric(df, "Rainfall(mm)")
        assert pd.api.types.is_float_dtype(result["Rainfall(mm)"])


class TestDeduplicate:
    def test_removes_exact_duplicates(self) -> None:
        df = pd.DataFrame({
            "Date": pd.to_datetime(["2024-01-01", "2024-01-01", "2024-01-02"]),
            "Region": ["North", "North", "South"],
            "Rainfall(mm)": [12.5, 12.5, 15.0],
        })
        result = deduplicate(df, subset=["Date", "Region"])
        assert len(result) == 2

    def test_no_duplicates_unchanged(self) -> None:
        df = pd.DataFrame({
            "Date": pd.to_datetime(["2024-01-01", "2024-01-02"]),
            "Region": ["North", "South"],
        })
        result = deduplicate(df, subset=["Date", "Region"])
        assert len(result) == 2

    def test_keeps_first_occurrence(self) -> None:
        df = pd.DataFrame({
            "Date": pd.to_datetime(["2024-01-01", "2024-01-01"]),
            "Region": ["North", "North"],
            "Value": [10, 99],
        })
        result = deduplicate(df, subset=["Date", "Region"])
        assert result["Value"].iloc[0] == 10

    def test_index_is_reset(self) -> None:
        df = pd.DataFrame({
            "Date": pd.to_datetime(["2024-01-01", "2024-01-01", "2024-01-02"]),
            "Region": ["North", "North", "South"],
        })
        result = deduplicate(df, subset=["Date", "Region"])
        assert list(result.index) == list(range(len(result)))

    def test_returns_copy_not_inplace(self) -> None:
        df = pd.DataFrame({
            "Date": pd.to_datetime(["2024-01-01", "2024-01-01"]),
            "Region": ["North", "North"],
        })
        result = deduplicate(df, subset=["Date", "Region"])
        assert len(df) == 2, "Original DataFrame should be unchanged."
        assert len(result) == 1
