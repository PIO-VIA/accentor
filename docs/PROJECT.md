# Accentor — Document de référence du projet

> **Nom définitif** : **Accentor** (initialement développé sous le nom de travail `accent-hold`, voir [ADR 0023](decisions/0023-rename-to-accentor.md))
> **Auteur** : PIO
> **Version du document** : 0.1 — 5 décembre 2026
> **Statut du projet** : conception terminée, noyau écrit, adaptateur IBus en premier jet (non testé), extension GNOME non commencée

Ce document décrit le projet, **toutes les décisions prises jusqu'ici avec leur justification**, les spécifications de comportement, l'architecture, la stack, l'état d'avancement, les risques et la suite. Chaque point est marqué selon son niveau de certitude :

- ✅ **Décidé** : choix arrêté.
- 🧪 **À valider** : hypothèse raisonnable, à confirmer par un test ou une vérification.
- ❓ **Ouvert** : question non tranchée.

---

## Table des matières

1. [Vision et problème](#1-vision-et-problème)
2. [Objectifs et non-objectifs](#2-objectifs-et-non-objectifs)
3. [Environnement de référence](#3-environnement-de-référence)
4. [Journal des décisions](#4-journal-des-décisions)
5. [Architecture](#5-architecture)
6. [Spécification du comportement](#6-spécification-du-comportement)
7. [Interfaces entre composants](#7-interfaces-entre-composants)
8. [Stack technique](#8-stack-technique)
9. [Structure du dépôt](#9-structure-du-dépôt)
10. [Exigences non fonctionnelles et budgets](#10-exigences-non-fonctionnelles-et-budgets)
11. [Périmètre fonctionnel par version](#11-périmètre-fonctionnel-par-version)
12. [État d'avancement](#12-état-davancement)
13. [Installation et tests du prototype](#13-installation-et-tests-du-prototype)
14. [Feuille de route](#14-feuille-de-route)
15. [Risques et hypothèses à valider](#15-risques-et-hypothèses-à-valider)
16. [Tests et qualité](#16-tests-et-qualité)
17. [Packaging, distribution, licence](#17-packaging-distribution-licence)
18. [Questions ouvertes](#18-questions-ouvertes)
19. [Glossaire](#19-glossaire)

---

## 1. Vision et problème

### Constat de départ

Sur un clavier **QWERTY**, saisir les caractères accentués du français (é è ê à ç ù û ô œ…) est pénible. Sur macOS, une solution élégante existe : **on maintient une touche** (par exemple `e`), un popup apparaît avec les variantes (é è ê ë), et l'on choisit en appuyant sur un chiffre.

Sous Linux, **Typing Booster** propose un mécanisme voisin, mais :

- l'interface est peu soignée (pas assez esthétique) ;
- les propositions ne sont pas vraiment affinées (le classement des variantes est approximatif).

### Vision

Réaliser une **version nettement meilleure** de ce mécanisme sur Linux :

- une **interface moderne** (popup stylé, animations, thèmes) ;
- un **classement intelligent** des variantes (langue, contexte, historique) ;
- un **fonctionnement fiable**, sans latence perceptible ni bug de frappe ;
- un **projet open source** utilisable par le plus grand nombre.

---

## 2. Objectifs et non-objectifs

### Objectifs

| # | Objectif |
|---|---|
| O1 | Reproduire le comportement « maintenir pour accentuer » de macOS sous GNOME/Wayland |
| O2 | Afficher un popup **collé au curseur de texte**, entièrement stylable |
| O3 | Ne jamais dégrader la frappe normale (rapide, chevauchements de touches, raccourcis) |
| O4 | Classer les variantes de façon intelligente (v2) |
| O5 | Rester léger en mémoire et imperceptible en latence |
| O6 | Publier le projet en open source |

### Non-objectifs (pour l'instant)

- Windows et macOS (seule la cible Linux est prioritaire).
- Environnements autres que GNOME (KDE, Sway…) : possibles plus tard grâce au noyau portable.
- Prédiction de texte complète ou correction orthographique (hors périmètre).
- Services cloud : tout reste **local**.

---

## 3. Environnement de référence

Machine de développement de PIO, relevée par commandes :

| Élément | Valeur relevée |
|---|---|
| Distribution | Ubuntu 26.04 LTS |
| Bureau | GNOME (`XDG_CURRENT_DESKTOP=ubuntu:GNOME`) |
| Session | **Wayland** (`XDG_SESSION_TYPE=wayland`) |
| GNOME Shell | **50.1** |
| IBus | **1.5.34-rc2** |
| Python | **3.14.4** (`python3-gi` 3.56.2) |
| Mémoire de base d'un processus Python important `IBus` | `VmRSS` = **30 348 kB** (≈ 29,6 Mo), **`Pss` = 14 907 kB** (≈ 14,6 Mo) |

Implications directes :

- `metadata.json` de l'extension doit viser la version **`"50"`** de GNOME Shell.
- 🧪 La session **X11 n'est plus disponible par défaut** sur cette version : la voie X11 est donc fermée, et de toute façon sans avenir (voir D4).

---

## 4. Journal des décisions

Format de chaque entrée : **contexte → options → décision → conséquences**.

### D1 — Cible : Linux d'abord ✅

- **Options** : Linux seul, ou aussi Windows/macOS.
- **Décision** : Linux en priorité. Sur Windows, l'approche serait très différente (TSF ou hook clavier global) et plus simple ; ce n'est pas la cible actuelle.
- **Conséquence** : l'architecture s'appuie sur les mécanismes d'entrée de Linux (méthodes de saisie).

### D2 — Environnement : GNOME ✅

- **Contexte** : choisir un bureau cible pour limiter la complexité et maximiser l'audience open source.
- **Décision** : **GNOME** (le plus simple, le plus répandu via Ubuntu et Fedora, bonne base pour un projet open source).
- **Historique** : PIO a brièvement envisagé de changer de bureau pour avoir la main sur le popup (voir D4), puis a **confirmé le maintien de GNOME**.

### D3 — Mécanisme de saisie : moteur IBus ✅

- **Options étudiées** :

| Option | Avantages | Inconvénients |
|---|---|---|
| **Moteur IBus** | Natif GNOME, bien documenté, répandu | Popup natif peu stylable |
| Addon fcitx5 (C++) | UI personnalisable, bon support KDE | Moins de ressources, C++ exigeant ; sur GNOME il dépend aussi d'une extension pour afficher ses candidats |
| Daemon `evdev`/`uinput` + popup | Prototype rapide, indépendant du bureau | Fragile sous Wayland, droits spéciaux, problèmes de sécurité, mauvais signal open source |

- **Décision** : **moteur IBus**.
- **Raison clé** : sous Wayland, une application ne peut pas intercepter le clavier globalement. La voie propre est un **moteur de méthode de saisie**, comme Typing Booster.
- **Techniques associées** : texte provisoire (*preedit*) souligné pour éviter les doublons de lettre ; commit du texte final par le moteur.

### D4 — Popup : extension GNOME Shell ✅ (avec une correction importante)

- **Contexte** : PIO exige un **contrôle total du popup**, positionné près du curseur.
- **Erreur corrigée en cours de route** : une première proposition était un popup GTK4 indépendant avec le protocole `layer-shell`. **C'est impossible sous GNOME** : Mutter ne supporte pas `layer-shell`, et une fenêtre Wayland normale ne peut pas se placer à des coordonnées précises de l'écran.
- **Options étudiées** :

| Option | Contrôle du popup | Avenir |
|---|---|---|
| fcitx5 + KDE Plasma (Wayland) | Très bon | Bon |
| Sway / Hyprland | Très bon | Public de niche |
| X11 + IBus ou fcitx5 | Total | **Mauvais** : X11 disparaît |
| **Extension GNOME Shell** | **Total** (widgets, CSS, animations, position au curseur) | Fragile : peut casser à chaque version majeure de GNOME |

- **Décision** : **extension GNOME Shell** (GJS). Sur la machine de PIO (GNOME Wayland), c'est la seule voie pour contrôler le popup. Même fcitx5 doit passer par une extension (kimpanel) pour afficher ses candidats sur GNOME.
- **Conséquences** :
  - maintenance à prévoir à chaque version de GNOME (liste de versions supportées dans `metadata.json`) ;
  - **repli obligatoire** : le moteur doit fonctionner seul avec la fenêtre de candidats native d'IBus (voir D9).

### D5 — Noyau portable et pur ✅

- **Décision** : toute la logique du maintien vit dans un module **Python pur** (`core/`), sans dépendance à IBus, GNOME ni à l'horloge.
- **Raisons** :
  - testable en ligne de commande avec des événements simulés ;
  - portable vers d'autres bureaux (adaptateur fcitx5, par exemple) ;
  - **réécriture en Rust peu coûteuse** si les mesures l'exigent : environ 100 lignes, les tests servant de spécification.
- **Contrat** : chaque méthode retourne `(handled, actions)` (voir section 7).

### D6 — Langage du moteur : Python d'abord ✅ (réévaluation par les mesures)

- **Question posée par PIO** : à cause de la latence et de la mémoire, ne vaut-il pas mieux commencer directement en Rust ?
- **Analyse de la latence** :

| Source | Ordre de grandeur | Dépend du langage du moteur ? |
|---|---|---|
| Seuil de maintien (voulu) | ~250-350 ms | Non |
| Aller-retour avec `ibus-daemon` | quelques ms | Non |
| D-Bus vers l'extension + rendu par le Shell | ≥ 1 frame (~16 ms à 60 Hz) | Non |
| Application et compositeur | variable | Non |
| Logique du moteur | probablement des µs | Oui, mais négligeable |

- **Analyse de la mémoire** : Rust gagnerait nettement (quelques Mo contre ~30 Mo), mais :
  - `VmRSS` compte aussi des pages de bibliothèques partagées ; la métrique plus juste est **`Pss`** (`/proc/<pid>/smaps_rollup`) ;
  - sur 16 Go de RAM, ~30 Mo n'est pas perceptible ;
  - la v2 (dictionnaires) devra être re-mesurée.
- **Coûts de Rust dès le départ** :
  - il faudrait résoudre deux inconnues en même temps (protocole IBus **et** validation de l'idée) ;
  - 🧪 les bindings IBus pour Rust sont d'une maturité incertaine (à vérifier) ; l'alternative serait d'implémenter l'interface D-Bus du moteur soi-même (`zbus`) ;
  - le vrai risque du projet n'est pas le langage (voir section 15).
- **Décision** : **Python pour le prototype**, avec des budgets chiffrés (section 10). Si un budget est dépassé, **portage Rust** du moteur, avec les données de mesure en main.
- **Réserve légitime notée** : choisir Rust dès maintenant serait justifié si PIO souhaite aussi apprendre Rust avec ce projet (portfolio). ❓ **La motivation exacte reste à préciser** (voir section 18).

### D7 — Le timer vit dans l'adaptateur, pas dans le noyau ✅

- **Décision** : le noyau expose `timeout()` ; l'adaptateur IBus le déclenche avec `GLib.timeout_add`.
- **Raison** : le temps réel dépend de la boucle d'événements ; garder le noyau sans horloge permet de tester sans attendre.
- **Valeur initiale** : `HOLD_MS = 300` ms (plage envisagée : 250-350 ms), à rendre configurable.

### D8 — Les touches passent par le moteur, l'extension ne fait qu'afficher ✅

- **Décision** : le **moteur est la source de vérité**. Il lit chiffres, flèches, Entrée, Échap, décide et commit le texte. L'extension affiche, et peut seulement signaler un **clic souris** sur une variante.
- **Conséquence** : si l'extension plante, le texte saisi reste correct.

### D9 — Repli : fenêtre de candidats native d'IBus ✅

- **Décision** : le premier prototype affiche les variantes via `IBus.LookupTable` (fenêtre native). L'extension viendra la **remplacer**, sans changer la logique.
- **Raison** : obtenir un résultat visible rapidement, et garder un mode dégradé stable si l'extension casse après une mise à jour de GNOME.

### D10 — Communication moteur ↔ extension : D-Bus session ✅

- **Décision** : D-Bus de session via GDBus (`Gio`) des deux côtés.
- **Raison** : natif GNOME, sans dépendance, signaux et méthodes. Interface minimale décrite en section 7.

### D11 — Configuration : GSettings + `prefs.js` ✅

- **Décision** : schéma **GSettings** lu par le moteur et l'extension, interface de réglages dans `prefs.js` (libadwaita).
- **À prévoir** : compilation du schéma (`glib-compile-schemas`).

### D12 — Respect des raccourcis clavier ✅

- **Décision** : toute combinaison avec **Ctrl, Alt ou Super** n'est jamais traitée par le moteur : la lettre en attente est validée, puis la touche passe à l'application. Les touches de modification seules (Maj, Ctrl, Alt, Super, Verr. Maj) sont ignorées sans effet sur l'état.
- **Mécanisme** : l'adaptateur transforme ces cas en jeton `"Other"`, que le noyau traite comme « autre touche ».

### D13 — Vie privée : ne jamais journaliser les frappes ✅

- **Décision** : le journal du moteur (`/tmp/accent-hold.log`) contient **uniquement des durées de traitement**, jamais les caractères tapés.
- **Raison** : un moteur de saisie voit tout ce que l'on tape ; journaliser les frappes serait une faute grave, même en prototype.

### D14 — Licence : GPL-3.0-or-later ✅ 🧪

- **Décision** : GPL-3.0-or-later, compatible avec les exigences de publication de extensions.gnome.org.
- 🧪 À confirmer avec les règles de publication en vigueur au moment de soumettre l'extension.

### D15 — Ce que le projet n'utilisera pas ✅

- Popup en Electron/Tauri ou GTK indépendant : impossible à placer sous Wayland.
- « Keylogger » `evdev`/`uinput` : fragile, droits spéciaux, problème de sécurité.
- Flatpak pour le moteur : un moteur IBus tourne côté système et s'accommode mal d'un bac à sable.

---

## 5. Architecture

### Vue d'ensemble

```mermaid
flowchart TB
    subgraph Utilisateur
        App[Application: GTK, Qt, Firefox, Electron]
    end
    subgraph Processus_moteur[Processus moteur - Python]
        IBus[Adaptateur IBus - PyGObject]
        Core[Noyau HoldCore - Python pur]
        Rank[Classement - SQLite + dictionnaires - v2]
        IBus --> Core --> Rank
    end
    subgraph GNOME_Shell[GNOME Shell - GJS]
        Ext[Extension: popup St/Clutter + CSS]
        Prefs[prefs.js: fenêtre Adw/GTK4]
    end
    App <-->|protocole IBus| IBus
    IBus -->|D-Bus: Show / Select / Hide| Ext
    Ext -->|D-Bus: VariantClicked| IBus
    Prefs --> GS[(GSettings)]
    GS --> IBus
    GS --> Ext
```

### Portabilité du noyau

```mermaid
flowchart TB
    Core[Noyau portable: états, variantes, classement]
    Core --> A[Adaptateur IBus - GNOME]
    Core --> B[Adaptateur fcitx5 - KDE, plus tard]
    A --> PA[Extension GNOME Shell]
    B --> PB[Popup fcitx5]
```

### Rôle de chaque composant

| Composant | Responsabilité | Ne fait PAS |
|---|---|---|
| **Noyau** (`core/`) | Machine à états, variantes, (v2) classement | Aucun accès à IBus, GNOME, horloge |
| **Adaptateur IBus** (`engine/`) | Reçoit les touches, gère le timer, traduit les actions en appels IBus, commit | Ne contient pas la logique de décision |
| **Extension GNOME** (`extension/`) | Affiche le popup au curseur, anime, gère le clic | Ne lit pas les touches, ne commit rien |
| **Configuration** | Seuil, langues, thème | — |

---

## 6. Spécification du comportement

### 6.1 Principe

1. L'utilisateur appuie sur une lettre ayant des variantes : elle apparaît comme **texte provisoire souligné** (*preedit*).
2. **Relâchement avant le seuil** : la lettre est validée (frappe normale, sans latence ajoutée perceptible).
3. **Maintien au-delà du seuil** : le popup des variantes apparaît.
4. L'utilisateur choisit (chiffre, flèches + Entrée, plus tard clic) : la variante remplace la lettre provisoire.

### 6.2 Machine à états

```mermaid
stateDiagram-v2
    [*] --> IDLE
    IDLE --> PENDING: appui lettre à variantes
    PENDING --> IDLE: relâchement avant seuil (commit lettre)
    PENDING --> POPUP: timer écoulé (affiche variantes)
    PENDING --> IDLE: autre touche (commit lettre puis traitement)
    POPUP --> POPUP: répétition, relâchement de la base, flèches
    POPUP --> IDLE: chiffre ou Entrée (commit variante)
    POPUP --> IDLE: Échap (commit lettre de base)
    POPUP --> IDLE: autre touche (commit base puis traitement)
```

### 6.3 Table de transitions complète

| État | Événement | Actions retournées | Nouvel état | `handled` |
|---|---|---|---|---|
| IDLE | appui d'une lettre à variantes | `preedit(lettre)` | PENDING | `True` |
| IDLE | appui d'une autre touche | — | IDLE | `False` |
| PENDING | appui de la **même** touche (auto-répétition) | — | PENDING | `True` |
| PENDING | relâchement de la lettre | `commit(lettre)` | IDLE | `True` |
| PENDING | `timeout()` | `show(variantes, 0)` | POPUP | — |
| PENDING | appui d'une **autre** touche (chevauchement) | `commit(lettre)` puis résultat du traitement de la nouvelle touche | selon la touche | **celui de la nouvelle touche** |
| POPUP | appui de la même touche (répétition) | — | POPUP | `True` |
| POPUP | relâchement de la lettre de base | — (popup reste ouvert) | POPUP | `True` |
| POPUP | chiffre `1` à `n` (n = nb. de variantes) | `hide`, `commit(variante)` | IDLE | `True` |
| POPUP | `Return` | `hide`, `commit(variante sélectionnée)` | IDLE | `True` |
| POPUP | `Right` / `Left` | `select(index)` (cyclique) | POPUP | `True` |
| POPUP | `Escape` | `hide`, `commit(lettre de base)` | IDLE | `True` |
| POPUP | autre touche (y compris chiffre hors plage) | `hide`, `commit(base)` puis traitement de la touche | selon la touche | celui de la nouvelle touche |
| tout état | perte de focus, reset, désactivation | `abort()` côté noyau, masquage des fenêtres côté adaptateur | IDLE | — |

### 6.4 Cas limites traités

| Cas | Traitement | Pourquoi |
|---|---|---|
| **Auto-répétition** (maintenir `e` génère des `e` répétés) | Ignorée en PENDING et POPUP | Sinon `eeeee` s'écrirait |
| **Chevauchement en frappe rapide** (`e` puis `t` avant relâchement du `e`) | `e` validé, `t` continue vers l'application (`handled = False`) | Ne pas avaler de lettre |
| **Majuscules** (Maj + `e`) | Variantes en majuscules : `É È Ê Ë` | Le jeton reçu est déjà `E` |
| **Raccourcis** (Ctrl/Alt/Super + lettre) | Jamais interceptés (jeton `"Other"`) | Ne pas casser les raccourcis |
| **Perte de focus** pendant l'attente | Tout est annulé, fenêtres masquées | Éviter un popup orphelin |
| **Chiffre hors plage** (ex. `5` avec 4 variantes) | Traité comme « autre touche » | Pas de choix invalide silencieux |
| **Timer tardif** (déclenché hors PENDING) | Ignoré | Évite un popup parasite |

### 6.5 Table des variantes (français, v0.1)

| Lettre | Variantes (ordre actuel) |
|---|---|
| `a` | à â æ |
| `e` | é è ê ë |
| `i` | î ï |
| `o` | ô œ |
| `u` | ù û ü |
| `c` | ç |
| `y` | ÿ |

Les majuscules sont dérivées automatiquement (`'œ'.upper()` donne `Œ`). 🧪 L'**ordre** est provisoire : il sera remplacé par un classement intelligent en v2.

---

## 7. Interfaces entre composants

### 7.1 Noyau → adaptateur : `(handled, actions)`

- `handled` : `True` si la touche est consommée par le moteur ; `False` si elle doit continuer vers l'application.
- `actions` : liste d'ordres.

| Action | Signification pour l'adaptateur |
|---|---|
| `("preedit", texte)` | Afficher le texte provisoire souligné et **démarrer le timer** |
| `("commit", texte)` | **Annuler le timer**, masquer le preedit, valider le texte |
| `("show", variantes, index)` | Afficher le popup / la liste de candidats |
| `("select", index)` | Déplacer la sélection |
| `("hide",)` | Masquer le popup |

### 7.2 Jetons de touche compris par le noyau

- Un **caractère unique** (`"e"`, `"E"`, `"2"`…).
- Des **noms** : `"Return"`, `"Escape"`, `"Left"`, `"Right"`.
- `"Other"` : touche inconnue ou combinaison avec Ctrl/Alt/Super (fait valider la lettre en attente puis laisse passer).

### 7.3 Moteur ↔ extension (D-Bus) — 🧪 proposition

| Sens | Élément | Paramètres |
|---|---|---|
| Moteur → extension | Méthode `Show` | `variantes`, `index sélectionné`, position et taille du curseur de texte (`x, y, w, h`) |
| Moteur → extension | Méthode `Select` | `index` |
| Moteur → extension | Méthode `Hide` | — |
| Extension → moteur | Signal `VariantClicked` | `index` |

🧪 **Hypothèse à valider** : les coordonnées du curseur de texte proviennent du `set_cursor_location` d'IBus (le moteur les transmet à l'extension). Certaines applications (notamment Electron) les fournissent mal ou pas du tout ; une position de repli est à prévoir.

---

## 8. Stack technique

| Couche | Technologie | Pourquoi | Compromis |
|---|---|---|---|
| Noyau | Python 3 pur, `pytest` | Testable sans IBus | — |
| Moteur IBus | Python + PyGObject (`gi`, `IBus 1.0`), boucle GLib | Prototypage rapide | Plus lourd qu'en Rust (≈ 30 Mo de base) |
| Timer | `GLib.timeout_add` | S'intègre à la boucle du moteur | Précision à mesurer |
| IPC | D-Bus session, GDBus (`Gio`) | Natif GNOME | Interface XML à définir |
| Extension | GJS (modules ES), `St`, `Clutter`, `stylesheet.css` | Seule voie pour placer un popup au curseur | Casse possible entre versions de GNOME |
| Configuration | GSettings + `prefs.js` (libadwaita) | Standard GNOME | Schéma à compiler |
| Classement (v2) | SQLite (historique local), listes de mots (Hunspell / fréquences) | Tout en local | Choix des dictionnaires à faire |
| Qualité | `pytest`, `ruff`, GitHub Actions | Noyau entièrement testable en CI | Moteur et extension surtout testés à la main |
| Packaging | `make install`, puis `.deb`, puis extensions.gnome.org | Progressif | Flatpak non adapté au moteur |
| Licence | GPL-3.0-or-later | Compatible extensions.gnome.org | À confirmer |

### Dépendances système (vérifiées sur Ubuntu 26.04)

```bash
sudo apt install ibus python3-gi gir1.2-ibus-1.0 gjs libglib2.0-bin
# Optionnel pour les préférences d'extension :
sudo apt install gnome-shell-extension-prefs
```

> **Correction (Phase 0)** : `glib-compile-schemas` est fourni par `libglib2.0-bin` sur Ubuntu 26.04 (et non `libglib2.0-dev-bin`).

---

## 9. Structure du dépôt

> **Mise à jour (Phase 0 — [ADR 0016](decisions/0016-src-package-layout.md))** : adoption du layout Python standard `src/` afin d'éviter toute manipulation de `sys.path`. Les décisions D1–D15 ont également été migrées en ADRs individuels dans [`docs/decisions/`](decisions/README.md).

```
accent-hold/
├── pyproject.toml
├── Makefile
├── LICENSE  README.md  CONTRIBUTING.md  CODE_OF_CONDUCT.md  SECURITY.md  CHANGELOG.md
├── src/
│   └── accent_hold/
│       ├── core/              # noyau pur : hold.py, actions.py, config.py, protocols.py
│       ├── languages/         # chargeur et validation des packs de langue (TOML)
│       ├── ranking/           # Ranker (statique d'abord)
│       ├── engine/            # adaptateur IBus, presenters (native, dbus), fail-open
│       └── __init__.py
├── data/
│   ├── languages/             # fr.toml, ...
│   ├── dbus/                  # interface XML partagée
│   ├── ibus/                  # composant IBus (accent-hold.xml.in)
│   └── schemas/               # schéma GSettings
├── extension/                 # extension GNOME Shell (GJS, modules ES)
├── scripts/                   # measure.py, install/uninstall
├── tests/
│   ├── unit/  property/  engine/
└── docs/
    ├── PROJECT.md
    ├── architecture.md
    ├── performance.md
    ├── manual-testing.md
    └── decisions/             # ADRs (0001..0017+)
```

---

## 10. Exigences non fonctionnelles et budgets

Budgets **proposés** (❓ à confirmer par PIO) et à mesurer sur le prototype :

| Métrique | Budget proposé | Méthode de mesure |
|---|---|---|
| Mémoire du moteur au repos | **< 50 Mo** (`Pss`) | `/proc/<pid>/smaps_rollup` sur le moteur en marche |
| Traitement d'un événement clavier dans le moteur (p99) | **< 1 ms** | Durées journalisées par `do_process_key_event` |
| Latence perçue de bout en bout | Aucune dégradation de la frappe normale | Tests manuels ; au-delà de ~20 ms perçus, les utilisateurs désactivent l'outil |
| Temps de démarrage | À fixer | Mesure au lancement |

Mesures déjà effectuées :

| Mesure | Résultat |
|---|---|
| `VmRSS` d'un processus Python important `IBus` | 30 320 kB |
| Latence du noyau (`bench_core.py`) | **Pas encore exécutée** |

**Règle de décision** : si un budget est dépassé (ou si le classement v2 est trop lent), **porter le moteur en Rust** ; le noyau Python et ses tests servent de spécification.

---

## 11. Périmètre fonctionnel par version

### MVP — v0.1

- Variantes pour le français (voir 6.5).
- Détection du maintien avec seuil (300 ms par défaut).
- Sélection par chiffres (1-9), flèches et Entrée ; Échap pour annuler.
- Majuscules.
- Popup natif IBus (repli) puis popup de l'extension près du curseur.

### v1.0

- Ordre intelligent : fréquence de la langue + historique personnel d'utilisation.
- Profils de langue (français, espagnol, allemand, portugais…), détection automatique ou manuelle.
- Thèmes, animations, taille et police configurables.
- Fenêtre de configuration (seuil, langues, apparence).
- Exclusion par application (terminal, jeux).

### v2.0 — la vraie différenciation

- **Classement contextuel** : d'après le préfixe du mot en cours, favoriser la variante qui mène à un mot valide du dictionnaire (par exemple, taper `ét` puis maintenir `e` ne donne pas la même proposition que dans `cre`).
- Prédiction n-gramme légère, entièrement locale.
- Symboles étendus (`œ`, `€`, `«»`, ponctuation).
- Paquets `.deb`, AUR, etc.

---

## 12. État d'avancement

| Élément | État |
|---|---|
| Cadrage, architecture, décisions | ✅ Terminé |
| `core/variants.py`, `core/hold.py` | ✅ Écrits ; 🧪 tests **pas encore exécutés** (pytest absent hors du venv lors du dernier essai) |
| `tests/test_hold.py` (7 tests) | ✅ Écrits ; 🧪 non exécutés |
| `bench_core.py` | ✅ Écrit ; 🧪 non exécuté |
| `engine/engine.py`, `main.py`, `accenthold.xml` | ⚠️ **Premier jet écrit de mémoire pour IBus 1.5, jamais lancé** : des noms d'API peuvent devoir être corrigés au premier test |
| Extension GNOME Shell | ❌ Non commencée |
| Interface D-Bus | ❌ Non implémentée (proposition en 7.3) |
| Configuration GSettings | ❌ Non commencée |
| Classement intelligent | ❌ Non commencé |

---

## 13. Installation et tests du prototype

### 13.1 Environnement de test du noyau

```bash
cd ~/dev/accent-hold
python3 -m venv .venv
source .venv/bin/activate
pip install pytest
python -m pytest -v
python bench_core.py
```

Le venv suffit pour le noyau (il n'utilise pas `gi`). Le moteur, lui, est lancé par `ibus-daemon` avec le **Python système** (`/usr/bin/python3`).

### 13.2 Installation du moteur

```bash
chmod +x engine/main.py
sudo cp engine/accenthold.xml /usr/share/ibus/component/
ibus restart

# Lire d'abord la liste actuelle des sources de saisie :
gsettings get org.gnome.desktop.input-sources sources
```

Ajouter `('ibus', 'accent-hold')` **à la fin de la liste existante**, sans l'écraser. Par exemple, si elle vaut `[('xkb', 'us')]` :

```bash
gsettings set org.gnome.desktop.input-sources sources "[('xkb', 'us'), ('ibus', 'accent-hold')]"
```

Basculer avec `Super+Espace`, ouvrir un éditeur de texte, maintenir `e`.

### 13.3 Observation

```bash
tail -f /tmp/accent-hold.log
```

Si le moteur n'apparaît pas, une déconnexion/reconnexion de session règle souvent le problème sous GNOME Wayland.

### 13.4 Points d'attention

- Le fichier `accenthold.xml` contient un chemin **en dur** (`/home/pio/dev/accent-hold/engine/main.py`) : à adapter si le dépôt est déplacé.
- Ne jamais coller dans un message public des extraits de log contenant du texte personnel (le log ne devrait contenir que des durées, voir D13).

---

## 14. Feuille de route

| Étape | Contenu | Critère de sortie |
|---|---|---|
| **1. Valider le noyau** | Exécuter `pytest` et `bench_core.py` | 7 tests verts ; latence du noyau mesurée |
| **2. Preuve de concept IBus** | Faire fonctionner l'adaptateur dans un éditeur (maintien de `e` donne `é` via la fenêtre native) | Comportement correct dans une application GTK |
| **3. Mesures** | `Pss` du moteur, durées d'événements | Budgets de la section 10 vérifiés |
| **4. Extension GNOME** | Popup au curseur, interface D-Bus, thème par défaut | Popup visible près du curseur de texte, repli natif intact |
| **5. Robustesse** | Frappe rapide, majuscules, perte de focus, tests multi-applications | Checklist de la section 16 validée |
| **6. Classement et configuration** | GSettings, `prefs.js`, premier classement | Réglages persistants |
| **7. Distribution** | `.deb`, publication de l'extension, dépôt open source | Installation documentée |

---

## 15. Risques et hypothèses à valider

| # | Risque / hypothèse | Impact | Mitigation |
|---|---|---|---|
| R1 | **La détection du maintien peut être peu fiable selon les applications** (Firefox, Electron, terminaux) | **Élevé** : c'est le vrai risque du projet | Prototype tôt, checklist multi-applications |
| R2 | 🧪 Le curseur de texte n'est pas toujours fourni (Electron notamment) | Élevé | Position de repli, test dès le prototype de l'extension |
| R3 | L'extension casse à chaque version majeure de GNOME | Moyen | `metadata.json` avec versions supportées ; repli sur la fenêtre native |
| R4 | Certaines applications gèrent mal le *preedit* | Moyen | Tests par application, liste d'exclusions |
| R5 | Latence perceptible | Élevé | Budgets mesurés dès le départ ; au-delà de ~20 ms, abandon par les utilisateurs |
| R6 | Un seul moteur IBus actif à la fois : conflit avec le moteur de saisie existant | Moyen | Gérer le basculement, documenter |
| R7 | 🧪 Noms d'API IBus utilisés de mémoire dans l'adaptateur | Faible (corrigeable) | Corriger au premier lancement d'après les erreurs |
| R8 | 🧪 Comportement d'IBus sous GNOME Wayland pour le positionnement et le preedit | Moyen | Validation expérimentale |
| R9 | 🧪 Maturité des bindings IBus en Rust (si portage) | Faible aujourd'hui | À vérifier avant tout portage |
| R10 | Journalisation accidentelle de frappes | Élevé (confiance) | Règle D13, revue de code |

---

## 16. Tests et qualité

### Tests automatisés (noyau)

| Test | Vérifie |
|---|---|
| `test_tap_commits_base_letter` | Appui court : lettre validée |
| `test_hold_then_pick_by_digit` | Maintien puis choix par chiffre (`e` puis `2` donne `è`) ; popup ouvert après relâchement |
| `test_autorepeat_is_ignored` | Les répétitions sont ignorées |
| `test_fast_typing_rollover` | `e` puis `t` : `e` validé, `t` passe (`handled = False`) |
| `test_uppercase_variants` | `E` donne `É È Ê Ë` |
| `test_arrows_and_enter` | Flèche droite puis Entrée donne `è` |
| `test_escape_keeps_base_letter` | Échap conserve la lettre de base |
| `test_normal_key_passes_through` | Une touche sans variante n'est pas interceptée |

À ajouter : tests pour les jetons `"Other"`, `abort()`, chiffre hors plage, ancienne touche relâchée après passage en IDLE.

### Tests manuels (moteur et extension)

Checklist à dérouler sur : éditeur de texte GTK, navigateur Firefox, une application Electron, un terminal, un champ de recherche. Pour chaque application :

- appui court / maintien / chiffre / flèches / Échap ;
- frappe très rapide avec chevauchements ;
- raccourcis Ctrl/Alt/Super intacts ;
- changement de fenêtre pendant le popup.

### Outils

`pytest`, `ruff`, GitHub Actions (CI sur le noyau).

---

## 17. Packaging, distribution, licence

| Phase | Mode de distribution |
|---|---|
| Développement | Copie manuelle du fichier XML + `make install` |
| Bêta | Paquet `.deb` (moteur) + extension en archive |
| Publication | extensions.gnome.org pour l'extension ; dépôt open source ; paquets distributions (AUR, etc.) |

- **Flatpak** déconseillé pour le moteur (voir D15).
- **Licence** : GPL-3.0-or-later (voir D14).

---

## 18. Questions ouvertes

| # | Question | Statut |
|---|---|---|
| Q1 | La motivation pour Rust est-elle l'empreinte mémoire du produit final, ou aussi l'apprentissage et le portfolio ? | ❓ En attente de PIO ; influence la stratégie (portage Rust précoce ou non) |
| Q2 | Les budgets proposés (< 50 Mo `Pss`, < 1 ms p99 par événement) conviennent-ils ? | ❓ À confirmer |
| Q3 | Résultats de `pytest` et `bench_core.py` | ❓ À fournir |
| Q4 | Le prototype IBus s'installe-t-il et fonctionne-t-il dans un éditeur ? | ❓ À tester |
| Q5 | Commande exacte pour tester l'extension dans un GNOME Shell imbriqué sous GNOME 50 | 🧪 `gnome-shell --help` sur GNOME 50.1 expose `--devkit` (remplaçant `--nested --wayland`) ; lancement réel à valider en Phase 4 |
| Q6 | Valeur par défaut du seuil de maintien (300 ms) et plage configurable | 🧪 À affiner à l'usage |
| Q7 | Source des dictionnaires et fréquences pour la v2 | ❓ À choisir |
| Q8 | Nom définitif du projet et du composant D-Bus | ❓ À décider |

---

## 19. Glossaire

| Terme | Définition |
|---|---|
| **IBus** | Framework de méthodes de saisie de Linux ; sert d'intermédiaire entre le clavier et les applications |
| **Moteur (engine)** | Programme IBus qui décide comment les touches deviennent du texte |
| **Preedit** | Texte provisoire (souligné) affiché avant validation |
| **Commit** | Validation définitive d'un texte dans l'application |
| **LookupTable** | Liste de candidats native d'IBus |
| **Mutter** | Gestionnaire de fenêtres et compositeur Wayland de GNOME |
| **GJS** | JavaScript de GNOME, langage des extensions du Shell |
| **St / Clutter** | Bibliothèques graphiques utilisées dans GNOME Shell |
| **GSettings** | Système de configuration de GNOME |
| **D-Bus** | Bus de messages entre processus |
| **`layer-shell`** | Protocole Wayland permettant de placer des fenêtres d'interface ; non supporté par Mutter |
| **`VmRSS` / `Pss`** | Mesures de mémoire d'un processus ; `Pss` répartit équitablement les pages partagées |
| **p99** | 99e centile : valeur sous laquelle se situent 99 % des mesures |
| **Typing Booster** | Moteur de saisie Linux existant, à l'origine de l'idée de ce projet |
