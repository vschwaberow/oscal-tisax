# SPDX-FileCopyrightText: 2026 Volker Schwaberow <volker@schwaberow.de>
#
# SPDX-License-Identifier: MIT

from dataclasses import dataclass, field
from typing import Dict, List, Optional


@dataclass
class TisaxControlItem:
    control_id: str
    section_id: str
    section_title: str
    title: str
    question: Optional[str] = None
    must_requirements: Optional[str] = None
    should_requirements: Optional[str] = None
    high_protection_requirements: Optional[str] = None
    very_high_protection_requirements: Optional[str] = None
    implementation_guidance: Optional[str] = None
    maturity_levels: Dict[int, str] = field(default_factory=dict)
    module: str = ""
    ref_id: Optional[str] = None


@dataclass
class TisaxCatalogData:
    title: str = ""
    version: str = ""
    publisher: str = ""
    description: str = ""
    controls: List[TisaxControlItem] = field(default_factory=list)
