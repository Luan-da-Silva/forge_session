"""rainfall_cleaner — production-ready pandas pipeline for messy rainfall CSVs.

Public API
----------
``clean_rainfall(input_path, output_dir)``
    Full pipeline: load → clean → save.  Returns the cleaned DataFrame.

Example
-------
>>> from pathlib import Path
>>> from rainfall_cleaner import clean_rainfall
>>> df = clean_rainfall(Path("data/messy_rainfall.csv"), Path("results/"))
"""

from __future__ import annotations

from rainfall_cleaner.io import clean_rainfall

__all__ = ["clean_rainfall"]
