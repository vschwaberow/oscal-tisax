import tempfile
from pathlib import Path

import pandas as pd
from trestle.oscal.catalog import Catalog

from oscal_tisax.converter import TisaxOscalConverter


def test_vda_isa_v6_0_3_with_ot_security():
    df_infosec = pd.DataFrame([
        {
            "ISA-ID": "1.1.1",
            "Kapitel-Nr.": "1",
            "Titel Kapitel": "Sicherheitsorganisation",
            "Prüffrage": "Sind Richtlinien definiert?",
            "Muss-Anforderungen": "Freigabe durch GF.",
            "Soll-Anforderungen": "Jährliche Überprüfung.",
            "Erhöhter Schutzbedarf": "Spezielle Richtlinien.",
            "Sehr hoher Schutzbedarf": "Externer Audit-Nachweis.",
            "Umsetzungshinweise": "ISO 27001 Annex A.",
        }
    ])

    df_ot = pd.DataFrame([
        {
            "ISA-ID": "OT.1.1",
            "Kapitel-Nr.": "OT1",
            "Titel Kapitel": "OT Security & ICS",
            "Prüffrage": "Wie wird die Netzwerksegmentierung in OT-Umgebungen umgesetzt?",
            "Muss-Anforderungen": "Physische oder logische Trennung von IT und OT.",
            "Soll-Anforderungen": "Einsatz von OT-spezifischen Firewalls und IDS.",
            "Erhöhter Schutzbedarf": "Zero-Trust Architektur für ICS.",
            "Sehr hoher Schutzbedarf": "Air-Gapping kritischer Steuerungssysteme.",
            "Umsetzungshinweise": "IEC 62443 Standard.",
        }
    ])

    with tempfile.TemporaryDirectory() as tmpdir:
        excel_path = Path(tmpdir) / "isa_v6.0.3_ot.xlsx"
        with pd.ExcelWriter(excel_path) as writer:
            df_infosec.to_excel(writer, sheet_name="Informationssicherheit", index=False)
            df_ot.to_excel(writer, sheet_name="OT-Security", index=False)

        converter = TisaxOscalConverter()
        converter.parse_excel(excel_path)

        assert len(converter.catalog_data.controls) == 2
        modules = {c.module for c in converter.catalog_data.controls}
        assert "Informationssicherheit" in modules
        assert "OT-Security" in modules

        oscal_cat = converter.to_oscal_catalog()
        assert isinstance(oscal_cat, Catalog)
        assert len(oscal_cat.groups) == 2


def test_vda_isa_2027_version():
    df_2027 = pd.DataFrame([
        {
            "ISA 2027 ID": "AI.1.1",
            "Kapitel-Nr.": "AI1",
            "Titel Kapitel": "Artificial Intelligence & Generative AI Security",
            "Prüffrage": "Wie werden Risiken beim Einsatz von generativer KI im Unternehmen gesteuert?",
            "Mindestanforderungen": "Verbot von unverschlüsselten Eingaben sensibler Daten in öffentliche LLMs.",
            "Soll-Anforderungen": "Betrieb eigener privater LLM-Instanzen mit Data-Loss-Prevention.",
            "Schutzbedarf Hoch": "Vollständige Protokollierung und Security-Assessment aller Prompting-APIs.",
            "Schutzbedarf Sehr Hoch": "Air-gapped Modellinferenz ohne Verbindung zum externen Internet.",
            "Umsetzungshinweise": "VDA ISA 2027 AI Framework & ISO/IEC 42001.",
        }
    ])

    with tempfile.TemporaryDirectory() as tmpdir:
        excel_path = Path(tmpdir) / "vda_isa_2027_draft.xlsx"
        with pd.ExcelWriter(excel_path) as writer:
            df_2027.to_excel(writer, sheet_name="AI-Security 2027", index=False)

        converter = TisaxOscalConverter()
        converter.parse_excel(excel_path)

        assert converter.catalog_data.version == "2027"
        assert len(converter.catalog_data.controls) == 1
        ctrl = converter.catalog_data.controls[0]
        assert ctrl.control_id == "AI.1.1"
        assert ctrl.must_requirements == "Verbot von unverschlüsselten Eingaben sensibler Daten in öffentliche LLMs."

        oscal_cat = converter.to_oscal_catalog()
        assert isinstance(oscal_cat, Catalog)
        assert oscal_cat.metadata.version == "2027"


