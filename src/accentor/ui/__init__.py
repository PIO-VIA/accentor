# SPDX-License-Identifier: GPL-3.0-or-later
"""Graphical Language Manager & Preferences UI for Accentor (GTK4 + libadwaita).

GTK/Adwaita widgets live in ``accentor.ui.app`` so importing this package remains
safe in headless CI environments without ``python3-gi``.
"""

from __future__ import annotations

from accentor.ui.language_manager import (
    LanguagePackSummary,
    create_user_language_pack,
    delete_user_language_pack,
    format_variant_preview,
    import_user_language_pack,
    list_language_summaries,
    parse_mapping_text,
    serialize_language_pack_toml,
)

__all__ = [
    "LanguagePackSummary",
    "create_user_language_pack",
    "delete_user_language_pack",
    "format_variant_preview",
    "import_user_language_pack",
    "list_language_summaries",
    "parse_mapping_text",
    "serialize_language_pack_toml",
]
