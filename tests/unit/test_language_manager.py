# SPDX-License-Identifier: GPL-3.0-or-later
"""Unit tests for the pure language manager service and bundled de/it/pt packs."""

from __future__ import annotations

from pathlib import Path

import pytest

from accentor.languages import LanguagePackError, default_languages_dir
from accentor.ui import (
    create_user_language_pack,
    delete_user_language_pack,
    import_user_language_pack,
    list_language_summaries,
    parse_mapping_text,
)


def test_list_language_summaries_includes_all_five_bundled_packs(tmp_path: Path) -> None:
    """All five bundled packs (de, es, fr, it, pt) load with clean previews."""
    summaries = list_language_summaries(bundled_dir=default_languages_dir(), user_dir=tmp_path)
    by_code = {s.code: s for s in summaries}

    assert {"de", "es", "fr", "it", "pt"} <= set(by_code)
    assert by_code["de"].name == "Deutsch"
    assert ("s", ("ß",)) in by_code["de"].lowercase_mapping
    assert by_code["it"].name == "Italiano"
    assert by_code["pt"].name == "Português"
    assert all(not s.is_user_pack for s in summaries)
    assert "e: é è ê ë" in by_code["fr"].preview


def test_create_override_import_and_delete_user_language_packs(tmp_path: Path) -> None:
    """Creating, overriding, importing, and deleting user packs works atomically."""
    user_dir = tmp_path / "user_langs"
    external_dir = tmp_path / "external"
    external_dir.mkdir()

    # 1. Create a brand-new Polish pack via human-friendly lines.
    pack, saved_path = create_user_language_pack(
        code="pl",
        name="Polski",
        mapping_text="# Polish diacritics\na = ą\ne: ę\nl ł\n",
        user_dir=user_dir,
    )
    assert pack.code == "pl"
    assert pack.variants_for("A") == ("Ą",)
    assert saved_path == user_dir / "pl.toml"

    # 2. Override bundled French pack in user_dir.
    create_user_language_pack(
        code="fr",
        name="Français Perso",
        mapping_text="e = è é\n",
        user_dir=user_dir,
    )

    summaries = {
        s.code: s
        for s in list_language_summaries(bundled_dir=default_languages_dir(), user_dir=user_dir)
    }
    assert summaries["pl"].is_user_pack is True
    assert summaries["pl"].overrides_builtin is False
    assert summaries["fr"].is_user_pack is True
    assert summaries["fr"].overrides_builtin is True

    # 3. Import a valid external TOML pack.
    src_toml = external_dir / "sv.toml"
    src_toml.write_text(
        '[meta]\ncode = "sv"\nname = "Svenska"\n[variants]\na = ["å", "ä"]\no = ["ö"]\n',
        encoding="utf-8",
    )
    imported, imported_path = import_user_language_pack(src_toml, user_dir=user_dir)
    assert imported.code == "sv"
    assert imported_path == user_dir / "sv.toml"

    # 4. Delete user pack cleanly (and deleting non-existent returns False).
    assert delete_user_language_pack("pl", user_dir=user_dir) is True
    assert delete_user_language_pack("pl", user_dir=user_dir) is False
    assert not (user_dir / "pl.toml").exists()


def test_create_and_import_reject_invalid_packs_without_writing(tmp_path: Path) -> None:
    """Invalid custom packs (e.g. 'ß' without override, bad syntax) fail without writing files."""
    user_dir = tmp_path / "user_langs"

    with pytest.raises(LanguagePackError, match="uppercase_overrides"):
        create_user_language_pack(
            code="de",
            name="Broken German",
            mapping_text="s = ß\n",
            user_dir=user_dir,
        )
    assert not user_dir.exists()

    with pytest.raises(LanguagePackError, match="expected 'key = v1 v2"):
        parse_mapping_text("broken_single_token\n")

    with pytest.raises(LanguagePackError, match="At least one key mapping"):
        parse_mapping_text("# only comments\n\n")

    with pytest.raises(LanguagePackError, match="duplicate base key"):
        parse_mapping_text("e = é\ne = è\n")

    with pytest.raises(LanguagePackError, match="Invalid language code"):
        delete_user_language_pack("../etc/passwd", user_dir=user_dir)
