import json
import tempfile
import uuid
from pathlib import Path

import pandas as pd
from trestle.oscal.catalog import Catalog

from oscal_tisax.converter import TisaxOscalConverter
from oscal_tisax.models import TisaxCatalogData, TisaxControlItem


def test_sanitize_id_variations():
    converter = TisaxOscalConverter()

    assert converter.sanitize_id("1.1.1", prefix="tisax") == "tisax-1.1.1"
    assert converter.sanitize_id("  P.1.2  ", prefix="grp") == "grp-p.1.2"
    assert converter.sanitize_id("Special #1 @ Section!", prefix="sec") == "sec-special-1-section"
    assert converter.sanitize_id("123-numeric", prefix="") == "id-123-numeric"


def test_json_catalog_import_and_export():
    json_data = {
        "title": "JSON TISAX Export",
        "version": "5.1.0",
        "publisher": "ENX Association",
        "controls": [
            {
                "control_id": "1.1.1",
                "section_id": "1",
                "section_title": "Organization",
                "title": "Are policies defined?",
                "must_requirements": "Mandatory policy requirement.",
                "maturity_levels": {
                    3: "Established process",
                    4: "Predictable process"
                },
                "module": "Information Security",
            }
        ],
    }

    with tempfile.TemporaryDirectory() as tmpdir:
        json_path = Path(tmpdir) / "input_tisax.json"
        oscal_path = Path(tmpdir) / "output_oscal.json"

        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(json_data, f)

        converter = TisaxOscalConverter()
        converter.parse_json(json_path)

        assert len(converter.catalog_data.controls) == 1
        ctrl = converter.catalog_data.controls[0]
        assert ctrl.must_requirements == "Mandatory policy requirement."
        assert ctrl.maturity_levels[3] == "Established process"

        oscal_cat = converter.to_oscal_catalog()
        converter.save_oscal_json(oscal_cat, oscal_path)

        read_cat = Catalog.oscal_read(oscal_path)
        assert read_cat.metadata.title == "JSON TISAX Export"


def test_empty_controls_and_missing_sections():
    controls = [
        TisaxControlItem(
            control_id="9.9.9",
            section_id="",
            section_title="",
            title="",
            module="Information Security",
        )
    ]
    catalog_data = TisaxCatalogData(controls=controls)
    converter = TisaxOscalConverter(catalog_data)
    oscal_cat = converter.to_oscal_catalog()

    assert len(oscal_cat.groups) == 1
    sec_group = oscal_cat.groups[0].groups[0]
    assert len(sec_group.controls) == 1
    assert sec_group.controls[0].id == "tisax-9.9.9"


def test_mixed_data_types_in_excel():
    df_mixed = pd.DataFrame([
        {
            "ISA Nr.": 1.0,
            "Kapitel": 1,
            "Titel Kapitel": "Organization\xa0Section",
            "Prüffrage": "Are policies approved by management?",
            "Muss": "Must be documented.",
            "Soll": None,
        },
        {
            "ISA Nr.": 100,
            "Kapitel": 2,
            "Titel Kapitel": "HR Security",
            "Prüffrage": "Background checks conducted?",
            "Muss": "Mandatory check.",
            "Soll": True,
        },
    ])

    with tempfile.TemporaryDirectory() as tmpdir:
        excel_path = Path(tmpdir) / "mixed_types.xlsx"
        with pd.ExcelWriter(excel_path) as writer:
            df_mixed.to_excel(writer, sheet_name="Informationssicherheit", index=False)

        converter = TisaxOscalConverter()
        converter.parse_excel(excel_path)

        assert len(converter.catalog_data.controls) == 2
        ctrl1 = converter.catalog_data.controls[0]
        assert ctrl1.control_id in ["1.0", "1"]
        assert "Organization" in ctrl1.section_title

        ctrl2 = converter.catalog_data.controls[1]
        assert ctrl2.control_id == "100"
        assert ctrl2.should_requirements in ["True", "1.0", "1"]


