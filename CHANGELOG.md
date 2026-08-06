# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] - 2026-08-06

Initial release.

### Added

- `tisax2oscal` CLI with `convert`, `generate-sample`, and `validate` commands
- Conversion of ENX TISAX / VDA ISA assessment catalogs (Excel `.xlsx`/`.xls` and JSON) to NIST OSCAL Catalog JSON via IBM Compliance Trestle
- Support for VDA ISA versions 1.2 through 6.0.3 and the 2027 draft, in German and English
- Heuristic Excel parsing with tabular and block-layout strategies, automatic header detection, and keyword-driven sheet/column matching
- OSCAL catalog validation (structural checks plus Trestle `catalog`, `duplicates`, and `refs` validators)
- German/English i18n for CLI messages and generated OSCAL parts
- Sample workbook generator for evaluation without official catalog files
