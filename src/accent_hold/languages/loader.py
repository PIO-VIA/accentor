# SPDX-License-Identifier: GPL-3.0-or-later
"""TOML language pack loader and strict validator."""

from __future__ import annotations

import re
import tomllib
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from accent_hold.constants import MAX_VARIANTS_PER_KEY

# BCP-47 style language tag (e.g. "fr", "en-US", "pt-BR", "sr-Cyrl").
_LANG_CODE_RE = re.compile(r"^[a-z]{2,3}(?:-[A-Za-z0-9]{2,8})*$")


class LanguagePackError(ValueError):
    """Raised when a language pack TOML file is malformed or violates schema invariants."""


class TomlLanguagePack:
    """Immutable language provider backed by a validated TOML language pack."""

    __slots__ = ("_code", "_name", "_variants")

    def __init__(
        self,
        code: str,
        name: str,
        variants: Mapping[str, tuple[str, ...]],
    ) -> None:
        self._code = code
        self._name = name
        # Copy into a private dict so callers cannot mutate internal state.
        self._variants: dict[str, tuple[str, ...]] = dict(variants)

    @property
    def code(self) -> str:
        """Language code (e.g. ``'fr'``)."""
        return self._code

    @property
    def name(self) -> str:
        """Human-readable native language name (e.g. ``'Français'``)."""
        return self._name

    def variants_for(self, ch: str) -> tuple[str, ...]:
        """Return ordered variants for ``ch``, or an empty tuple if ``ch`` has none."""
        return self._variants.get(ch, ())

    def keys(self) -> tuple[str, ...]:
        """Return all base characters (lowercase and derived uppercase) supported by this pack."""
        return tuple(self._variants.keys())


def _derive_uppercase(ch: str, overrides: Mapping[str, str], source: str) -> str:
    """Derive a single-code-point uppercase character, enforcing explicit overrides when needed."""
    upper = overrides.get(ch, ch.upper())
    if len(upper) != 1:
        msg = (
            f"{source}: uppercase derivation for {ch!r} produced {upper!r} "
            f"({len(upper)} code points); provide a single-character mapping in "
            "[uppercase_overrides]"
        )
        raise LanguagePackError(msg)
    return upper


def _parse_meta(raw: Mapping[str, Any], source: str) -> tuple[str, str]:
    meta = raw.get("meta")
    if not isinstance(meta, dict):
        msg = f"{source}: missing or invalid [meta] table"
        raise LanguagePackError(msg)

    code = meta.get("code")
    if not isinstance(code, str) or not _LANG_CODE_RE.match(code):
        msg = f"{source}: [meta].code must be a valid language code (e.g. 'fr'), got {code!r}"
        raise LanguagePackError(msg)

    name = meta.get("name")
    if not isinstance(name, str) or not name.strip():
        msg = f"{source}: [meta].name must be a non-empty string"
        raise LanguagePackError(msg)

    return code, name.strip()


def _parse_uppercase_overrides(raw: Mapping[str, Any], source: str) -> dict[str, str]:
    overrides_raw = raw.get("uppercase_overrides", {})
    if not isinstance(overrides_raw, dict):
        msg = f"{source}: [uppercase_overrides] must be a table"
        raise LanguagePackError(msg)

    overrides: dict[str, str] = {}
    for key, val in overrides_raw.items():
        if not isinstance(key, str) or len(key) != 1:
            msg = f"{source}: [uppercase_overrides] key {key!r} must be a single character"
            raise LanguagePackError(msg)
        if not isinstance(val, str) or len(val) != 1:
            msg = (
                f"{source}: [uppercase_overrides] value for {key!r} must be a single character, "
                f"got {val!r}"
            )
            raise LanguagePackError(msg)
        overrides[key] = val
    return overrides


