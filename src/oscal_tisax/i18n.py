# SPDX-FileCopyrightText: 2026 Volker Schwaberow <volker@schwaberow.de>
#
# SPDX-License-Identifier: MIT

import locale
import os
from typing import Any, Dict

TRANSLATIONS: Dict[str, Dict[str, str]] = {
    "de": {
        "cli_help_convert": "Konvertiert eine TISAX/VDA ISA Excel- oder JSON-Datei in einen OSCAL-Katalog.",
        "cli_help_sample": "Erstellt eine TISAX/VDA ISA Beispiel-Excel-Datei.",
        "cli_help_validate": "Validiert eine OSCAL Catalog JSON-Datei.",
        "cli_help_lang": "Sprache für Ausgaben und Labels (de/en).",
        "cli_help_input": "Pfad zur Eingabedatei (Excel/JSON).",
        "cli_help_output": "Pfad zur Ausgabedatei.",
        "cli_help_title": "Benutzerdefinierter Titel für den OSCAL-Katalog.",
        "cli_help_version": "Katalog-Version.",
        "cli_help_sheet": "Name des Arbeitsblatts in der Excel-Datei.",
        "cli_help_verbose": "Aktiviert erweiterte Logging-Ausgaben.",
        "cli_processing_input": "Verarbeite Eingabedatei: {input_file}",
        "cli_parsed_controls": "{count} Steuerelemente (Controls) aus TISAX-Katalog eingelesen.",
        "cli_transforming": "Konvertiere TISAX Controls in IBM Trestle OSCAL Catalog-Objekt...",
        "cli_generated_success": "OSCAL Katalog erfolgreich erstellt unter: {out_path}",
        "cli_sample_generated": "Beispiel TISAX Excel-Katalog wurde erstellt unter: {out_path}",
        "cli_valid_oscal": "Gültiger OSCAL Katalog: '{title}' (Version {version})",
        "cli_contains_groups": "Enthält {count} Top-Level Modulgruppen.",
        "cli_validation_failed": "Validierung fehlgeschlagen: {error}",
        "cli_conversion_failed": "Konvertierung fehlgeschlagen: {error}",
        "part_must_requirements": "Muss-Anforderungen (Mandatory Requirements)",
        "part_should_requirements": "Soll-Anforderungen (Recommended Requirements)",
        "part_high_protection": "Erhöhter Schutzbedarf (High Protection Requirements)",
        "part_very_high_protection": "Sehr hoher Schutzbedarf (Very High Protection Requirements)",
        "part_implementation_guidance": "Umsetzungshinweise (Implementation Guidance)",
        "part_maturity_level": "Reifegrad {lvl} (Maturity Level {lvl})",
        "part_control_fallback": "Control {control_id}",
        "catalog_title_default": "VDA ISA / ENX TISAX Katalog",
        "catalog_desc_default": "TISAX Informationssicherheit Prüfkatalog",
        "remarks_generated": "Generiert aus TISAX / VDA ISA Katalog ({publisher}) mittels IBM Compliance Trestle",
        "sample_infosec_sheet": "Informationssicherheit",
        "sample_proto_sheet": "Prototypenschutz",
        "sample_col_isa_nr": "ISA Nr.",
        "sample_col_chapter": "Kapitel",
        "sample_col_chapter_title": "Titel Kapitel",
        "sample_col_question": "Prüffrage",
        "sample_col_must": "Muss-Anforderungen",
        "sample_col_should": "Soll-Anforderungen",
        "sample_col_high": "Erhöhter Schutzbedarf",
        "sample_col_very_high": "Sehr hoher Schutzbedarf",
        "sample_col_guidance": "Umsetzungshinweise",
    },
    "en": {
        "cli_help_convert": "Convert a TISAX/VDA ISA Excel or JSON file to an OSCAL Catalog.",
        "cli_help_sample": "Generate a sample TISAX/VDA ISA Excel file.",
        "cli_help_validate": "Validate an OSCAL Catalog JSON file.",
        "cli_help_lang": "Language for outputs and labels (de/en).",
        "cli_help_input": "Path to input file (Excel/JSON).",
        "cli_help_output": "Path to output file.",
        "cli_help_title": "Custom title for OSCAL Catalog.",
        "cli_help_version": "Catalog version.",
        "cli_help_sheet": "Sheet name in Excel file.",
        "cli_help_verbose": "Enable verbose logging output.",
        "cli_processing_input": "Processing input file: {input_file}",
        "cli_parsed_controls": "Parsed {count} controls from TISAX catalog.",
        "cli_transforming": "Transforming TISAX controls to IBM Trestle OSCAL Catalog object...",
        "cli_generated_success": "Successfully generated OSCAL catalog at: {out_path}",
        "cli_sample_generated": "Sample TISAX Excel catalog generated at: {out_path}",
        "cli_valid_oscal": "Valid OSCAL Catalog: '{title}' (Version {version})",
        "cli_contains_groups": "Contains {count} top-level module groups.",
        "cli_validation_failed": "Validation failed: {error}",
        "cli_conversion_failed": "Conversion failed: {error}",
        "part_must_requirements": "Mandatory Requirements",
        "part_should_requirements": "Recommended Requirements",
        "part_high_protection": "High Protection Requirements",
        "part_very_high_protection": "Very High Protection Requirements",
        "part_implementation_guidance": "Implementation Guidance",
        "part_maturity_level": "Maturity Level {lvl}",
        "part_control_fallback": "Control {control_id}",
        "catalog_title_default": "VDA ISA / ENX TISAX Catalog",
        "catalog_desc_default": "TISAX Information Security Assessment Catalog",
        "remarks_generated": "Generated from TISAX / VDA ISA catalog ({publisher}) using IBM Compliance Trestle",
        "sample_infosec_sheet": "Information Security",
        "sample_proto_sheet": "Prototype Protection",
        "sample_col_isa_nr": "ISA No.",
        "sample_col_chapter": "Section",
        "sample_col_chapter_title": "Section Title",
        "sample_col_question": "Question",
        "sample_col_must": "Mandatory Requirements",
        "sample_col_should": "Recommended Requirements",
        "sample_col_high": "High Protection Requirements",
        "sample_col_very_high": "Very High Protection Requirements",
        "sample_col_guidance": "Implementation Guidance",
    },
}

DEFAULT_LANG = "de"


def detect_system_language() -> str:
    for var in ("LANG", "LC_ALL", "LC_MESSAGES"):
        val = os.environ.get(var, "")
        if val.lower().startswith("en"):
            return "en"
        if val.lower().startswith("de"):
            return "de"

    try:
        loc = locale.getlocale()[0]
        if loc and loc.lower().startswith("en"):
            return "en"
        if loc and loc.lower().startswith("de"):
            return "de"
    except Exception:
        pass

    return DEFAULT_LANG


def t(key: str, lang: str = "de", **kwargs: Any) -> str:
    lang_code = lang.lower() if lang else "de"
    if lang_code not in TRANSLATIONS:
        lang_code = "de"

    translation_map = TRANSLATIONS[lang_code]
    msg = translation_map.get(key, TRANSLATIONS["de"].get(key, key))
    if kwargs:
        try:
            return msg.format(**kwargs)
        except (KeyError, ValueError, IndexError):
            return msg
    return msg
