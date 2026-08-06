# SPDX-FileCopyrightText: 2026 Volker Schwaberow <volker@schwaberow.de>
#
# SPDX-License-Identifier: MIT

import argparse
import logging
import uuid
from pathlib import Path
from typing import List, Optional, Tuple, Union

from trestle.core.validator_factory import validator_factory
from trestle.oscal.catalog import Catalog

logger = logging.getLogger(__name__)


class OscalCatalogValidator:

    @classmethod
    def validate_file(cls, file_path: Union[str, Path]) -> Tuple[bool, List[str], Optional[Catalog]]:
        file_path = Path(file_path)
        if not file_path.exists():
            return False, [f"File not found: {file_path}"], None

        try:
            catalog_obj = Catalog.oscal_read(file_path)
        except Exception as e:
            return False, [f"Failed to parse OSCAL JSON structure: {e}"], None

        is_valid, errors = cls.validate_catalog(catalog_obj)  # type: ignore[arg-type]
        result_obj: Optional[Catalog] = catalog_obj if is_valid else None  # type: ignore[assignment]
        return is_valid, errors, result_obj

    @classmethod
    def validate_catalog(cls, catalog: Catalog) -> Tuple[bool, List[str]]:
        errors: List[str] = []

        if not catalog.uuid:
            errors.append("Catalog is missing required root 'uuid'.")
        else:
            try:
                uuid.UUID(str(catalog.uuid))
            except ValueError:
                errors.append(f"Invalid catalog UUID format: '{catalog.uuid}'")

        if not catalog.metadata:
            errors.append("Catalog is missing required 'metadata' section.")
        else:
            if not catalog.metadata.title or not str(catalog.metadata.title).strip():
                errors.append("Catalog metadata is missing 'title'.")
            if not catalog.metadata.version or not str(catalog.metadata.version).strip():
                errors.append("Catalog metadata is missing 'version'.")

        if not catalog.groups and not catalog.controls:
            errors.append("Catalog contains neither 'groups' nor top-level 'controls'.")

        trestle_modes = ["catalog", "duplicates", "refs"]
        for mode in trestle_modes:
            try:
                validator_inst = validator_factory.get(argparse.Namespace(mode=mode))
                if validator_inst and not validator_inst.model_is_valid(catalog, quiet=True):
                    errors.append(f"Trestle semantic validation failed for check '{mode}'.")
            except Exception as e:
                logger.debug(f"Trestle validator mode '{mode}' check warning: {e}")

        is_valid = len(errors) == 0
        return is_valid, errors
