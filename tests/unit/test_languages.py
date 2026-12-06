# SPDX-License-Identifier: GPL-3.0-or-later
"""Unit tests for TOML language pack loading and strict validation."""

from __future__ import annotations

from pathlib import Path

import pytest

from accent_hold.languages import (
    LanguagePackError,
    default_languages_dir,
    load_language_pack,
    load_language_pack_from_str,
)


def test_load_bundled_french_pack() -> None:
    """Bundled French pack loads with all expected lowercase and derived uppercase variants."""
    pack = load_language_pack(default_languages_dir() / "fr.toml")

    assert pack.code == "fr"
    assert pack.name == "Français"
    assert pack.variants_for("a") == ("à", "â", "æ")
    assert pack.variants_for("A") == ("À", "Â", "Æ")
    assert pack.variants_for("e") == ("é", "è", "ê", "ë")
    assert pack.variants_for("E") == ("É", "È", "Ê", "Ë")
    assert pack.variants_for("i") == ("î", "ï")
    assert pack.variants_for("I") == ("Î", "Ï")
    assert pack.variants_for("o") == ("ô", "œ")
    assert pack.variants_for("O") == ("Ô", "Œ")
    assert pack.variants_for("u") == ("ù", "û", "ü")
    assert pack.variants_for("U") == ("Ù", "Û", "Ü")
    assert pack.variants_for("c") == ("ç",)
    assert pack.variants_for("C") == ("Ç",)
    assert pack.variants_for("y") == ("ÿ",)
    assert pack.variants_for("Y") == ("Ÿ",)
    assert pack.variants_for("z") == ()
    assert len(pack.keys()) == 14


def test_sharp_s_without_override_is_rejected() -> None:
    """'ß'.upper() produces 'SS' (2 code points) and must fail without an explicit override."""
    toml_text = """
[meta]
code = "de"
name = "Deutsch"

[variants]
s = ["ß"]
"""
    with pytest.raises(LanguagePackError, match=r"uppercase_overrides"):
        load_language_pack_from_str(toml_text)


def test_sharp_s_with_override_succeeds() -> None:
    """Providing 'ß' = 'ẞ' in [uppercase_overrides] allows clean single-code-point uppercase."""
    toml_text = """
[meta]
code = "de"
name = "Deutsch"

[variants]
s = ["ß"]
a = ["ä"]

[uppercase_overrides]
"ß" = "ẞ"
"""
    pack = load_language_pack_from_str(toml_text)
    assert pack.code == "de"
    assert pack.variants_for("s") == ("ß",)
    assert pack.variants_for("S") == ("ẞ",)
    assert pack.variants_for("A") == ("Ä",)


def test_non_cased_symbol_key_is_allowed() -> None:
    """Symbols whose .upper() equals themselves do not collide with their own entry."""
    toml_text = """
[meta]
code = "fr"
name = "Français"

[variants]
"-" = ["\\u2013", "\\u2014"]
"""
    pack = load_language_pack_from_str(toml_text)
    assert pack.variants_for("-") == ("\u2013", "\u2014")


def test_load_missing_file_raises_language_pack_error(tmp_path: Path) -> None:
    """Attempting to load a missing path raises LanguagePackError."""
    with pytest.raises(LanguagePackError, match="unable to read"):
        load_language_pack(tmp_path / "missing.toml")


@pytest.mark.parametrize(
    ("toml_text", "expected_error"),
    [
        ("not = [valid toml", "invalid TOML syntax"),
        ("[variants]\ne = ['é']", r"\[meta\]"),
        ("[meta]\ncode = 'INVALID_CODE!'\nname = 'Bad'\n[variants]\ne = ['é']", "language code"),
        ("[meta]\ncode = 'fr'\nname = '   '\n[variants]\ne = ['é']", r"\[meta\]\.name"),
        ("[meta]\ncode = 'fr'\nname = 'Français'", r"\[variants\]"),
        ("[meta]\ncode = 'fr'\nname = 'Français'\n[variants]\nee = ['é']", "single character"),
        ("[meta]\ncode = 'fr'\nname = 'Français'\n[variants]\ne = []", "non-empty list"),
        (
            "[meta]\ncode = 'fr'\nname = 'Français'\n[variants]\n"
            "e = ['a', 'b', 'c', 'd', 'e', 'f', 'g', 'h', 'i', 'j']",
            "exceeding maximum of 9",
        ),
        (
            "[meta]\ncode = 'fr'\nname = 'Français'\n[variants]\ne = ['é', 'é']",
            "duplicate variant",
        ),
        (
            "[meta]\ncode = 'fr'\nname = 'Français'\n[variants]\ne = ['ee']",
            "single character",
        ),
        (
            "uppercase_overrides = 'bad'\n[meta]\ncode = 'fr'\nname = 'Français'\n"
            "[variants]\ne = ['é']",
            r"\[uppercase_overrides\] must be a table",
        ),
        (
            "[meta]\ncode = 'fr'\nname = 'Français'\n[variants]\ne = ['é']\n"
            "[uppercase_overrides]\n'ab' = 'A'",
            "single character",
        ),
        (
            "[meta]\ncode = 'fr'\nname = 'Français'\n[variants]\ne = ['é']\n"
            "[uppercase_overrides]\n'ß' = 'SS'",
            "single character",
        ),
        (
            "[meta]\ncode = 'fr'\nname = 'Français'\n[variants]\ne = ['é', 'É']",
            "contain duplicates",
        ),
        (
            "[meta]\ncode = 'fr'\nname = 'Français'\n[variants]\ne = ['é']\nE = ['É']",
            "conflicts with an explicit entry",
        ),
        (
            "[meta]\ncode = 'fr'\nname = 'Français'\n[variants]\na = ['à']\nb = ['é']\n"
            "[uppercase_overrides]\n'a' = 'X'\n'b' = 'X'",
            "duplicate uppercase key",
        ),
    ],
)
def test_invalid_language_packs_raise_clear_errors(toml_text: str, expected_error: str) -> None:
    """Every schema validation rule rejects invalid TOML packs with a clear error message."""
    with pytest.raises(LanguagePackError, match=expected_error):
        load_language_pack_from_str(toml_text)
