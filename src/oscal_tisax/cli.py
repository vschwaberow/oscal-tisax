# SPDX-FileCopyrightText: 2026 Volker Schwaberow <volker@schwaberow.de>
#
# SPDX-License-Identifier: MIT

import logging
import sys
from pathlib import Path

import click

from .converter import TisaxOscalConverter
from .i18n import t
from .sample_generator import generate_sample_tisax_excel
from .validator import OscalCatalogValidator


@click.group()
@click.option("-v", "--verbose", is_flag=True, help=t("cli_help_verbose"))
@click.version_option(package_name="oscal-tisax")
def cli(verbose: bool):
    log_level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=log_level,
        format="%(levelname)s: %(message)s",
    )


@cli.command("convert", help=t("cli_help_convert"))
@click.option("-i", "--input", "input_file", required=True, type=click.Path(exists=True), help=t("cli_help_input"))
@click.option("-o", "--output", "output_file", required=True, type=click.Path(), help=t("cli_help_output"))
@click.option("--title", default=None, help=t("cli_help_title"))
@click.option("--version", "cat_version", default=None, help=t("cli_help_version"))
@click.option("--sheet", default=None, help=t("cli_help_sheet"))
@click.option(
    "-l",
    "--lang",
    "--language",
    "lang",
    type=click.Choice(["de", "en"], case_sensitive=False),
    default="de",
    show_default=True,
    help=t("cli_help_lang"),
)
def convert_cmd(input_file, output_file, title, cat_version, sheet, lang):
    lang = lang.lower()
    try:
        click.echo(t("cli_processing_input", lang=lang, input_file=input_file))
        converter = TisaxOscalConverter(lang=lang)

        in_path = Path(input_file)
        if in_path.suffix.lower() == ".json":
            converter.parse_json(in_path)
        else:
            converter.parse_excel(in_path, sheet_name=sheet)

        if title:
            converter.catalog_data.title = title
        if cat_version:
            converter.catalog_data.version = cat_version

        click.echo(t("cli_parsed_controls", lang=lang, count=len(converter.catalog_data.controls)))
        click.echo(t("cli_transforming", lang=lang))
        oscal_catalog = converter.to_oscal_catalog(lang=lang)

        out_path = converter.save_oscal_json(oscal_catalog, output_file)
        click.echo(t("cli_generated_success", lang=lang, out_path=out_path))
    except Exception as e:
        click.echo(t("cli_conversion_failed", lang=lang, error=e), err=True)
        sys.exit(1)


@cli.command("generate-sample", help=t("cli_help_sample"))
@click.option(
    "-o",
    "--output",
    "output_file",
    default="sample_tisax_vda_isa.xlsx",
    show_default=True,
    help=t("cli_help_output"),
)
@click.option(
    "-l",
    "--lang",
    "--language",
    "lang",
    type=click.Choice(["de", "en"], case_sensitive=False),
    default="de",
    show_default=True,
    help=t("cli_help_lang"),
)
def sample_cmd(output_file, lang):
    lang = lang.lower()
    try:
        out_path = generate_sample_tisax_excel(output_file, lang=lang)
        click.echo(t("cli_sample_generated", lang=lang, out_path=out_path))
    except Exception as e:
        click.echo(t("cli_conversion_failed", lang=lang, error=e), err=True)
        sys.exit(1)


@cli.command("validate", help=t("cli_help_validate"))
@click.option("-i", "--input", "input_file", required=True, type=click.Path(exists=True), help=t("cli_help_input"))
@click.option(
    "-l",
    "--lang",
    "--language",
    "lang",
    type=click.Choice(["de", "en"], case_sensitive=False),
    default="de",
    show_default=True,
    help=t("cli_help_lang"),
)
def validate_cmd(input_file, lang):
    lang = lang.lower()
    in_path = Path(input_file)
    is_valid, errors, catalog_obj = OscalCatalogValidator.validate_file(in_path)
    if is_valid and catalog_obj:
        group_count = len(catalog_obj.groups) if catalog_obj.groups else 0
        msg = t(
            "cli_valid_oscal",
            lang=lang,
            title=catalog_obj.metadata.title,
            version=catalog_obj.metadata.version,
        )
        click.echo(msg)
        click.echo(t("cli_contains_groups", lang=lang, count=group_count))
    else:
        for err in errors:
            click.echo(t("cli_validation_failed", lang=lang, error=err), err=True)
        sys.exit(1)


if __name__ == "__main__":
    cli()
