# Accentor — Document de référence du projet

> **Nom du projet** : **Accentor** (paquet `accentor`, identifiant `io.github.pio_via.Accentor`)
> **Auteur** : PIO
> **Version du document** : `0.2.0` — 6 décembre 2026
> **Statut** : `v0.2.0` fonctionnelle — noyau pur, 5 langues intégrées + packs utilisateur, moteur IBus avec repli natif, extension GNOME Shell 50, gestionnaire de langues GTK4/libadwaita, packaging `.deb` / `.tar.gz` / `.zip` et CI/Release GitHub opérationnels

Ce document présente la vision, l'architecture réelle, les spécifications vérifiées, les mesures de performance, l'installation, la qualité et les évolutions futures d'**Accentor**. Toutes les décisions d'architecture sont archivées individuellement dans [`docs/decisions/`](decisions/README.md) (ADRs 0001 à 0023).

---

## 1. Vision et problème

Sur un clavier QWERTY (ou tout clavier sans accès direct à tous les diacritiques), saisir des caractères accentués (`é è ê à ç ñ ß …`) est fastidieux. **Accentor** reproduit sous **Linux / GNOME / Wayland** le mécanisme macOS : **maintenir une touche** affiche une bulle de variantes numérotées (`1..9`) près du curseur de texte, sans jamais ralentir la frappe normale.

Objectifs réalisés en `v0.2.0` :

- Comportement « maintenir pour accentuer » fidèle et sans perte de frappe (appui court, chevauchement en frappe rapide, raccourcis `Ctrl`/`Alt`/`Super` intacts).
- Popup moderne ancré au curseur sous GNOME 50 / Wayland (thème clair/sombre, retournement près des bords, multi-écrans, HiDPI, animations désactivables) avec **repli automatique** sur `IBus.LookupTable`.
- Extensibilité ouverte/fermée : 5 langues intégrées (`fr`, `es`, `de`, `it`, `pt`) définies uniquement en TOML, packs utilisateur dans `~/.config/accentor/languages/`, et interface graphique GTK4/libadwaita pour gérer/créer/importer les langues à chaud.
- Empreinte mesurée légère (`17,0 Mo Pss`, `0,44 ms` p99 en direct) et respect strict de la vie privée (zéro journalisation des frappes, zéro réseau).
- Distribution grand public prête à l'emploi (`.deb` tout-en-un, archive universelle `.tar.gz` avec `install.sh`, bundle `.zip` pour `extensions.gnome.org`, publication GitHub Releases automatisée).

---

## 2. Environnement de référence (vérifié)

| Élément | Valeur mesurée |
|---|---|
| Distribution | Ubuntu 26.04 LTS (`resolute`) |
| Bureau / session | GNOME (`ubuntu:GNOME`), **Wayland** |
| GNOME Shell | **50.1** (`libshell-18`, GJS `1.88.0`) |
| IBus | **1.5.34-rc2** (`gir1.2-ibus-1.0 1.5.34~rc2-1`) |
| Python système | **3.14.4** (`python3-gi 3.56.2`, `Gtk 4.22.2`, `Adw 1.9.0`) |
| Mémoire du moteur en direct | **`Pss` = 17,0 Mo** (`17 437 kB`), `Rss` = 33,7 Mo |
| Latence du moteur en direct (`p99`, 735 événements réels) | **`0,44 ms`** (`436,1 µs`) |

Dépendances système (vérifiées sur Ubuntu 26.04) :

```bash
sudo apt install ibus python3-gi gir1.2-ibus-1.0 gjs libglib2.0-bin gir1.2-gtk-4.0 gir1.2-adw-1
```

---

## 3. Décisions d'architecture (ADRs)

Toutes les décisions structurantes sont actées dans [`docs/decisions/README.md`](decisions/README.md) :

