# SPDX-FileCopyrightText: 2026 Volker Schwaberow <volker@schwaberow.de>
#
# SPDX-License-Identifier: MIT

import logging
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

import pandas as pd

from .i18n import t
from .models import TisaxCatalogData, TisaxControlItem

logger = logging.getLogger(__name__)


class TisaxExcelParser:

    skip_keywords: List[str] = [
        "cover",
        "deckblatt",
        "inhaltsverzeichnis",
        "version",
        "änderung",
        "changelog",
        "anleitung",
        "instruction",
        "definitions",
        "glossar",
        "license",
        "kpi",
    ]

    valid_keywords: List[str] = [
        "isa",
        "tisax",
        "information",
        "sicherheit",
        "security",
        "prototyp",
        "datenschutz",
        "data protection",
        "ot",
        "katalog",
        "catalog",
        "vda",
        "sheet1",
        "tabelle1",
        "connection",
        "3rd parties",
        "third parties",
    ]

    def __init__(self, catalog_data: Optional[TisaxCatalogData] = None, lang: str = "de"):
        self.lang = lang
        if catalog_data:
            self.catalog_data = catalog_data
        else:
            self.catalog_data = TisaxCatalogData(
                title=t("catalog_title_default", lang=lang),
                description=t("catalog_desc_default", lang=lang),
            )

    def parse(
        self,
        file_path: Union[str, Path],
        sheet_name: Optional[str] = None,
        column_mapping: Optional[Dict[str, str]] = None,
    ) -> TisaxCatalogData:
        file_path = Path(file_path)
        if not file_path.exists():
            raise FileNotFoundError(f"Input file not found: {file_path}")

        try:
            excel_file = pd.ExcelFile(file_path)
        except Exception:
            try:
                excel_file = pd.ExcelFile(file_path, engine="xlrd")
            except Exception:
                excel_file = pd.ExcelFile(file_path, engine="openpyxl")

        self.detect_catalog_metadata(excel_file, file_path.name, lang=self.lang)

        sheets_to_process = self.select_sheets(excel_file, sheet_name)
        controls: List[TisaxControlItem] = []

        for sheet in sheets_to_process:
            try:
                df = excel_file.parse(sheet)
                parsed_items = self.parse_dataframe(df, sheet_name=sheet, column_mapping=column_mapping)
                if not parsed_items:
                    parsed_items = self.parse_block_dataframe(df, sheet_name=sheet)
                controls.extend(parsed_items)
            except Exception as e:
                logger.warning(f"Error parsing sheet '{sheet}': {e}")
                if sheet_name:
                    raise

        self.catalog_data.controls = controls
        return self.catalog_data

    def detect_catalog_metadata(self, excel_file: pd.ExcelFile, filename: str, lang: str = "de") -> None:
        default_title = t("catalog_title_default", lang=lang)
        fn_match = re.search(r"isa.*?(\d+(?:[\.\-_]\d+)+)", filename, re.IGNORECASE)
        if not fn_match:
            fn_match = re.search(r"isa[_\s.\-]*v?(\d+)", filename, re.IGNORECASE)
        if fn_match:
            ver_str = fn_match.group(1).replace("-", ".").replace("_", ".").rstrip(".")
            self.catalog_data.version = ver_str
            self.catalog_data.title = f"{default_title} v{self.catalog_data.version}"

        cover_sheets = [
            s for s in excel_file.sheet_names
            if any(k in s.lower() for k in ["cover", "deckblatt", "version", "titel"])
        ]
        if cover_sheets:
            try:
                cover_df = excel_file.parse(cover_sheets[0])
                text_content = cover_df.to_string()
                pattern = r"(?:VDA\s*ISA|TISAX)\s*(?:Version|v)?\s*(\d+\.\d+(?:\.\d+)?)"
                v_match = re.search(pattern, text_content, re.IGNORECASE)
                if v_match:
                    self.catalog_data.version = v_match.group(1).rstrip(".")
                    self.catalog_data.title = f"{default_title} v{self.catalog_data.version}"
            except (ValueError, KeyError, IndexError, AttributeError) as e:
                logger.debug(f"Could not extract metadata from cover sheet '{cover_sheets[0]}': {e}")

    def select_sheets(self, excel_file: pd.ExcelFile, sheet_name: Optional[str]) -> List[str]:
        if sheet_name:
            return [sheet_name]

        sheets = []
        for sheet in excel_file.sheet_names:
            s_lower = sheet.lower().strip()
            if any(kw in s_lower for kw in self.skip_keywords):
                continue
            if any(kw in s_lower for kw in self.valid_keywords):
                sheets.append(sheet)

        if not sheets:
            sheets = [
                s for s in excel_file.sheet_names
                if not any(kw in s.lower().strip() for kw in self.skip_keywords)
            ]

        return sheets

    def parse_dataframe(
        self,
        df: pd.DataFrame,
        sheet_name: str,
        column_mapping: Optional[Dict[str, str]] = None,
    ) -> List[TisaxControlItem]:
        controls: List[TisaxControlItem] = []

        if df.empty:
            return controls

        df = self.locate_and_set_header(df)
        col_map = self.match_columns(df, column_mapping=column_mapping)

        if not col_map["control_id"] or not col_map["title"]:
            return []

        current_section_id = "1"
        current_section_title = sheet_name

        for _, row in df.iterrows():
            cid_val = self._extract_row_val(row, col_map, "control_id")
            if cid_val.endswith(".0") and cid_val[:-2].isdigit():
                cid_val = cid_val[:-2]

            title_val = self._extract_row_val(row, col_map, "title")
            sec_id_val = self._extract_row_val(row, col_map, "section_id")
            sec_title_val = self._extract_row_val(row, col_map, "section_title")

            if sec_id_val:
                current_section_id = sec_id_val
            if sec_title_val:
                current_section_title = sec_title_val

            if not cid_val and not title_val:
                continue

            if cid_val and ("kapitel" in cid_val.lower() or "section" in cid_val.lower()) and not title_val:
                current_section_title = cid_val
                continue

            if not cid_val:
                cid_val = f"{sheet_name}-{len(controls) + 1}"

            item = TisaxControlItem(
                control_id=cid_val,
                section_id=current_section_id or "1",
                section_title=current_section_title or sheet_name,
                title=title_val or f"Control {cid_val}",
                must_requirements=self._extract_cell_str(row, col_map["must_requirements"]),
                should_requirements=self._extract_cell_str(row, col_map["should_requirements"]),
                high_protection_requirements=self._extract_cell_str(row, col_map["high_protection_requirements"]),
                very_high_protection_requirements=self._extract_cell_str(
                    row, col_map["very_high_protection_requirements"]
                ),
                implementation_guidance=self._extract_cell_str(row, col_map["implementation_guidance"]),
                maturity_levels=self._extract_maturity_levels(row),
                module=sheet_name,
            )
            controls.append(item)

        return controls

    def parse_block_dataframe(self, df: pd.DataFrame, sheet_name: str) -> List[TisaxControlItem]:
        controls: List[TisaxControlItem] = []
        curr_sec_id = "1"
        curr_sec_title = sheet_name
        curr_ctrl: Optional[Dict[str, Any]] = None

        for _, row in df.iterrows():
            vals = [str(v).strip() for v in row.values if pd.notna(v)]
            if not vals:
                continue

            c0 = vals[0]
            c1 = vals[1] if len(vals) > 1 else ""

            if re.match(r"^\d+$", c0) and c1 and not re.match(r"^\d+\.\d+", c0):
                curr_sec_id = c0
                curr_sec_title = c1
                continue

            if re.match(r"^(?:[A-Z]\.)?\d+\.\d+(?:\.\d+)?$", c0) and len(c1) > 5:
                if curr_ctrl:
                    controls.append(self._dict_to_control_item(curr_ctrl, sheet_name))
                curr_ctrl = {
                    "id": c0,
                    "sec_id": curr_sec_id,
                    "sec_title": curr_sec_title,
                    "title": c1,
                    "must": None,
                    "should": None,
                    "high": None,
                    "vhigh": None,
                    "guidance": None,
                    "maturity_levels": {},
                }
                continue

            if curr_ctrl:
                row_text = " ".join(vals)
                r_lower = row_text.lower()
                if any(kw in r_lower for kw in ["must include", "muss-anforderungen", "requirements:"]):
                    curr_ctrl["must"] = vals[-1]
                elif any(
                    kw in r_lower
                    for kw in ["soll-anforderungen", "soll-anforderung", "soll:", "empfohlen", "recommended"]
                ):
                    curr_ctrl["should"] = vals[-1]
                elif any(kw in r_lower for kw in ["objective:", "umsetzungshinweise", "ziel:"]):
                    curr_ctrl["guidance"] = vals[-1]
                elif any(kw in r_lower for kw in ["high protection", "erhöhter schutzbedarf"]):
                    curr_ctrl["high"] = vals[-1]
                elif any(kw in r_lower for kw in ["very high protection", "sehr hoher schutzbedarf"]):
                    curr_ctrl["vhigh"] = vals[-1]
                else:
                    mat_match = re.search(
                        r"(?:reifegrad|maturity\s*level|level|stufe)[\s\-_]*([0-5])",
                        row_text,
                        re.IGNORECASE,
                    )
                    if mat_match:
                        lvl = int(mat_match.group(1))
                        curr_ctrl["maturity_levels"][lvl] = vals[-1]

        if curr_ctrl:
            controls.append(self._dict_to_control_item(curr_ctrl, sheet_name))

        return controls

    @staticmethod
    def _dict_to_control_item(d: Dict[str, Any], module_name: str) -> TisaxControlItem:
        return TisaxControlItem(
            control_id=d["id"],
            section_id=d["sec_id"],
            section_title=d["sec_title"],
            title=d["title"],
            must_requirements=d["must"],
            should_requirements=d["should"],
            high_protection_requirements=d["high"],
            very_high_protection_requirements=d["vhigh"],
            implementation_guidance=d["guidance"],
            maturity_levels=d.get("maturity_levels", {}),
            module=module_name,
        )

    @staticmethod
    def _extract_cell_str(row: pd.Series, col_name: Optional[str]) -> Optional[str]:
        if col_name and pd.notna(row[col_name]):
            val = str(row[col_name]).strip()
            return val if val else None
        return None

    @staticmethod
    def _extract_row_val(row: pd.Series, col_map: Dict[str, Optional[str]], key: str) -> str:
        col = col_map.get(key)
        if col and pd.notna(row[col]):
            return str(row[col]).strip()
        return ""

    @staticmethod
    def _extract_maturity_levels(row: pd.Series) -> Dict[int, str]:
        maturity_levels: Dict[int, str] = {}
        for col in row.index:
            col_str = str(col).strip()
            match = re.search(
                r"(?:reifegrad|maturity\s*level|level|stufe)[\s\-_]*([0-5])",
                col_str,
                re.IGNORECASE,
            )
            if match and pd.notna(row[col]):
                lvl = int(match.group(1))
                val = str(row[col]).strip()
                if val:
                    maturity_levels[lvl] = val
        return maturity_levels

    @staticmethod
    def locate_and_set_header(df: pd.DataFrame) -> pd.DataFrame:
        signature_kws = [
            "isa",
            "2027",
            "frage",
            "question",
            "muss",
            "must",
            "soll",
            "should",
            "anforderung",
            "requirement",
            "schutzbedarf",
            "umsetzungshinweise",
            "guidance",
            "prüffrage",
            "control",
            "nr",
            "no",
            "prozess",
            "nis2",
            "ai",
            "reifegrad",
        ]

        def count_matches(col_list: List[str]) -> int:
            col_str = " ".join([str(c).lower() for c in col_list])
            return sum(1 for kw in signature_kws if kw in col_str)

        if count_matches(list(df.columns)) >= 2:
            return df

        header_idx = -1
        for idx in range(min(20, len(df))):
            row_vals = [str(val).strip() for val in df.iloc[idx].values if pd.notna(val)]
            if count_matches(row_vals) >= 2:
                header_idx = idx
                break

        if header_idx != -1:
            df.columns = [str(c).strip() for c in df.iloc[header_idx]]
            return df.iloc[header_idx + 1 :].reset_index(drop=True)

        return df

    def match_columns(
        self,
        df: pd.DataFrame,
        column_mapping: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Optional[str]]:
        col_patterns = {
            "control_id": [
                r"^(?:isa[\s\-_]*(?:2027)?[\s\-_]*)?(?:nr\.?|id|no\.?|frage[\s\-_]*nr\.?)$",
                r"^control[\s\-_]*id$",
                r"^prozess[\s\-_]*id$",
                r"^req(?:uirement)?[\s\-_]*id$",
                r"^item$",
            ],
            "section_id": [
                r"^kapitel[\s\-_]*(?:nr\.?|id)?$",
                r"^section[\s\-_]*(?:no\.?|id)?$",
                r"^gruppe$",
            ],
            "section_title": [
                r"^titel[\s\-_]*kapitel$",
                r"^kapitel[_\s]*bezeichnung$",
                r"^section[\s\-_]*title$",
                r"^kategorie$",
                r"^domain$",
                r"^thema$",
            ],
            "title": [
                r"^prüffrage$",
                r"^frage\s*(?:[\/\\]\s*kriterium)?$",
                r"^question$",
                r"^control[\s\-_]*title$",
                r"^kriterium$",
                r"^titel$",
            ],
            "must_requirements": [
                r"^muss[\s\-_]*anforderung(?:en)?$",
                r"^muss$",
                r"^mindestanforderungen$",
                r"^base[\s\-_]*requirements$",
                r"^mandatory[\s\-_]*requirement(?:s)?$",
                r"^mandatory$",
            ],
            "should_requirements": [
                r"^soll[\s\-_]*anforderung(?:en)?$",
                r"^soll$",
                r"^recommended[\s\-_]*requirement(?:s)?$",
                r"^should$",
            ],
            "high_protection_requirements": [
                r"^(?:erhöhter|hoher)[\s\-_]*schutzbedarf$",
                r"^schutzbedarf[\s\-_]*hoch$",
                r"^high[\s\-_]*protection(?:[\s\-_]*requirement)?$",
            ],
            "very_high_protection_requirements": [
                r"^sehr[\s\-_]*hoher[\s\-_]*schutzbedarf$",
                r"^schutzbedarf[\s\-_]*sehr[\s\-_]*hoch$",
                r"^very[\s\-_]*high[\s\-_]*protection(?:[\s\-_]*requirement)?$",
            ],
            "implementation_guidance": [
                r"^umsetzungshinweise$",
                r"^(?:beispiele\s*[\/\\]\s*)?umsetzungshinweise$",
                r"^implementation[\s\-_]*guidance$",
                r"^guidance$",
                r"^beispiele$",
            ],
        }

        matched: Dict[str, Optional[str]] = {}
        for key, patterns in col_patterns.items():
            matched[key] = None

            if column_mapping and key in column_mapping:
                user_col = column_mapping[key]
                if user_col in df.columns:
                    matched[key] = user_col
                    continue

            for pat in patterns:
                rx = re.compile(pat, re.IGNORECASE)
                for col in df.columns:
                    col_str = str(col).strip()
                    if rx.search(col_str):
                        matched[key] = col
                        break
                if matched[key]:
                    break

        return matched
