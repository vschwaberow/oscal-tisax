import json
import tempfile
from pathlib import Path

import pandas as pd

from oscal_tisax.converter import TisaxOscalConverter
from oscal_tisax.models import TisaxCatalogData, TisaxControlItem
from oscal_tisax.sample_generator import generate_sample_tisax_excel


def test_tisax_model_to_oscal():
    controls = [
        TisaxControlItem(
            control_id="1.1.1",
            section_id="1",
            section_title="Policies & Organization",
            title="To what extent are information security policies defined?",
            must_requirements="Must be approved by executive management.",
            should_requirements="Should be reviewed annually.",
            high_protection_requirements="Required for all high risk assets.",
            very_high_protection_requirements="External audit validation.",
            implementation_guidance="ISO 27001 Control A.5.1",
            module="Information Security",
        )
    ]
    catalog_data = TisaxCatalogData(
        title="Test TISAX Catalog",
        version="6.0.0",
        controls=controls,
    )
    converter = TisaxOscalConverter(catalog_data)
    catalog = converter.to_oscal_catalog()

    assert catalog.metadata.title == "Test TISAX Catalog"
    assert catalog.metadata.version == "6.0.0"
    assert len(catalog.groups) == 1
    mod_group = catalog.groups[0]
    assert mod_group.title == "Information Security"
    assert len(mod_group.groups) == 1
    sec_group = mod_group.groups[0]
    assert len(sec_group.controls) == 1

    ctrl = sec_group.controls[0]
    assert ctrl.id == "tisax-1.1.1"
    assert ctrl.title == "To what extent are information security policies defined?"
    assert len(ctrl.parts) == 6


def test_excel_parse_and_oscal_export():
    with tempfile.TemporaryDirectory() as tmpdir:
        excel_path = Path(tmpdir) / "sample_vda_isa.xlsx"
        oscal_path = Path(tmpdir) / "oscal_catalog.json"

        generate_sample_tisax_excel(excel_path)
        assert excel_path.exists()

        converter = TisaxOscalConverter()
        converter.parse_excel(excel_path)
        assert len(converter.catalog_data.controls) == 5

        catalog = converter.to_oscal_catalog()
        converter.save_oscal_json(catalog, oscal_path)

        assert oscal_path.exists()

        with open(oscal_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        assert "catalog" in data
        assert data["catalog"]["metadata"]["title"] == "VDA ISA / ENX TISAX Katalog"


def test_vda_isa_v6_english_structure():
    df_v6 = pd.DataFrame([
        {
            "ISA ID": "1.1.1",
            "Section No.": "1",
            "Section Title": "Information Security Policies and Organisation",
            "Question": "To what extent are information security policies defined?",
            "Mandatory requirements": "Management approval is required.",
            "Recommended requirements": "Annual review.",
            "High protection requirement": "Additional access controls.",
            "Very high protection requirement": "Third-party auditing.",
            "Implementation guidance": "Refer to ISO 27001.",
        }
    ])

    with tempfile.TemporaryDirectory() as tmpdir:
        excel_path = Path(tmpdir) / "isa_v6_en.xlsx"
        with pd.ExcelWriter(excel_path) as writer:
            df_v6.to_excel(writer, sheet_name="Information Security", index=False)

        converter = TisaxOscalConverter()
        converter.parse_excel(excel_path)
        assert len(converter.catalog_data.controls) == 1
        ctrl = converter.catalog_data.controls[0]
        assert ctrl.control_id == "1.1.1"
        assert ctrl.must_requirements == "Management approval is required."
        assert ctrl.should_requirements == "Annual review."


def test_vda_isa_v4_legacy_structure():
    df_v4 = pd.DataFrame([
        {
            "Nr.": "1.1",
            "Kapitel": "1",
            "Kategorie": "Sicherheitsorganisation",
            "Frage / Kriterium": "Ist ein Sicherheitsbeauftragter benannt?",
            "Muss-Anforderung": "Ein ISB muss schriftlich bestellt werden.",
            "Soll-Anforderung": "Direktes Vortragsrecht bei der Geschäftsführung.",
            "High Protection": "Zertifizierung nach ISO 27001.",
            "Beispiele / Umsetzungshinweise": "Organigramm und Stellenbeschreibung.",
        }
    ])

    with tempfile.TemporaryDirectory() as tmpdir:
        excel_path = Path(tmpdir) / "isa_v4.xlsx"
        with pd.ExcelWriter(excel_path) as writer:
            df_v4.to_excel(writer, sheet_name="ISA 4.1", index=False)

        converter = TisaxOscalConverter()
        converter.parse_excel(excel_path)
        assert len(converter.catalog_data.controls) == 1
        ctrl = converter.catalog_data.controls[0]
        assert ctrl.control_id == "1.1"
        assert ctrl.title == "Ist ein Sicherheitsbeauftragter benannt?"
