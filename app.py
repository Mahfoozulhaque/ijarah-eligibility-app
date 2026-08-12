
from pathlib import Path
import sys
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent
SRC_DIR = PROJECT_ROOT / "src"

if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

import eligibility_engine as engine
import eligibility_ui


def main():

    rules = pd.read_csv(
        PROJECT_ROOT
        / "rules"
        / "master_verified_rules.csv"
    )

    catalog = pd.read_csv(
        PROJECT_ROOT
        / "metadata"
        / "source_catalog.csv"
    )

    eligibility_ui.launch_ui(
        rules,
        catalog,
        engine
    )


if __name__ == "__main__":
    main()
