# oscal-tisax

Converts ENX TISAX / VDA ISA catalogs (Excel/JSON) into NIST OSCAL Catalog JSON using IBM Compliance Trestle.

## Supported Versions & Formats

Supports VDA ISA catalog versions in German and English:
- VDA ISA 2027 (draft)
- VDA ISA 6.x (v6.0.0 – v6.0.3)
- VDA ISA 5.x (v5.0 – v5.1.0)
- VDA ISA 4.x (v4.0.0 – v4.1.1)
- VDA ISA legacy versions (v1.2, v2.1, v3.0)

Input file formats: `.xlsx`, `.xls`, `.excel`, `.json`.

## Obtaining TISAX / VDA ISA Catalogs

> [!IMPORTANT]
> Official TISAX / VDA ISA catalog files are copyrighted by **ENX Association** and the **VDA (Verband der Automobilindustrie)** and are **not included** in this repository. You must download the catalog files yourself prior to conversion.

### Step-by-Step Download Instructions

1. **Access the Official Portals:**
   - **ENX Association Portal:** [https://portal.enx.com/en-US/tisax/](https://portal.enx.com/en-US/tisax/) or [https://www.enx.com/tisax/](https://www.enx.com/tisax/)
   - **VDA Website:** [https://www.vda.de](https://www.vda.de) (Search for *VDA ISA Catalog*)
2. **Download the Excel Catalog:**
   - Register or log in if required (the standard VDA ISA assessment catalog Excel sheet is provided free of charge for automotive supply chain participants).
   - Download the catalog Excel document (e.g., `ISA_v6.0.3.xlsx` or `ISA_v5.1.0.xlsx`).
3. **Convert to OSCAL:**
   - Execute `tisax2oscal` specifying your downloaded catalog path:
     ```bash
     tisax2oscal convert -i /path/to/ISA_v6.0.3.xlsx -o oscal_catalog.json
     ```

> [!TIP]
> For evaluation, testing, or offline demonstration without downloading official catalogs, generate a sample workbook:
> ```bash
> tisax2oscal generate-sample -o sample_vda_isa.xlsx -l de
> ```

## Installation

Requires Python 3.10+.

```bash
pip install -e .
```

For development (including pytest, mypy, and ruff):

```bash
pip install -e ".[dev]"
```

## CLI Reference

`oscal-tisax` provides the `tisax2oscal` CLI entrypoint.

Global options:
- `-v, --verbose`: Enable verbose debug logging output.
- `--version`: Show package version.

### Convert TISAX to OSCAL

```bash
tisax2oscal convert -i catalog.xlsx -o oscal_catalog.json -l de
```

Options:
- `-i, --input PATH`: Input file (.xlsx, .xls, .excel, .json) [required].
- `-o, --output PATH`: Output OSCAL JSON path [required].
- `-l, --lang, --language [de|en]`: Target language for generated parts/remarks (`de` or `en`, default: `de`).
- `--title TEXT`: Override catalog title.
- `--version TEXT`: Override catalog version.
- `--sheet TEXT`: Process a specific worksheet.

### Generate Sample Workbook

```bash
tisax2oscal generate-sample -o sample_vda_isa.xlsx -l de
```

Options:
- `-o, --output PATH`: Output sample Excel file path (default: `sample_tisax_vda_isa.xlsx`).
- `-l, --lang, --language [de|en]`: Sample language (`de` or `en`, default: `de`).

### Validate OSCAL JSON

```bash
tisax2oscal validate -i oscal_catalog.json -l de
```

Options:
- `-i, --input PATH`: Input OSCAL JSON catalog file path [required].
- `-l, --lang, --language [de|en]`: Language for validation output messages (`de` or `en`, default: `de`).

## Python API

```python
from pathlib import Path
from oscal_tisax.converter import TisaxOscalConverter
from oscal_tisax.validator import OscalCatalogValidator
from trestle.oscal.catalog import Catalog

# 1. Initialize converter with language preference
converter = TisaxOscalConverter(lang="de")

# 2. Parse Excel or JSON catalog
converter.parse_excel("VDA-ISA_EN_6-0-3.xlsx", column_mapping=None)
# Or parse custom JSON:
# converter.parse_json("tisax_catalog.json")

# 3. Export to OSCAL Catalog (with configurable OSCAL schema version)
oscal_catalog = converter.to_oscal_catalog(lang="de", oscal_version="1.0.0")
output_path = converter.save_oscal_json(oscal_catalog, "oscal_catalog.json")

# 4. Perform deep semantic OSCAL validation (UUID v4, Trestle refs, duplicates, catalog rules)
is_valid, errors = OscalCatalogValidator.validate_file(output_path)
if is_valid:
    catalog_obj = Catalog.oscal_read(output_path)
    print(f"Validated Catalog: {catalog_obj.metadata.title}")
else:
    print(f"Validation errors: {errors}")
```

## Schema Mapping

| TISAX / VDA ISA Element | OSCAL Catalog Element | Description |
| :--- | :--- | :--- |
| Catalog Metadata | `catalog.metadata` | Title, version, publisher, published date, UUID |
| Publisher Entity | `metadata.parties`, `metadata.responsible_parties`, `metadata.roles` | Structured OSCAL publisher party & role (`role_id="publisher"`) |
| Catalog Description | `metadata.props[name="description"]`, `metadata.remarks` | Catalog summary prose and properties |
| Module Sheet | `catalog.groups[i]` | Outer module group (*Information Security*, *Prototype Protection*, etc.) |
| Section / Category | `catalog.groups[i].groups[j]` | Inner section group (*Policies*, *HR*, etc.) |
| Control / Question ID | `control.id`, `control.props[name="label"]` | OSCAL ID (`tisax-1.1.1`, `tisax-ot.1.1`) |
| Question Title | `control.title`, `part[name="statement"]` | Control title and statement |
| Detailed Question | `part[name="objective"]` | Detailed question / control objective |
| Muss-Anforderungen | `part[name="item", title="Muss-Anforderungen"]` | Mandatory requirements |
| Soll-Anforderungen | `part[name="item", title="Soll-Anforderungen"]` | Recommended requirements |
| Erhöhter Schutzbedarf | `part[name="item", title="Erhöhter Schutzbedarf"]` | High protection level requirements |
| Sehr hoher Schutzbedarf | `part[name="item", title="Sehr hoher Schutzbedarf"]` | Very high protection level requirements |
| Umsetzungshinweise | `part[name="guidance"]` | Implementation guidance |
| Reifegrade (0–5) | `part[name="evaluation-criteria"]` | Maturity level criteria (ISO/IEC 33004) |
| Reference ID | `control.props[name="ref-id"]` | Custom reference ID |

## Development & Testing

Run the full test suite with pytest:

```bash
pytest
```

Run linter checks with ruff:

```bash
ruff check src/ tests/
```

## License

MIT License — Copyright (c) 2026 Volker Schwaberow <volker@schwaberow.de>. See [LICENSE](LICENSE).
