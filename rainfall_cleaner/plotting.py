"""Visualisation helpers for cleaned rainfall data."""

from __future__ import annotations

import logging
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

logger = logging.getLogger(__name__)


def plot_rainfall(df: pd.DataFrame, path: Path) -> None:
    """Save a line plot of rainfall over time, grouped by region.

    Each region is drawn as a separate labelled line.  The figure is written
    to *path* at 160 dpi and the Matplotlib figure is closed afterwards to
    free memory.

    Args:
        df: Cleaned DataFrame with ``Date`` (datetime), ``Region`` (str), and
            ``Rainfall(mm)`` (float) columns.
        path: Destination file path for the saved PNG image.
    """
    path = Path(path)
    fig, ax = plt.subplots(figsize=(7, 4))
    for region, sub in df.groupby("Region"):
        ax.plot(sub["Date"], sub["Rainfall(mm)"], marker="o", label=region)
    ax.set_title("Rainfall Over Time (cleaned)")
    ax.set_xlabel("Date")
    ax.set_ylabel("Rainfall (mm)")
    ax.legend()
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)
    logger.info("Saved rainfall plot to: %s", path)
