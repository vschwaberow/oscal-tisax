"""Unit tests for internationalization (i18n) support in oscal-tisax."""

import tempfile
from pathlib import Path

from oscal_tisax.converter import TisaxOscalConverter
from oscal_tisax.i18n import detect_system_language, t
from oscal_tisax.models import TisaxCatalogData, TisaxControlItem
from oscal_tisax.sample_generator import generate_sample_tisax_excel


def test_t_function_translations():
    assert t("cli_parsed_controls", lang="de", count=5) == "5 Steuerelemente (Controls) aus TISAX-Katalog eingelesen."
    assert t("cli_parsed_controls", lang="en", count=5) == "Parsed 5 controls from TISAX catalog."
    # Unknown lang fallback
    assert t("cli_parsed_controls", lang="fr", count=5) == "5 Steuerelemente (Controls) aus TISAX-Katalog eingelesen."


def test_system_language_detection(monkeypatch):
    monkeypatch.setenv("LANG", "en_US.UTF-8")
    assert detect_system_language() == "en"

    monkeypatch.setenv("LANG", "de_DE.UTF-8")
    assert detect_system_language() == "de"


def test_oscal_parts_localization_de_and_en():
    item = TisaxControlItem(
        control_id="1.1",
        section_id="1",
        section_title="Policies",
        title="Policy defined?",
        must_requirements="Must policy",
        should_requirements="Should policy",
        high_protection_requirements="High policy",
        very_high_protection_requirements="Very high policy",
        implementation_guidance="Guidance text",
        maturity_levels={3: "Established"},
    )
    catalog_data = TisaxCatalogData(controls=[item])

    # German OSCAL conversion
    converter_de = TisaxOscalConverter(catalog_data, lang="de")
    oscal_de = converter_de.to_oscal_catalog()
    parts_de = oscal_de.groups[0].groups[0].controls[0].parts
    titles_de = [p.title for p in parts_de if p.title]

    assert "Muss-Anforderungen (Mandatory Requirements)" in titles_de
    assert "Soll-Anforderungen (Recommended Requirements)" in titles_de
    assert "Erhöhter Schutzbedarf (High Protection Requirements)" in titles_de
    assert "Sehr hoher Schutzbedarf (Very High Protection Requirements)" in titles_de
    assert "Umsetzungshinweise (Implementation Guidance)" in titles_de
    assert "Reifegrad 3 (Maturity Level 3)" in titles_de

    # English OSCAL conversion
    converter_en = TisaxOscalConverter(catalog_data, lang="en")
    oscal_en = converter_en.to_oscal_catalog()
    parts_en = oscal_en.groups[0].groups[0].controls[0].parts
    titles_en = [p.title for p in parts_en if p.title]

    assert "Mandatory Requirements" in titles_en
    assert "Recommended Requirements" in titles_en
    assert "High Protection Requirements" in titles_en
    assert "Very High Protection Requirements" in titles_en
    assert "Implementation Guidance" in titles_en
    assert "Maturity Level 3" in titles_en


def test_sample_generator_multilingual():
    with tempfile.TemporaryDirectory() as tmpdir:
        de_file = Path(tmpdir) / "sample_de.xlsx"
        en_file = Path(tmpdir) / "sample_en.xlsx"

        generate_sample_tisax_excel(de_file, lang="de")
        generate_sample_tisax_excel(en_file, lang="en")

        conv_de = TisaxOscalConverter()
        conv_de.parse_excel(de_file)
        assert len(conv_de.catalog_data.controls) == 5

        conv_en = TisaxOscalConverter()
        conv_en.parse_excel(en_file)
        assert len(conv_en.catalog_data.controls) == 5
        ctrl_en = conv_en.catalog_data.controls[0]
        assert "information security policy must be approved" in ctrl_en.must_requirements.lower()