def test_vda_isa_4_0_4_block_format():
    data = [
        ["1", "General aspects", "4.0.0"],
        ["1.1", "To what extent is an ISMS approved by management?", "4.0.0"],
        ["Implementation description:", ""],
        ["Objective:", "Systematic control and review of information security."],
        ["Requirements:", "This must include: + ISMS requirements determined."],
    ]
    df_block = pd.DataFrame(data)

    with tempfile.TemporaryDirectory() as tmpdir:
        excel_path = Path(tmpdir) / "vda_404_block.xlsx"
        with pd.ExcelWriter(excel_path) as writer:
            df_block.to_excel(writer, sheet_name="Information security", index=False, header=False)

        converter = TisaxOscalConverter()
        converter.parse_excel(excel_path)

        assert len(converter.catalog_data.controls) == 1
        ctrl = converter.catalog_data.controls[0]
        assert ctrl.control_id == "1.1"
        assert "ISMS requirements determined" in ctrl.must_requirements


def test_vda_isa_archive_legacy_versions():
    archive_versions = [
        ("vdaisaen12.excel", "1.2", "ISA 1.2"),
        ("vdaisaen21.excel", "2.1", "ISA 2.1"),
        ("vdaisaen3.excel", "3.0", "ISA 3.0"),
        ("vdaisaen404.excel", "4.0", "ISA 4.0"),
        ("vdaisaen41.xls", "4.1", "ISA 4.1"),
        ("isa5.0-en.xlsx", "5.0", "ISA 5.0"),
        ("isa5-en.xlsx", "5.1", "ISA 5.1"),
    ]

    with tempfile.TemporaryDirectory() as tmpdir:
        for filename, expected_ver, sheet_name in archive_versions:
            df = pd.DataFrame([
                {
                    "ISA Nr.": "1.1",
                    "Kapitel": "1",
                    "Kategorie": "Security Governance",
                    "Frage / Kriterium": f"Legacy Question for {expected_ver}?",
                    "Muss": "Legacy Mandatory Requirement.",
                    "Soll": "Legacy Recommended Requirement.",
                    "Umsetzungshinweise": "Legacy Guidance.",
                }
            ])
            excel_path = Path(tmpdir) / filename
            with pd.ExcelWriter(excel_path) as writer:
                df.to_excel(writer, sheet_name=sheet_name, index=False)

            converter = TisaxOscalConverter()
            converter.parse_excel(excel_path)

            assert len(converter.catalog_data.controls) == 1
            ctrl = converter.catalog_data.controls[0]
            assert ctrl.control_id == "1.1"
            assert ctrl.must_requirements == "Legacy Mandatory Requirement."

            oscal_cat = converter.to_oscal_catalog()
            assert isinstance(oscal_cat, Catalog)


def test_vda_isa_header_offset_with_banner():
    data = [
        ["VDA ISA CATALOG VERSION 5.1", None, None, None, None, None],
        ["Verband der Automobilindustrie e.V.", None, None, None, None, None],
        [None, None, None, None, None, None],
        ["ISA Nr.", "Kapitel", "Titel Kapitel", "Prüffrage", "Muss-Anforderungen", "Umsetzungshinweise"],
        ["1.1.1", "1", "Organisation", "Frage 1?", "Muss Text", "Hinweis Text"],
        ["1.2.1", "1", "Organisation", "Frage 2?", "Muss Text 2", "Hinweis Text 2"],
    ]
    df_raw = pd.DataFrame(data)

    with tempfile.TemporaryDirectory() as tmpdir:
        excel_path = Path(tmpdir) / "isa_v5.1_banner.xlsx"
        with pd.ExcelWriter(excel_path) as writer:
            df_raw.to_excel(writer, sheet_name="ISA 5.1", index=False, header=False)

        converter = TisaxOscalConverter()
        converter.parse_excel(excel_path)

        assert len(converter.catalog_data.controls) == 2
        ctrl1 = converter.catalog_data.controls[0]
        assert ctrl1.control_id == "1.1.1"
        assert ctrl1.title == "Frage 1?"
        assert ctrl1.must_requirements == "Muss Text"


def test_vda_isa_multi_sheet_filtering():
    df_cover = pd.DataFrame([["TISAX VDA ISA 6.0 Catalog Cover Sheet"]])
    df_changelog = pd.DataFrame([["Version 6.0", "Initial Release"]])
    df_content = pd.DataFrame([
        {
            "Control ID": "1.1",
            "Section": "1",
            "Section Title": "Governance",
            "Control Title": "Is information security managed?",
            "Mandatory": "Security manager appointed.",
        }
    ])

    with tempfile.TemporaryDirectory() as tmpdir:
        excel_path = Path(tmpdir) / "isa_v6_multi.xlsx"
        with pd.ExcelWriter(excel_path) as writer:
            df_cover.to_excel(writer, sheet_name="Cover Sheet", index=False)
            df_changelog.to_excel(writer, sheet_name="Changelog", index=False)
            df_content.to_excel(writer, sheet_name="Information Security", index=False)

        converter = TisaxOscalConverter()
        converter.parse_excel(excel_path)

        assert len(converter.catalog_data.controls) == 1
        assert converter.catalog_data.controls[0].control_id == "1.1"
        assert converter.catalog_data.controls[0].module == "Information Security"