def test_duplicate_control_ids_deduplication():
    controls = [
        TisaxControlItem(
            control_id="1.1.1", section_id="1", section_title="Sec 1", title="Question 1", module="Mod 1"
        ),
        TisaxControlItem(
            control_id="1.1.1", section_id="1", section_title="Sec 1", title="Question 1 dup", module="Mod 1"
        ),
        TisaxControlItem(
            control_id="1.1.1", section_id="2", section_title="Sec 2", title="Question 1 trip", module="Mod 2"
        ),
    ]
    catalog_data = TisaxCatalogData(controls=controls)
    converter = TisaxOscalConverter(catalog_data)
    oscal_cat = converter.to_oscal_catalog()

    all_ids = [c.id for g1 in oscal_cat.groups for g2 in g1.groups for c in g2.controls]
    assert len(all_ids) == 3
    assert len(set(all_ids)) == 3
    assert "tisax-1.1.1" in all_ids
    assert "tisax-1.1.1-1" in all_ids
    assert "tisax-1.1.1-2" in all_ids


def test_partially_filled_requirements():
    controls = [
        TisaxControlItem(
            control_id="2.1.1",
            section_id="2",
            section_title="HR",
            title="Screening?",
            must_requirements=None,
            should_requirements="Recommended NDA.",
            high_protection_requirements=None,
            very_high_protection_requirements="SÜG Check.",
            implementation_guidance=None,
        )
    ]
    catalog_data = TisaxCatalogData(controls=controls)
    converter = TisaxOscalConverter(catalog_data)
    oscal_cat = converter.to_oscal_catalog()

    ctrl = oscal_cat.groups[0].groups[0].controls[0]
    part_names = [p.name for p in ctrl.parts]
    assert "statement" in part_names
    assert "item" in part_names
    assert len(ctrl.parts) == 3


def test_oscal_uuid_format_validity():
    controls = [TisaxControlItem(control_id="1.1", section_id="1", section_title="S", title="T")]
    catalog_data = TisaxCatalogData(controls=controls)
    converter = TisaxOscalConverter(catalog_data)
    oscal_cat = converter.to_oscal_catalog()

    parsed_uuid = uuid.UUID(oscal_cat.uuid)
    assert str(parsed_uuid) == oscal_cat.uuid


def test_special_html_chars_and_newlines_in_cell_text():
    controls = [
        TisaxControlItem(
            control_id="1.1.1",
            section_id="1",
            section_title="Special Chars & HTML",
            title="Question with <script>alert('test')</script> & unicode € symbols?",
            must_requirements="Requirement line 1.\r\nRequirement line 2 with \"quotes\" & 'single quotes'.",
            module="Information Security",
        )
    ]
    catalog_data = TisaxCatalogData(controls=controls)
    converter = TisaxOscalConverter(catalog_data)
    oscal_cat = converter.to_oscal_catalog()

    with tempfile.TemporaryDirectory() as tmpdir:
        out_json = Path(tmpdir) / "special_chars_oscal.json"
        converter.save_oscal_json(oscal_cat, out_json)

        read_cat = Catalog.oscal_read(out_json)
        ctrl = read_cat.groups[0].groups[0].controls[0]
        assert "<script>" in ctrl.title
        assert "€" in ctrl.title


def test_completely_empty_excel_sheet():
    df_empty = pd.DataFrame()

    with tempfile.TemporaryDirectory() as tmpdir:
        excel_path = Path(tmpdir) / "empty_sheet.xlsx"
        with pd.ExcelWriter(excel_path) as writer:
            df_empty.to_excel(writer, sheet_name="Informationssicherheit", index=False)

        converter = TisaxOscalConverter()
        converter.parse_excel(excel_path)

        assert len(converter.catalog_data.controls) == 0


def test_legacy_file_extension_handling_with_dots():
    df_data = pd.DataFrame([
        {
            "ISA Nr.": "1.1",
            "Kapitel": "1",
            "Titel Kapitel": "Governance",
            "Prüffrage": "Question 1?",
            "Muss": "Must 1",
        }
    ])

    with tempfile.TemporaryDirectory() as tmpdir:
        excel_path = Path(tmpdir) / "isa.v5.0.4-official.xlsx"
        with pd.ExcelWriter(excel_path) as writer:
            df_data.to_excel(writer, sheet_name="Informationssicherheit", index=False)

        converter = TisaxOscalConverter()
        converter.parse_excel(excel_path)

        assert converter.catalog_data.version == "5.0.4"
        assert len(converter.catalog_data.controls) == 1