def _parse_variants(
    raw: Mapping[str, Any],
    overrides: Mapping[str, str],
    source: str,
) -> dict[str, tuple[str, ...]]:
    variants_raw = raw.get("variants")
    if not isinstance(variants_raw, dict) or not variants_raw:
        msg = f"{source}: missing or empty [variants] table"
        raise LanguagePackError(msg)

    resolved: dict[str, tuple[str, ...]] = {}
    pending_upper: dict[str, tuple[str, ...]] = {}

    for base_key, raw_list in variants_raw.items():
        if not isinstance(base_key, str) or len(base_key) != 1:
            msg = f"{source}: variant key {base_key!r} must be a single character"
            raise LanguagePackError(msg)

        if not isinstance(raw_list, list) or not raw_list:
            msg = f"{source}: variants for {base_key!r} must be a non-empty list"
            raise LanguagePackError(msg)

        if len(raw_list) > MAX_VARIANTS_PER_KEY:
            msg = (
                f"{source}: key {base_key!r} has {len(raw_list)} variants, "
                f"exceeding maximum of {MAX_VARIANTS_PER_KEY}"
            )
            raise LanguagePackError(msg)

        validated: list[str] = []
        seen: set[str] = set()
        for item in raw_list:
            if not isinstance(item, str) or len(item) != 1:
                msg = f"{source}: variant {item!r} for key {base_key!r} must be a single character"
                raise LanguagePackError(msg)
            if item in seen:
                msg = f"{source}: duplicate variant {item!r} for key {base_key!r}"
                raise LanguagePackError(msg)
            seen.add(item)
            validated.append(item)

        resolved[base_key] = tuple(validated)

        # Always validate uppercase derivation, even if base_key itself is non-cased,
        # so multi-code-point traps like 'ß' are caught immediately on load.
        upper_base = _derive_uppercase(base_key, overrides, source)
        upper_variants = tuple(_derive_uppercase(v, overrides, source) for v in validated)

        if upper_base != base_key:
            if len(set(upper_variants)) != len(upper_variants):
                msg = (
                    f"{source}: derived uppercase variants for {base_key!r} ({upper_base!r}) "
                    "contain duplicates"
                )
                raise LanguagePackError(msg)
            if upper_base in pending_upper:
                msg = f"{source}: duplicate uppercase key {upper_base!r} derived from {base_key!r}"
                raise LanguagePackError(msg)
            pending_upper[upper_base] = upper_variants

    for upper_base, upper_variants in pending_upper.items():
        if upper_base in resolved:
            msg = (
                f"{source}: derived uppercase key {upper_base!r} conflicts with an explicit "
                "entry in [variants]"
            )
            raise LanguagePackError(msg)
        resolved[upper_base] = upper_variants

    return resolved


def load_language_pack_from_str(content: str, *, source: str = "<memory>") -> TomlLanguagePack:
    """Parse and strictly validate a language pack from a TOML string."""
    try:
        raw = tomllib.loads(content)
    except tomllib.TOMLDecodeError as exc:
        msg = f"{source}: invalid TOML syntax: {exc}"
        raise LanguagePackError(msg) from exc

    code, name = _parse_meta(raw, source)
    overrides = _parse_uppercase_overrides(raw, source)
    variants = _parse_variants(raw, overrides, source)
    return TomlLanguagePack(code=code, name=name, variants=variants)


def load_language_pack(path: Path) -> TomlLanguagePack:
    """Load and validate a language pack from a TOML file on disk."""
    try:
        content = path.read_text(encoding="utf-8")
    except OSError as exc:
        msg = f"{path}: unable to read language pack: {exc}"
        raise LanguagePackError(msg) from exc
    return load_language_pack_from_str(content, source=str(path))


def default_languages_dir() -> Path:
    """Return the repository/bundled ``data/languages`` directory when running from source."""
    # src/accent_hold/languages/loader.py -> repo root is 3 parents up from accent_hold.
    return Path(__file__).resolve().parents[3] / "data" / "languages"


__all__ = [
    "LanguagePackError",
    "TomlLanguagePack",
    "default_languages_dir",
    "load_language_pack",
    "load_language_pack_from_str",
]
