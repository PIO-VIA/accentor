# SPDX-License-Identifier: GPL-3.0-or-later
"""Pure, GTK-free language pack management service for the Accentor GUI."""

from __future__ import annotations

import json
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

from accentor.languages import (
    LanguagePackError,
    TomlLanguagePack,
    default_languages_dir,
    load_language_pack,
    load_language_pack_from_str,
    user_languages_dir,
)

_SAFE_CODE_RE = re.compile(r"^[a-z]{2,3}(?:-[A-Za-z0-9]{2,8})*$")


@dataclass(frozen=True, slots=True)
class LanguagePackSummary:
    """Immutable view model describing an installed or user language pack."""

    code: str
    name: str
    path: Path
    is_user_pack: bool
    overrides_builtin: bool
    lowercase_mapping: tuple[tuple[str, tuple[str, ...]], ...]
    preview: str


def _extract_primary_mapping(pack: TomlLanguagePack) -> tuple[tuple[str, tuple[str, ...]], ...]:
    """Return base-letter mappings without repeating auto-derived uppercase duplicates."""
    seen_lower: set[str] = set()
    entries: list[tuple[str, tuple[str, ...]]] = []
    all_keys = pack.keys()
    for key in all_keys:
        if key.isupper() and key.lower() in seen_lower:
            continue
        if key.islower():
            seen_lower.add(key)
        entries.append((key, pack.variants_for(key)))
    return tuple(entries)


def format_variant_preview(
    mapping: Sequence[tuple[str, Sequence[str]]],
    *,
    max_keys: int = 6,
) -> str:
    """Format a compact one-line summary such as ``a: à â æ · e: é è ê ë``."""
    parts = [f"{base}: {' '.join(variants)}" for base, variants in mapping[:max_keys]]
    if len(mapping) > max_keys:
        parts.append("…")
    return " · ".join(parts)


def list_language_summaries(
    *,
    bundled_dir: Path | None = None,
    user_dir: Path | None = None,
) -> list[LanguagePackSummary]:
    """List all valid bundled and user language packs with override metadata."""
    b_dir = bundled_dir if bundled_dir is not None else default_languages_dir()
    u_dir = user_dir if user_dir is not None else user_languages_dir()

    bundled_codes: set[str] = set()
    by_code: dict[str, tuple[Path, bool]] = {}

    if b_dir.is_dir():
        for toml_path in sorted(b_dir.glob("*.toml")):
            bundled_codes.add(toml_path.stem)
            by_code[toml_path.stem] = (toml_path, False)

    if u_dir.is_dir():
        for toml_path in sorted(u_dir.glob("*.toml")):
            by_code[toml_path.stem] = (toml_path, True)

    summaries: list[LanguagePackSummary] = []
    for stem, (path, is_user) in sorted(by_code.items()):
        try:
            pack = load_language_pack(path)
        except LanguagePackError:
            continue
        mapping = _extract_primary_mapping(pack)
        summaries.append(
            LanguagePackSummary(
                code=pack.code,
                name=pack.name,
                path=path,
                is_user_pack=is_user,
                overrides_builtin=is_user and stem in bundled_codes,
                lowercase_mapping=mapping,
                preview=format_variant_preview(mapping),
            )
        )
    return sorted(summaries, key=lambda item: (item.name.casefold(), item.code))


def parse_mapping_text(raw_text: str) -> dict[str, list[str]]:
    """Parse human-friendly mapping lines (e.g. ``e = é è ê ë`` or ``n: ñ``) into a dict."""
    mapping: dict[str, list[str]] = {}
    for line_no, raw_line in enumerate(raw_text.splitlines(), start=1):
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if "=" in line:
            left, right = line.split("=", 1)
        elif ":" in line:
            left, right = line.split(":", 1)
        else:
            parts = line.split()
            if len(parts) < 2:
                msg = f"Line {line_no}: expected 'key = v1 v2 ...' format"
                raise LanguagePackError(msg)
            left, right = parts[0], " ".join(parts[1:])

        key = left.strip()
        variants = [tok for tok in re.split(r"[\s,]+", right.strip()) if tok]
        if not key or not variants:
            msg = f"Line {line_no}: key and at least one variant are required"
            raise LanguagePackError(msg)
        if key in mapping:
            msg = f"Line {line_no}: duplicate base key {key!r}"
            raise LanguagePackError(msg)
        mapping[key] = variants

    if not mapping:
        msg = "At least one key mapping is required (for example: e = é è ê ë)"
        raise LanguagePackError(msg)
    return mapping


def serialize_language_pack_toml(
    *,
    code: str,
    name: str,
    variants: Mapping[str, Sequence[str]],
    uppercase_overrides: Mapping[str, str] | None = None,
) -> str:
    """Serialize a language pack definition into canonical TOML."""
    lines = [
        "# SPDX-License-Identifier: GPL-3.0-or-later",
        "",
        "[meta]",
        f"code = {json.dumps(code, ensure_ascii=False)}",
        f"name = {json.dumps(name, ensure_ascii=False)}",
        "",
        "[variants]",
    ]
    for base_key, items in variants.items():
        quoted_key = json.dumps(base_key, ensure_ascii=False)
        quoted_items = ", ".join(json.dumps(v, ensure_ascii=False) for v in items)
        lines.append(f"{quoted_key} = [{quoted_items}]")

    lines.extend(["", "[uppercase_overrides]"])
    if uppercase_overrides:
        for low, up in uppercase_overrides.items():
            lines.append(
                f"{json.dumps(low, ensure_ascii=False)} = {json.dumps(up, ensure_ascii=False)}"
            )
    lines.append("")
    return "\n".join(lines)


def create_user_language_pack(
    *,
    code: str,
    name: str,
    mapping_text: str,
    uppercase_overrides: Mapping[str, str] | None = None,
    user_dir: Path | None = None,
) -> tuple[TomlLanguagePack, Path]:
    """Validate and save a newly created custom language pack into the user config directory."""
    clean_code = code.strip()
    clean_name = name.strip()
    variants = parse_mapping_text(mapping_text)
    toml_text = serialize_language_pack_toml(
        code=clean_code,
        name=clean_name,
        variants=variants,
        uppercase_overrides=uppercase_overrides,
    )
    # Validate strictly BEFORE writing to disk.
    pack = load_language_pack_from_str(toml_text, source=f"{clean_code}.toml")

    dest_dir = user_dir if user_dir is not None else user_languages_dir()
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest_path = dest_dir / f"{pack.code}.toml"
    dest_path.write_text(toml_text, encoding="utf-8")
    return pack, dest_path


def import_user_language_pack(
    source_path: Path,
    *,
    user_dir: Path | None = None,
) -> tuple[TomlLanguagePack, Path]:
    """Validate an external ``.toml`` language pack and copy it into the user config directory."""
    pack = load_language_pack(source_path)
    content = source_path.read_text(encoding="utf-8")

    dest_dir = user_dir if user_dir is not None else user_languages_dir()
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest_path = dest_dir / f"{pack.code}.toml"
    dest_path.write_text(content, encoding="utf-8")
    return pack, dest_path


def delete_user_language_pack(code: str, *, user_dir: Path | None = None) -> bool:
    """Delete a user custom language pack by code (never touches bundled system packs)."""
    clean_code = code.strip()
    if not _SAFE_CODE_RE.match(clean_code):
        msg = f"Invalid language code: {code!r}"
        raise LanguagePackError(msg)

    dest_dir = user_dir if user_dir is not None else user_languages_dir()
    target = dest_dir / f"{clean_code}.toml"
    if not target.is_file():
        return False
    target.unlink()
    return True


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
