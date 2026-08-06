import tempfile
from pathlib import Path

from oscal_tisax.converter import TisaxOscalConverter
from oscal_tisax.models import TisaxCatalogData, TisaxControlItem
from oscal_tisax.validator import OscalCatalogValidator


def test_validator_success():
    controls = [
        TisaxControlItem(
            control_id="1.1.1",
            section_id="1",
            section_title="Policies",
            title="Policy Title",
            must_requirements="Must policy",
        )
    ]
    catalog_data = TisaxCatalogData(title="Valid Catalog", version="1.0.0", controls=controls)
    converter = TisaxOscalConverter(catalog_data)
    catalog = converter.to_oscal_catalog()

    with tempfile.TemporaryDirectory() as tmpdir:
        out_file = Path(tmpdir) / "catalog.json"
        converter.save_oscal_json(catalog, out_file)

        is_valid, errors, _ = OscalCatalogValidator.validate_file(out_file)
        assert is_valid is True
        assert len(errors) == 0


def test_validator_file_not_found():
    is_valid, errors, _ = OscalCatalogValidator.validate_file("non_existent.json")
    assert is_valid is False
    assert any("File not found" in e for e in errors)
