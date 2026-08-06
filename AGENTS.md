# AGENTS.md

Guide for AI agents working in the `oscal-tisax` repository.

## Project Summary

Converts ENX TISAX / VDA ISA assessment catalogs (Excel or a custom JSON shape) into NIST OSCAL Catalog JSON, built on top of IBM Compliance Trestle. Ships a `tisax2oscal` CLI and a small Python API.

- Python 3.10+, declared in `pyproject.toml`
- Layout: `src/` package `oscal_tisax` (installed editable via `pip install -e .`)
- MIT-licensed (`LICENSE` file; SPDX headers in `src/oscal_tisax/*.py`), (C) 2026 Volker Schwaberow

## Essential Commands

The project ships a local virtualenv at `.venv/`. Activate it or prefix commands with `.venv/bin/`.

```bash
# Install (editable) — registers the tisax2oscal CLI entry point
pip install -e .

# Run the full test suite (pytest config lives in pyproject.toml: testpaths=["tests"], addopts="-v --tb=short")
pytest
# Or a single file / test
pytest tests/test_converter.py::test_tisax_model_to_oscal

# CLI usage
tisax2oscal convert -i catalog.xlsx -o oscal_catalog.json -l de
tisax2oscal generate-sample -o sample.xlsx -l en
tisax2oscal validate -i oscal_catalog.json

# Module equivalent of the CLI
python -m oscal_tisax.cli
```

There is no Makefile and no tox. CI is a minimal GitHub Actions workflow (`.github/workflows/ci.yml`): ruff + pytest on Python 3.10–3.13. `pyproject.toml` carries the tool config: `[tool.pytest.ini_options]` (test discovery + `addopts`), `[tool.mypy]`, and `[tool.ruff]` (line-length 120, lint rules `E, F, W, I`). Tests run from the project root by default.

## Architecture & Data Flow

Control flow is one-directional and lives in `src/oscal_tisax/`:

```
Excel / JSON input
      │
      ▼
TisaxOscalConverter.parse_excel ──► TisaxExcelParser.parse
      │                                   │
      │                                   ├─ detect_catalog_metadata (filename + cover sheet)
      │                                   ├─ select_sheets            (skip/valid keyword filters)
      │                                   ├─ locate_and_set_header    (auto header row detection)
      │                                   ├─ match_columns            (regex column mapping)
      │                                   └─ parse_dataframe  ▲  fallback  ▲  parse_block_dataframe
      ▼                                   (tabular layout)            (stacked ISA 4.x layout)
TisaxCatalogData (list[TisaxControlItem])
      │
      ▼
TisaxOscalConverter.to_oscal_catalog
      ├─ groups controls by module  → Group1 (outer)
      ├─ then by section            → Group2 (inner)
      ├─ builds Control + Property + Part per item
      └─ returns trestle.oscal.catalog.Catalog
      │
      ▼
save_oscal_json  ──► Catalog.oscal_write(path)
```

### Module responsibilities

| File | Role |
| --- | --- |
| `models.py` | Plain `@dataclass` containers: `TisaxControlItem`, `TisaxCatalogData`. No logic. |
| `excel_parser.py` | All Excel ingestion: header detection, column matching, two parser strategies, sheet filtering, metadata sniffing. |
| `converter.py` | `TisaxOscalConverter`: orchestrates parse → transform → OSCAL export. Owns ID sanitization and unique-ID dedup. |
| `validator.py` | `OscalCatalogValidator`: structural checks + Trestle semantic validators (`catalog`, `duplicates`, `refs`). |
| `cli.py` | Click group with `convert`, `generate-sample`, `validate`. Thin wrapper over the above. |
| `i18n.py` | `t(key, lang, **kwargs)` translation lookup. `de` and `en` maps; `de` is the fallback for unknown langs. |
| `sample_generator.py` | Writes a sample workbook from `data/sample_catalog_{de,en}.json` via pandas/openpyxl. |

## Critical, Non-Obvious Conventions

### Excel parsing is heuristic and keyword-driven

The parser must handle many VDA ISA versions (1.x through 6.x plus a 2027 draft) in German and English, with no fixed schema. Three keyword lists drive behavior — edit them when adding support for new catalog variants:

1. **`TisaxExcelParser.select_sheets`** — `skip_keywords` (Cover, Changelog, Instructions…) vs `valid_keywords` (ISA, TISAX, Informationssicherheit, OT, …). A sheet must match a valid keyword to be processed; if none match, *all* non-skipped sheets are processed.
2. **`TisaxExcelParser.locate_and_set_header`** — `signature_kws` detects the header row by scanning the first 20 rows for ≥2 keyword hits. If the existing column header already matches, the dataframe is returned unchanged.
3. **`TisaxExcelParser.match_columns`** — `col_patterns` maps each logical field (`control_id`, `title`, `must_requirements`, …) to a list of regexes. **Add new column-header variants here**, not at call sites.

