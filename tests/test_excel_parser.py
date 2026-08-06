import tempfile
from pathlib import Path

import pandas as pd
import pytest

from oscal_tisax.excel_parser import TisaxExcelParser


def test_file_not_found_raises_explicit_exception():
    parser = TisaxExcelParser()
    with pytest.raises(FileNotFoundError, match="Input file not found"):
        parser.parse(Path("non_existent_file.xlsx"))


def test_excel_maturity_levels_parsing():
    df = pd.DataFrame([
        {
            "ISA Nr.": "1.1.1",
            "Kapitel": "1",
            "Titel Kapitel": "Policies",
            "Prüffrage": "Are policies defined?",
            "Reifegrad 1": "Initial process defined.",
            "Reifegrad 3": "Established process across organisation.",
            "Reifegrad 5": "Continuously optimized process.",
        }
    ])

    with tempfile.TemporaryDirectory() as tmpdir:
        excel_path = Path(tmpdir) / "isa_maturity.xlsx"
        with pd.ExcelWriter(excel_path) as writer:
            df.to_excel(writer, sheet_name="Informationssicherheit", index=False)

        parser = TisaxExcelParser()
        catalog_data = parser.parse(excel_path)

        assert len(catalog_data.controls) == 1
        ctrl = catalog_data.controls[0]
        assert ctrl.maturity_levels == {
            1: "Initial process defined.",
            3: "Established process across organisation.",
            5: "Continuously optimized process.",
        }
