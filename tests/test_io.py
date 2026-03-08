"""Tests for rainfall_cleaner.io module."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from rainfall_cleaner.io import clean_rainfall, load_raw, save_cleaned, save_summary


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

MESSY_ROWS = [
    {"Date": "2024-01-01", "Rainfall(mm)": " 12.5 ", "Region": "North", "Note": "ok"},
    {"Date": "01/02/2024", "Rainfall(mm)": "NaN", "Region": "south", "Note": "error"},
    {"Date": "2024/01/03", "Rainfall(mm)": "15.0", "Region": "EAST", "Note": "ok"},
    {"Date": "", "Rainfall(mm)": "", "Region": "West", "Note": "missing"},
    {"Date": "2024-01-05", "Rainfall(mm)": "20,3", "Region": "north", "Note": "ok"},
    {"Date": "junk_row", "Rainfall(mm)": "junk_value", "Region": "??", "Note": "bad"},
    {"Date": "2024-01-05", "Rainfall(mm)": "20,3", "Region": "north", "Note": "ok"},  # dup
]


def _write_messy_csv(path: Path) -> None:
    pd.DataFrame(MESSY_ROWS).to_csv(path, index=False)


# ---------------------------------------------------------------------------
# TestLoadRaw
# ---------------------------------------------------------------------------

class TestLoadRaw:
    def test_loads_csv_with_correct_shape(self, tmp_path: Path) -> None:
        csv_path = tmp_path / "test.csv"
        csv_path.write_text(
            "Date,Rainfall(mm),Region,Note\n2024-01-01,12.5,North,ok\n",
            encoding="utf-8",
        )
        df = load_raw(csv_path)
        assert df.shape == (1, 4)

    def test_column_names_preserved(self, tmp_path: Path) -> None:
        csv_path = tmp_path / "test.csv"
        csv_path.write_text(
            "Date,Rainfall(mm),Region,Note\n2024-01-01,12.5,North,ok\n",
            encoding="utf-8",
        )
        df = load_raw(csv_path)
        assert list(df.columns) == ["Date", "Rainfall(mm)", "Region", "Note"]

    def test_returns_dataframe(self, tmp_path: Path) -> None:
        csv_path = tmp_path / "test.csv"
        csv_path.write_text("A,B\n1,2\n", encoding="utf-8")
        df = load_raw(csv_path)
        assert isinstance(df, pd.DataFrame)

    def test_multiple_rows_loaded(self, tmp_path: Path) -> None:
        csv_path = tmp_path / "multi.csv"
        _write_messy_csv(csv_path)
        df = load_raw(csv_path)
        assert df.shape[0] == len(MESSY_ROWS)

    def test_missing_file_raises(self, tmp_path: Path) -> None:
        with pytest.raises(FileNotFoundError):
            load_raw(tmp_path / "nonexistent.csv")


# ---------------------------------------------------------------------------
# TestSaveCleaned
# ---------------------------------------------------------------------------

class TestSaveCleaned:
    def _sample_df(self) -> pd.DataFrame:
        return pd.DataFrame({
            "Date": pd.to_datetime(["2024-01-01", "2024-01-05"]),
            "Region": ["North", "North"],
            "Rainfall(mm)": [12.5, 20.3],
        })

    def test_file_created(self, tmp_path: Path) -> None:
        p = tmp_path / "cleaned.csv"
        save_cleaned(self._sample_df(), p)
        assert p.exists()

    def test_roundtrip_shape(self, tmp_path: Path) -> None:
        df = self._sample_df()
        p = tmp_path / "cleaned.csv"
        save_cleaned(df, p)
        loaded = pd.read_csv(p)
        assert loaded.shape == df.shape

    def test_no_index_column_written(self, tmp_path: Path) -> None:
        p = tmp_path / "cleaned.csv"
        save_cleaned(self._sample_df(), p)
        loaded = pd.read_csv(p)
        assert "Unnamed: 0" not in loaded.columns

    def test_values_preserved(self, tmp_path: Path) -> None:
        df = self._sample_df()
        p = tmp_path / "cleaned.csv"
        save_cleaned(df, p)
        loaded = pd.read_csv(p)
        assert loaded["Region"].tolist() == ["North", "North"]
        assert loaded["Rainfall(mm)"].tolist() == pytest.approx([12.5, 20.3])


# ---------------------------------------------------------------------------
# TestSaveSummary
# ---------------------------------------------------------------------------

class TestSaveSummary:
    def test_file_created(self, tmp_path: Path) -> None:
        df = pd.DataFrame({"Rainfall(mm)": [12.5, 20.3]})
        p = tmp_path / "summary.txt"
        save_summary(df, p)
        assert p.exists()

    def test_file_is_nonempty(self, tmp_path: Path) -> None:
        df = pd.DataFrame({"Rainfall(mm)": [12.5, 20.3]})
        p = tmp_path / "summary.txt"
        save_summary(df, p)
        assert p.stat().st_size > 0

    def test_contains_stats_keywords(self, tmp_path: Path) -> None:
        df = pd.DataFrame({"Rainfall(mm)": [12.5, 20.3]})
        p = tmp_path / "summary.txt"
        save_summary(df, p)
        text = p.read_text(encoding="utf-8")
        assert "mean" in text
        assert "max" in text


# ---------------------------------------------------------------------------
# TestCleanRainfall  (integration)
# ---------------------------------------------------------------------------

class TestCleanRainfall:
    def test_returns_dataframe(self, tmp_path: Path) -> None:
        input_csv = tmp_path / "input.csv"
        _write_messy_csv(input_csv)
        result = clean_rainfall(input_csv, tmp_path / "out")
        assert isinstance(result, pd.DataFrame)

    def test_junk_and_empty_rows_dropped(self, tmp_path: Path) -> None:
        input_csv = tmp_path / "input.csv"
        _write_messy_csv(input_csv)
        result = clean_rainfall(input_csv, tmp_path / "out")
        # At least 1 clean row should remain
        assert len(result) >= 1
        # "??" region (junk row) must not appear
        assert "??" not in result["Region"].tolist()

    def test_duplicate_removed(self, tmp_path: Path) -> None:
        rows = [
            {"Date": "2024-01-05", "Rainfall(mm)": "20,3", "Region": "north", "Note": "ok"},
            {"Date": "2024-01-05", "Rainfall(mm)": "20,3", "Region": "north", "Note": "ok"},
        ]
        input_csv = tmp_path / "dup.csv"
        pd.DataFrame(rows).to_csv(input_csv, index=False)
        result = clean_rainfall(input_csv, tmp_path / "out")
        assert len(result) == 1

    def test_output_columns(self, tmp_path: Path) -> None:
        input_csv = tmp_path / "input.csv"
        _write_messy_csv(input_csv)
        result = clean_rainfall(input_csv, tmp_path / "out")
        assert set(result.columns) == {"Date", "Region", "Rainfall(mm)"}

    def test_cleaned_csv_written(self, tmp_path: Path) -> None:
        input_csv = tmp_path / "input.csv"
        _write_messy_csv(input_csv)
        out_dir = tmp_path / "out"
        clean_rainfall(input_csv, out_dir)
        assert (out_dir / "cleaned_rainfall.csv").exists()

    def test_summary_txt_written(self, tmp_path: Path) -> None:
        input_csv = tmp_path / "input.csv"
        _write_messy_csv(input_csv)
        out_dir = tmp_path / "out"
        clean_rainfall(input_csv, out_dir)
        assert (out_dir / "summary.txt").exists()

    def test_output_dir_created_if_missing(self, tmp_path: Path) -> None:
        input_csv = tmp_path / "input.csv"
        _write_messy_csv(input_csv)
        out_dir = tmp_path / "nested" / "output"
        clean_rainfall(input_csv, out_dir)
        assert out_dir.exists()

    def test_region_is_title_cased(self, tmp_path: Path) -> None:
        rows = [{"Date": "2024-01-01", "Rainfall(mm)": "12.5", "Region": "north", "Note": "ok"}]
        input_csv = tmp_path / "input.csv"
        pd.DataFrame(rows).to_csv(input_csv, index=False)
        result = clean_rainfall(input_csv, tmp_path / "out")
        assert result["Region"].iloc[0] == "North"

    def test_rainfall_is_numeric(self, tmp_path: Path) -> None:
        rows = [{"Date": "2024-01-01", "Rainfall(mm)": "20,3", "Region": "North", "Note": "ok"}]
        input_csv = tmp_path / "input.csv"
        pd.DataFrame(rows).to_csv(input_csv, index=False)
        result = clean_rainfall(input_csv, tmp_path / "out")
        assert pd.api.types.is_float_dtype(result["Rainfall(mm)"])
