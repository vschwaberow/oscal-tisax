# SPDX-FileCopyrightText: 2026 Volker Schwaberow <volker@schwaberow.de>
#
# SPDX-License-Identifier: MIT

import json
import logging
import re
import unicodedata
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Set, Union

import trestle.oscal.catalog as cat

try:
    from trestle.oscal.catalog import Group1, Group2
except ImportError:
    from trestle.oscal.catalog import Group as Group1  # type: ignore
    from trestle.oscal.catalog import Group as Group2
from trestle.oscal.common import Metadata, Part, Property, Role

try:
    from trestle.oscal.common import Parties, ResponsibleParty
except ImportError:
    try:
        from trestle.oscal.common import Parties1 as Parties  # type: ignore
        from trestle.oscal.common import ResponsibleParty
    except ImportError:
        Parties = None  # type: ignore
        ResponsibleParty = None  # type: ignore

from .excel_parser import TisaxExcelParser
from .i18n import t
from .models import TisaxCatalogData, TisaxControlItem

logger = logging.getLogger(__name__)


class TisaxOscalConverter:

    def __init__(self, catalog_data: Optional[TisaxCatalogData] = None, lang: str = "de"):
        self.lang = lang
        if catalog_data:
            self.catalog_data = catalog_data
        else:
            self.catalog_data = TisaxCatalogData(
                title=t("catalog_title_default", lang=lang),
                description=t("catalog_desc_default", lang=lang),
            )

    @staticmethod
    def sanitize_id(raw_id: str, prefix: str = "tisax") -> str:
        normalized = unicodedata.normalize("NFKD", raw_id.strip())
        ascii_str = normalized.encode("ascii", "ignore").decode("ascii")
        clean = re.sub(r"[^a-zA-Z0-9.\-_]", "-", ascii_str)
        clean = re.sub(r"-+", "-", clean).strip("-")
        full_id = f"{prefix}-{clean}".lower() if prefix else clean.lower()
        if not full_id or not full_id[0].isalpha():
            full_id = f"id-{full_id}"
        return full_id

    def parse_excel(
        self,
        file_path: Union[str, Path],
        sheet_name: Optional[str] = None,
        column_mapping: Optional[Dict[str, str]] = None,
    ) -> TisaxCatalogData:
        parser = TisaxExcelParser(catalog_data=self.catalog_data, lang=self.lang)
        self.catalog_data = parser.parse(file_path, sheet_name=sheet_name, column_mapping=column_mapping)
        return self.catalog_data

    def parse_json(self, file_path: Union[str, Path]) -> TisaxCatalogData:
        file_path = Path(file_path)
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        self.catalog_data.title = data.get("title", self.catalog_data.title)
        self.catalog_data.version = data.get("version", self.catalog_data.version)
        self.catalog_data.publisher = data.get("publisher", self.catalog_data.publisher)
        self.catalog_data.description = data.get("description", self.catalog_data.description)

        controls = []
        for ctrl_data in data.get("controls", []):
            item = TisaxControlItem(
                control_id=str(ctrl_data.get("control_id", "")),
                section_id=str(ctrl_data.get("section_id", "")),
                section_title=str(ctrl_data.get("section_title", "")),
                title=str(ctrl_data.get("title", "")),
                question=ctrl_data.get("question"),
                must_requirements=ctrl_data.get("must_requirements"),
                should_requirements=ctrl_data.get("should_requirements"),
                high_protection_requirements=ctrl_data.get("high_protection_requirements"),
                very_high_protection_requirements=ctrl_data.get("very_high_protection_requirements"),
                implementation_guidance=ctrl_data.get("implementation_guidance"),
                maturity_levels={int(k): str(v) for k, v in ctrl_data.get("maturity_levels", {}).items()},
                module=ctrl_data.get("module", ""),
                ref_id=ctrl_data.get("ref_id"),
            )
            controls.append(item)

        self.catalog_data.controls = controls
        return self.catalog_data

    def to_oscal_catalog(self, lang: Optional[str] = None, oscal_version: str = "1.0.0") -> cat.Catalog:
        now = datetime.now(timezone.utc)
        effective_lang = lang or self.lang

        metadata = self._build_oscal_metadata(now, effective_lang, oscal_version)
        modules = self._group_controls_by_module()
        groups = self._build_group_hierarchy(modules, effective_lang)

        return cat.Catalog(
            uuid=str(uuid.uuid4()),
            metadata=metadata,
            groups=groups,
        )

    def _build_oscal_metadata(self, now: datetime, lang: str, oscal_version: str) -> Metadata:
        meta_props: List[Property] = []
        roles: List[Role] = []
        parties = []
        responsible_parties = []

        title = self.catalog_data.title or t("catalog_title_default", lang=lang)
        version = self.catalog_data.version or "unknown"
        publisher = self.catalog_data.publisher or "ENX Association / VDA"

        if publisher:
            pub_name = publisher.strip()
            meta_props.append(Property(name="publisher", value=pub_name))
            if Parties and ResponsibleParty:
                pub_uuid = str(uuid.uuid5(uuid.NAMESPACE_DNS, f"publisher:{pub_name}"))
                roles.append(Role(id="publisher", title="Publisher"))
                parties.append(
                    Parties(
                        uuid=pub_uuid,
                        type="organization",
                        name=pub_name,
                    )
                )
                responsible_parties.append(
                    ResponsibleParty(
                        role_id="publisher",
                        party_uuids=[pub_uuid],
                    )
                )

        if self.catalog_data.description:
            desc_text = self.catalog_data.description.strip()
            meta_props.append(Property(name="description", value=desc_text))

        remarks_text = t("remarks_generated", lang=lang, publisher=publisher)
        if self.catalog_data.description:
            remarks_text = f"{self.catalog_data.description.strip()}\n\n{remarks_text}"

        return Metadata(
            title=title,
            published=now,
            last_modified=now,
            version=version,
            oscal_version=oscal_version,
            remarks=remarks_text,
            props=meta_props if meta_props else None,
            roles=roles if roles else None,
            parties=parties if parties else None,
            responsible_parties=responsible_parties if responsible_parties else None,
        )

    def _group_controls_by_module(self) -> Dict[str, Dict[str, List[TisaxControlItem]]]:
        modules: Dict[str, Dict[str, List[TisaxControlItem]]] = {}
        for ctrl in self.catalog_data.controls:
            mod_name = ctrl.module or "Information Security"
            sec_key = f"{ctrl.section_id} - {ctrl.section_title}"
            if mod_name not in modules:
                modules[mod_name] = {}
            if sec_key not in modules[mod_name]:
                modules[mod_name][sec_key] = []
            modules[mod_name][sec_key].append(ctrl)
        return modules

    def _build_group_hierarchy(
        self, modules: Dict[str, Dict[str, List[TisaxControlItem]]], lang: str
    ) -> List[Group1]:
        groups: List[Group1] = []
        seen_ids: Set[str] = set()

        for mod_name, sec_dict in modules.items():
            mod_group_id = self.sanitize_id(mod_name, prefix="grp-module")
            sub_groups: List[Group2] = []

            for sec_key, items in sec_dict.items():
                sec_group_id = self.sanitize_id(sec_key, prefix="grp-sec")
                oscal_controls: List[cat.Control] = []

                for item in items:
                    ctrl_id = self._generate_unique_id(item.control_id, seen_ids)
                    if item.title and item.title.strip():
                        ctrl_title = item.title.strip()
                    else:
                        ctrl_title = f"Control {item.control_id}"

                    props = self._build_control_props(item)
                    parts = self._build_control_parts(ctrl_id, ctrl_title, item, lang=lang)

                    oscal_ctrl = cat.Control(
                        id=ctrl_id,
                        class_="tisax-control",
                        title=ctrl_title,
                        props=props,
                        parts=parts,
                    )
                    oscal_controls.append(oscal_ctrl)

                sec_group = Group2(
                    id=sec_group_id,
                    title=sec_key,
                    controls=oscal_controls,
                )
                sub_groups.append(sec_group)

            mod_group = Group1(
                id=mod_group_id,
                title=mod_name,
                groups=sub_groups,
            )
            groups.append(mod_group)

        return groups

    def _generate_unique_id(self, raw_id: str, seen_ids: Set[str]) -> str:
        base_id = self.sanitize_id(raw_id, prefix="tisax")
        ctrl_id = base_id
        counter = 0
        while ctrl_id in seen_ids:
            counter += 1
            ctrl_id = f"{base_id}-{counter}"
        seen_ids.add(ctrl_id)
        return ctrl_id

    @staticmethod
    def _build_control_props(item: TisaxControlItem) -> List[Property]:
        props: List[Property] = []
        if item.control_id and item.control_id.strip():
            props.append(Property(name="label", value=item.control_id.strip()))
        if item.section_id and item.section_id.strip():
            props.append(Property(name="section-id", value=item.section_id.strip()))
        if item.module and item.module.strip():
            props.append(Property(name="module", value=item.module.strip()))
        if item.ref_id and item.ref_id.strip():
            props.append(Property(name="ref-id", value=item.ref_id.strip()))
        return props

    @staticmethod
    def _build_control_parts(ctrl_id: str, ctrl_title: str, item: TisaxControlItem, lang: str = "de") -> List[Part]:
        parts: List[Part] = []

        parts.append(Part(id=f"{ctrl_id}-smt", name="statement", prose=ctrl_title))

        if item.question and item.question.strip() and item.question.strip() != ctrl_title:
            parts.append(Part(id=f"{ctrl_id}-obj", name="objective", prose=item.question.strip()))

        requirement_fields = [
            ("must_requirements", "req-must", "part_must_requirements"),
            ("should_requirements", "req-should", "part_should_requirements"),
            ("high_protection_requirements", "req-high", "part_high_protection"),
            ("very_high_protection_requirements", "req-vhigh", "part_very_high_protection"),
            ("implementation_guidance", "gdn", "part_implementation_guidance"),
        ]

        for attr, suffix, i18n_key in requirement_fields:
            prose = getattr(item, attr)
            if prose:
                parts.append(
                    Part(
                        id=f"{ctrl_id}-{suffix}",
                        name="guidance" if attr == "implementation_guidance" else "item",
                        title=t(i18n_key, lang=lang),
                        prose=prose,
                    )
                )

        if item.maturity_levels:
            for lvl, desc in item.maturity_levels.items():
                parts.append(
                    Part(
                        id=f"{ctrl_id}-lvl-{lvl}",
                        name="evaluation-criteria",
                        title=t("part_maturity_level", lang=lang, lvl=lvl),
                        prose=desc,
                    )
                )

        return parts

    def save_oscal_json(self, catalog: cat.Catalog, output_path: Union[str, Path]) -> Path:
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        catalog.oscal_write(output_path)
        logger.info(f"Successfully saved OSCAL catalog JSON to {output_path}")
        return output_path