### Two parser strategies with automatic fallback

`parse()` always tries `parse_dataframe` (tabular, header-based) first. If it returns zero controls, the parser falls back to `parse_block_dataframe`, which reconstructs controls from the stacked layout used by ISA 4.x (control ID row followed by Objective/Requirements/maturity rows). Do not assume which strategy ran — only the resulting `TisaxControlItem` list is stable.

### Maturity levels are discovered by regex on column names

`_extract_maturity_levels` scans every column header for `(?:reifegrad|maturity\s*level|level|stufe)[\s\-_]*([0-5])`. Levels outside 0–5 are silently ignored. The block parser uses the same regex on row text. Adding a new maturity-column naming convention means updating both call sites.

### Trestle `Group1` / `Group2` are version-dependent

`to_oscal_catalog` resolves the outer/inner group classes defensively:

```python
Group1 = getattr(cat, "Group1", None) or getattr(cat, "Group", None)
Group2 = getattr(cat, "Group2", None) or getattr(cat, "Group", None)
```

Installed Trestle (4.2.0 at time of writing) exposes `Group1` and `Group2`. Do not hardcode `cat.Group` — keep the fallback so the converter works across Trestle minor versions.

### OSCAL IDs must be NCName-safe and unique

`sanitize_id` strips non-`[a-zA-Z0-9.\-_]` chars, collapses runs of `-`, lowercases, and prepends `id-` if the result does not start with a letter. `_generate_unique_id` then appends `-2`, `-3`, … to defuse duplicate control IDs across modules. Both must remain in sync — a duplicate ID is an OSCAL schema violation that Trestle's `duplicates` validator will flag.

### Default language is German

`DEFAULT_LANG = "de"` in `i18n.py`. The CLI defaults to `de`, `TisaxOscalConverter(lang="de")` defaults to `de`, and `t()` falls back to `de` for any unknown language code. When adding user-facing strings, add them to **both** the `de` and `en` dictionaries, and route through `t(...)` — never inline German/English literals in `converter.py`, `cli.py`, or `sample_generator.py`.

### Validator reaches into Trestle's internal validator registry

`OscalCatalogValidator.validate_catalog` instantiates Trestle validators via `validator_factory.get(argparse.Namespace(mode=mode))` for modes `catalog`, `duplicates`, `refs`. This is not a public API surface — if a Trestle upgrade changes `validator_factory`, this is the place that will break.

## Testing Patterns

- **39 tests, no fixtures directory.** Every test builds its input programmatically with `pd.DataFrame(...)` + `pd.ExcelWriter(...)` into a `tempfile.TemporaryDirectory()`, then parses and asserts. Follow this pattern for new tests — do not add binary `.xlsx` fixtures (they are gitignored).
- Tests live in `tests/` at the repo root and import the installed package as `from oscal_tisax...`. Run `pip install -e .` before running tests if dependencies changed.
- **Official VDA ISA Excel files are not in the repo** (copyrighted by ENX/VDA). `generate-sample` and the inline DataFrames are the only sources of test input.
- CLI tests use `click.testing.CliRunner` and assert on German *and* English output strings (see `test_cli.py::test_cli_german_and_english`). When changing a CLI message, update `i18n.py` and the matching assertion together.
- Two output files: `output_oscal.json` (gitignored) and `examples/output_vda_404.json` (checked-in reference OSCAL output).

## Gotchas

- `.gitignore` excludes `*.xlsx` repo-wide. Any sample workbook you want to keep must be force-added or stored elsewhere.
- `pd.ExcelFile` is opened with no engine first; on failure it retries with `xlrd` then `openpyxl`. Old `.xls`/`.excel` files need `xlrd`; modern `.xlsx` needs `openpyxl`. Both are in `pyproject.toml` dependencies.
- Float-int coercion: pandas reads numeric IDs as floats. `parse_dataframe` strips a trailing `.0` from control IDs (e.g. `1.0` → `1`) but only when the remainder is all digits.
- `TisaxCatalogData` defaults to `version="6.0.0"`. `detect_catalog_metadata` overrides this from the filename regex `isa[_\s.\-]*v?(\d+(?:[\.\-_]\d+)*)` and optionally from a cover sheet. If a test asserts on `catalog_data.version`, the input filename matters.
- **CLI help strings are always German.** Click decorators evaluate `t(...)` at module import time with `lang="de"` (the default). The `-l en` flag only changes runtime messages, not `--help` output. This is a Click limitation (decorators run at import time), not a bug.
- The `data/` directory is packaged via `[tool.setuptools.package-data]`. New JSON files added there are automatically included in builds, but only if the glob `*.json` still matches.
