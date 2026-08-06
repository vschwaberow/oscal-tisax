import tempfile
from pathlib import Path

from click.testing import CliRunner

from oscal_tisax.cli import cli


def test_cli_version():
    runner = CliRunner()
    result = runner.invoke(cli, ["--version"])
    assert result.exit_code == 0
    assert "0.1.0" in result.output or "version" in result.output.lower()


def test_cli_german_and_english():
    runner = CliRunner()

    with tempfile.TemporaryDirectory() as tmpdir:
        excel_path_de = Path(tmpdir) / "sample_vda_de.xlsx"
        oscal_path_de = Path(tmpdir) / "oscal_out_de.json"
        excel_path_en = Path(tmpdir) / "sample_vda_en.xlsx"
        oscal_path_en = Path(tmpdir) / "oscal_out_en.json"

        res_sample_de = runner.invoke(cli, ["generate-sample", "-o", str(excel_path_de), "-l", "de"])
        assert res_sample_de.exit_code == 0
        assert "Beispiel TISAX Excel-Katalog" in res_sample_de.output

        res_convert_de = runner.invoke(
            cli,
            [
                "convert",
                "-i",
                str(excel_path_de),
                "-o",
                str(oscal_path_de),
                "--title",
                "Deutscher TISAX Katalog",
                "-l",
                "de",
            ],
        )
        assert res_convert_de.exit_code == 0
        assert "OSCAL Katalog erfolgreich erstellt" in res_convert_de.output

        res_val_de = runner.invoke(cli, ["validate", "-i", str(oscal_path_de), "-l", "de"])
        assert res_val_de.exit_code == 0
        assert "Gültiger OSCAL Katalog" in res_val_de.output

        res_sample_en = runner.invoke(cli, ["generate-sample", "-o", str(excel_path_en), "-l", "en"])
        assert res_sample_en.exit_code == 0
        assert "Sample TISAX Excel catalog generated" in res_sample_en.output

        res_convert_en = runner.invoke(
            cli,
            [
                "convert",
                "-i",
                str(excel_path_en),
                "-o",
                str(oscal_path_en),
                "--title",
                "English TISAX Catalog",
                "-l",
                "en",
            ],
        )
        assert res_convert_en.exit_code == 0
        assert "Successfully generated OSCAL catalog" in res_convert_en.output

        res_val_en = runner.invoke(cli, ["validate", "-i", str(oscal_path_en), "-l", "en"])
        assert res_val_en.exit_code == 0
        assert "Valid OSCAL Catalog" in res_val_en.output


def test_cli_validate_nonexistent_file():
    runner = CliRunner()
    result = runner.invoke(cli, ["validate", "-i", "nonexistent_file.json"])
    assert result.exit_code != 0
