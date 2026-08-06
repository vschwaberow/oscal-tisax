# SPDX-FileCopyrightText: 2026 Volker Schwaberow <volker@schwaberow.de>
#
# SPDX-License-Identifier: MIT

import json
from pathlib import Path
from typing import Union

import pandas as pd

DATA_DIR = Path(__file__).parent / "data"


def generate_sample_tisax_excel(output_path: Union[str, Path], lang: str = "de") -> Path:
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    lang_code = "en" if str(lang).lower() == "en" else "de"
    data_file = DATA_DIR / f"sample_catalog_{lang_code}.json"

    with open(data_file, "r", encoding="utf-8") as f:
        catalog_content = json.load(f)

    sheets_data = catalog_content.get("sheets", {})

    with pd.ExcelWriter(output_path, engine="openpyxl") as writer:
        for sheet_name, rows in sheets_data.items():
            df = pd.DataFrame(rows)
            df.to_excel(writer, sheet_name=sheet_name, index=False)

    return output_path

