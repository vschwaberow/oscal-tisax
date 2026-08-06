import json
import tempfile
from pathlib import Path

import pandas as pd
from trestle.oscal.catalog import Catalog

from oscal_tisax.converter import TisaxOscalConverter
from oscal_tisax.excel_parser import TisaxExcelParser
from oscal_tisax.models import TisaxCatalogData, TisaxControlItem


def test_task12_question_exported_to_oscal():
    controls = [
        TisaxControlItem(
            control_id="1.1.1",
            section_id="1",
            section_title="Policies",
            title="Are security policies defined?",
            question="To what extent are security policies defined by management?",
            module="Information Security",
        )
    ]
    cat_data = TisaxCatalogData(controls=controls)
    converter = TisaxOscalConverter(cat_data)
    catalog = converter.to_oscal_catalog()

    ctrl = catalog.groups[0].groups[0].controls[0]
    part_names = [p.name for p in ctrl.parts]
    assert "objective" in part_names
    obj_part = [p for p in ctrl.parts if p.name == "objective"][0]
    assert obj_part.prose == "To what extent are security policies defined by management?"


def test_task13_block_parser_should_requirements():
    data = [
        ["1", "Governance", "1.0"],
        ["1.1", "Is an ISMS defined?", "1.0"],
        ["Requirements:", "Must be documented."],
        ["Recommended:", "Should be reviewed annually."],
        ["Objective:", "Systematic control."],
    ]
    df_block = pd.DataFrame(data)
    parser = TisaxExcelParser()
    items = parser.parse_block_dataframe(df_block, sheet_name="Information Security")

    assert len(items) == 1
    assert items[0].should_requirements == "Should be reviewed annually."


def test_task14_description_and_publisher_exported():
    json_data = {
        "title": "TISAX Catalog Test",
        "version": "6.0.0",
        "publisher": "ENX Association",
        "description": "Comprehensive Automotive VDA ISA Catalog",
        "controls": [
            {
                "control_id": "1.1.1",
                "title": "Policy Test",
                "module": "Information Security",
            }
        ],
    }

    with tempfile.TemporaryDirectory() as tmpdir:
        json_path = Path(tmpdir) / "input.json"
        oscal_path = Path(tmpdir) / "output.json"
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(json_data, f)

        converter = TisaxOscalConverter()
        converter.parse_json(json_path)
        oscal_cat = converter.to_oscal_catalog()
        converter.save_oscal_json(oscal_cat, oscal_path)

        read_cat = Catalog.oscal_read(oscal_path)
        prop_dict = {p.name: p.value for p in read_cat.metadata.props} if read_cat.metadata.props else {}
        assert prop_dict.get("publisher") == "ENX Association"
        assert prop_dict.get("description") == "Comprehensive Automotive VDA ISA Catalog"

        assert read_cat.metadata.roles is not None
        assert len(read_cat.metadata.roles) == 1
        assert read_cat.metadata.roles[0].id == "publisher"

        assert read_cat.metadata.parties is not None
        assert len(read_cat.metadata.parties) == 1
        party = read_cat.metadata.parties[0]
        assert party.name == "ENX Association"
        assert party.type == "organization"

        assert read_cat.metadata.responsible_parties is not None
        assert len(read_cat.metadata.responsible_parties) == 1
        resp_party = read_cat.metadata.responsible_parties[0]
        assert resp_party.role_id == "publisher"
        assert party.uuid in resp_party.party_uuids

        assert "Comprehensive Automotive VDA ISA Catalog" in read_cat.metadata.remarks


def test_task15_ref_id_exported_to_props():
    controls = [
        TisaxControlItem(
            control_id="1.1.1",
            section_id="1",
            section_title="Policies",
            title="Policy Title",
            ref_id="REF-2027-A",
            module="Information Security",
        )
    ]
    converter = TisaxOscalConverter(TisaxCatalogData(controls=controls))
    oscal_cat = converter.to_oscal_catalog()

    ctrl = oscal_cat.groups[0].groups[0].controls[0]
    prop_dict = {p.name: p.value for p in ctrl.props}
    assert prop_dict.get("ref-id") == "REF-2027-A"


def test_task16_select_sheets_fallback_skips_cover():
    df_cover = pd.DataFrame([["Cover Info"]])
    df_changelog = pd.DataFrame([["V1.0 Initial"]])

    with tempfile.TemporaryDirectory() as tmpdir:
        excel_path = Path(tmpdir) / "custom_sheets.xlsx"
        with pd.ExcelWriter(excel_path) as writer:
            df_cover.to_excel(writer, sheet_name="Cover Sheet", index=False)
            df_changelog.to_excel(writer, sheet_name="Changelog", index=False)

        excel_file = pd.ExcelFile(excel_path)
        parser = TisaxExcelParser()
        selected = parser.select_sheets(excel_file, sheet_name=None)
        assert len(selected) == 0
        assert "Cover Sheet" not in selected
        assert "Changelog" not in selected


def test_task17_catalog_title_localization():
    with tempfile.TemporaryDirectory() as tmpdir:
        excel_path = Path(tmpdir) / "isa_v6_test.xlsx"
        df = pd.DataFrame([{"ISA ID": "1.1", "Question": "Test?"}])
        with pd.ExcelWriter(excel_path) as writer:
            df.to_excel(writer, sheet_name="Informationssicherheit", index=False)

        converter = TisaxOscalConverter(lang="de")
        converter.parse_excel(excel_path)
        assert "Katalog" in converter.catalog_data.title


def test_task22_column_mapping_override():
    df_custom = pd.DataFrame([
        {
            "CustomID": "9.1.1",
            "CustomQuestion": "Custom Question?",
            "CustomMust": "Custom Must",
        }
    ])
    mapping = {
        "control_id": "CustomID",
        "title": "CustomQuestion",
        "must_requirements": "CustomMust",
    }
    parser = TisaxExcelParser()
    items = parser.parse_dataframe(df_custom, sheet_name="TestSheet", column_mapping=mapping)

    assert len(items) == 1
    assert items[0].control_id == "9.1.1"
    assert items[0].title == "Custom Question?"
    assert items[0].must_requirements == "Custom Must"


def test_task23_configurable_oscal_version():
    controls = [
        TisaxControlItem(
            control_id="1.1.1",
            section_id="1",
            section_title="Policies",
            title="Version Test",
            module="Information Security",
        )
    ]
    converter = TisaxOscalConverter(TisaxCatalogData(controls=controls))
    catalog = converter.to_oscal_catalog(oscal_version="1.1.0")

    assert str(catalog.metadata.oscal_version) == "1.1.0"
