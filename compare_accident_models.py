"""Aggregate and compare results returned from the Google Colab notebooks.

This entry point does not fit models locally. It reads standardized JSON files
from ``colab_results/`` and writes comparison tables and charts to ``outputs/``.
"""

from scripts.aggregate_colab_results import main


if __name__ == "__main__":
    raise SystemExit(main())