| ADRs | Synthèse |
|---|---|
| [0001](decisions/0001-target-linux-first.md) – [0004](decisions/0004-gnome-shell-extension-popup.md), [0015](decisions/0015-rejected-approaches.md) | Cible Linux / GNOME Wayland ; moteur **IBus** (pas d'`evdev`/`uinput`, pas de Flatpak) ; popup en **extension GNOME Shell** (Mutter ne supporte pas `layer-shell`). |
| [0005](decisions/0005-portable-pure-core.md), [0007](decisions/0007-timer-in-adapter.md), [0019](decisions/0019-typed-immutable-core-actions.md) | Noyau pur Python sans dépendance (`HoldCore`), timer dans l'adaptateur (`GLib.timeout_add`), actions immuables typées (`Preedit`, `Commit`, `Show`, `Select`, `Hide`). |
| [0006](decisions/0006-python-first-with-budgets.md), [0021](decisions/0021-keep-python-engine-phase-3.md) | Budgets confirmés (`< 50 Mo Pss`, `< 1 ms p99`) respectés avec marge en Python (`17,0 Mo`, `0,44 ms`) → maintien de Python. |
| [0008](decisions/0008-engine-as-source-of-truth.md) – [0010](decisions/0010-session-dbus-ipc.md), [0022](decisions/0022-gnome-shell-50-popup-protocol.md) | Le moteur est l'unique source de vérité ; D-Bus asynchrone (`io.github.pio_via.Accentor.Popup`, XML partagé versionné `InterfaceVersion = 1`) ; repli automatique sur `NativePresenter` (`IBus.LookupTable`) ; classes St CSS `.accentor-dark`/`.accentor-light` (St ne supporte pas `var(--*)`). |
| [0011](decisions/0011-gsettings-configuration.md) – [0014](decisions/0014-gpl-3-or-later-license.md), [0020](decisions/0020-private-log-and-ibus-install.md) | GSettings (`io.github.pio_via.Accentor`) avec rechargement à chaud ; raccourcis `Ctrl`/`Alt`/`Super` jamais interceptés ; zéro journalisation des frappes (log `0600` dans `~/.local/state/accentor/engine.log`) ; licence **`GPL-3.0-or-later`**. |
| [0016](decisions/0016-src-package-layout.md), [0017](decisions/0017-build-backend-hatchling.md), [0023](decisions/0023-rename-to-accentor.md) | Layout Python `src/accentor/`, build backend `hatchling`, identité définitive **Accentor**. |

---

## 4. Architecture et dépôt

Voir [`docs/architecture.md`](architecture.md) pour les diagrammes complets.

```text
accentor/
├── pyproject.toml               # PEP 621 (hatchling), ruff, mypy --strict, pytest, coverage
├── Makefile                     # venv, format, lint, lint-js, typecheck, test, test-js, cov, check, dist, install, uninstall
├── install.sh  uninstall.sh     # Installeur/désinstalleur autonome multi-distributions (sans pip/venv/git)
├── package.json  eslint.config.mjs
├── src/accentor/
│   ├── constants.py             # Identifiants, noms D-Bus, seuils, jetons canoniques
│   ├── cli.py                   # CLI utilisateur accentor-setup (status, enable, disable)
│   ├── core/                    # Noyau pur : hold.py, actions.py, config.py, protocols.py
│   ├── languages/               # Chargeur TOML, validation stricte (piège ß), découverte utilisateur
│   ├── ranking/                 # Ranker (StaticRanker, extensible)
│   ├── engine/                  # keymap, logging_utils, controller (fail-open), native_presenter,
│   │                            # dbus_presenter, dbus_bridge, settings, ibus_engine, main
│   └── ui/                      # language_manager.py (pur) + app.py (GUI GTK4/libadwaita)
├── data/
│   ├── languages/               # fr.toml, es.toml, de.toml, it.toml, pt.toml
│   ├── dbus/                    # io.github.pio_via.Accentor.Popup.xml (partagé Python ↔ GJS)
│   ├── ibus/                    # accentor.xml.in (avec <setup> ibus-setup-accentor)
│   ├── schemas/                 # io.github.pio_via.Accentor.gschema.xml
│   └── desktop/                 # io.github.pio_via.Accentor.desktop.in
├── extension/                   # Extension GNOME Shell 50 (GJS ES modules + St CSS + prefs.js)
├── scripts/                     # measure.py, install.py, uninstall.py, build_packages.py, extract_release_notes.py
├── tests/                       # unit/ (noyau, langues, CLI, UI), property/ (Hypothesis), engine/, extension/ (Node.js)
└── docs/                        # PROJECT.md, architecture.md, performance.md, manual-testing.md, decisions/
```

---

## 5. Spécification du comportement (`HoldCore`)

États : `IDLE`, `PENDING`, `POPUP` (dérivés des invariants internes de `HoldCore`, rendant tout état incohérent impossible à représenter).

| État | Événement | Actions émises | Nouvel état | `handled` |
|---|---|---|---|---|
| IDLE | appui d'une lettre à variantes | `Preedit(lettre)` | PENDING | `True` |
| IDLE | appui d'une autre touche / raccourci | — | IDLE | `False` |
| PENDING | appui de la même touche (auto-répétition) | — | PENDING | `True` |
| PENDING | relâchement de la lettre | `Commit(lettre)` | IDLE | `True` |
| PENDING | `timeout()` | `Show(variantes, 0)` | POPUP | — |
| PENDING | appui d'une autre touche (chevauchement) | `Commit(lettre)` puis traitement de la nouvelle touche | selon | celui de la nouvelle touche |
| POPUP | appui de la même touche (répétition) | — | POPUP | `True` |
| POPUP | relâchement de la lettre de base | — (popup reste ouvert) | POPUP | `True` |
| POPUP | chiffre ASCII `1..n` | `Hide()`, `Commit(variante)` | IDLE | `True` |
| POPUP | `Return` ou clic souris `pick(index)` | `Hide()`, `Commit(variante)` | IDLE | `True` |
| POPUP | `Left` / `Right` | `Select(index)` cyclique | POPUP | `True` |
| POPUP | `Escape` | `Hide()`, `Commit(base)` | IDLE | `True` |
| POPUP | autre touche (dont chiffre hors plage) | `Hide()`, `Commit(base)` puis traitement | selon | celui de la nouvelle touche |
| tout | `abort()` (focus out / reset / disable / erreur) | `Preedit("")` ou `Hide(), Preedit("")` | IDLE | — |
| tout | `reconfigure(provider, config)` | `abort()` puis mise à jour à chaud | IDLE | — |

Cas limites traités et testés :
- **Relâchement de `Shift` avant la lettre** (`Shift+e` puis relâchement de `Shift` avant `e`) : `EngineController` normalise le relâchement et l'auto-répétition via le `keycode` matériel actif.
- **Piège Unicode `ß`** : `str.upper()` renvoyant `'SS'` (2 points de code), le chargeur TOML rejette le pack sauf surcharge explicite dans `[uppercase_overrides]` (comme `"ß" = "ẞ"` dans `data/languages/de.toml`).
- **Fail-open** : toute exception interne dans `EngineController` annule le timer, réinitialise `HoldCore`, masque preedit/popup, journalise uniquement `type(exc).__name__` (jamais `str(exc)` ni aucune frappe) et retourne `False`.

---

## 6. Budgets et mesures réelles

Mesures complètes et reproductibles dans [`docs/performance.md`](performance.md) (`scripts/measure.py --live`) :

| Métrique | Mesure réelle | Budget | Statut |
|---|---|---|---|
| Mémoire du moteur en direct (`Pss`) | **`17,0 Mo`** (`17 437 kB`) | `< 50,0 Mo` | **Validé** (~2,9× de marge) |
| Latence `HoldCore` seul (`p99`, 110 000 év.) | **`2,9 µs`** | `< 1000 µs` | **Validé** |
| Latence moteur en direct (`p99`, 735 vrais év.) | **`436,1 µs` (`0,44 ms`)** | `< 1000 µs` (`< 1 ms`) | **Validé** (~2,3× de marge) |
| Latence touches normales (`handled=False`, `p99`) | **`169,1 µs` (`0,17 ms`)** | `< 1000 µs` | **Validé** |
| Démarrage à froid (médiane 5 runs) | **`196,7 ms`** | — | **Validé** |
| Récupérations `fail_open` en session réelle | **`0`** | `0` | **Validé** |

---

## 7. Qualité et vérifications

- **Qualité statique** : `ruff` (lint + formatage), `mypy --strict` sur Python, `eslint` sur GJS, `sh -n` sur `install.sh`/`uninstall.sh`, `glib-compile-schemas --strict` sur le schéma GSettings.
- **Tests automatisés (`make check`)** : **106 tests Python** (`pytest --cov=accentor`, dont 6 tests de propriétés `hypothesis` prouvant les invariants du noyau et le test de non-fuite de vie privée `tests/engine/test_privacy.py`) + **7 tests Node.js** sur la géométrie du popup (`tests/extension/positioning.test.mjs`).
- **Tests d'intégration exécutés** :
  - Aller-retour D-Bus réel Python ↔ GJS (`Show`, `Select`, `VariantClicked`, `Hide`, perte de nom → repli `NativePresenter`) sous `dbus-run-session`.
  - Chargement live de `GSettingsMonitor` sur schéma compilé et instanciation live de `AccentorEngine` (`IBus 1.5.34`) et `AccentorPreferencesApp` (`Gtk 4.22.2` / `Adw 1.9.0`).
  - Validation manuelle du moteur IBus dans un éditeur GTK réel sous Ubuntu 26.04 / GNOME 50.1 Wayland.
- **Checklist multi-applications** : suivie dans [`docs/manual-testing.md`](manual-testing.md) (Firefox, Electron, terminal, recherche GNOME Shell).

---

## 8. Distribution et installation

Les artefacts de release sont générés par `make dist` (`scripts/build_packages.py`) et publiés automatiquement sur GitHub Releases à chaque tag `v*` (`.github/workflows/release.yml`, avec notes extraites de `CHANGELOG.md`) :

- **Ubuntu / Debian** : paquet tout-en-un `accentor_<version>_all.deb` (moteur IBus + extension GNOME Shell 50 + gestionnaire de langues GTK4/Adw + `.desktop` + `accentor-setup` + `ibus-setup-accentor`).
- **Toutes distributions Linux / GNOME** : archive autonome `accentor-<version>-linux.tar.gz` avec `install.sh` / `uninstall.sh`.
- **extensions.gnome.org** : bundle `accentor@pio-via.github.io-<version>.shell-extension.zip`.
- **Intégrité** : manifeste `SHA256SUMS.txt`.

Voir [`README.md`](../README.md) pour le guide complet (installation 100 % graphique ou en 2 commandes, et procédure de secours).

---

## 9. Feuille de route (évolutions post-`0.2.0`)

| Version | Évolutions prévues |
|---|---|
| **`v1.0`** | Classement par fréquences de la langue + historique local (SQLite, vie privée stricte), liste d'exclusions par application (terminaux, jeux), localisation complète (`gettext`), support de versions supplémentaires de GNOME Shell, soumission officielle sur `extensions.gnome.org`. |
| **`v2.0`** | Classement contextuel d'après le préfixe du mot en cours (dictionnaires locaux / n-grammes légers via `Ranker` et `RankContext.preceding_text`), adaptateur fcitx5 pour KDE Plasma réutilisant `HoldCore`. |
