---
name: Language pack request
about: Propose or contribute a new language pack TOML file
title: "feat(languages): add <language>"
labels: language-pack
---

## Language Details

- ISO language code:
- Native language name:

## Proposed Variant Mapping

```toml
[meta]
code = ""
name = ""

[variants]
# a = ["..."]

[uppercase_overrides]
# Required if str.upper() yields more than one code point
```

## Notes

- Maximum 9 variants per key.
- Verify uppercase derivations produce single characters (or include `[uppercase_overrides]`).
