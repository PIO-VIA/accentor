// SPDX-License-Identifier: GPL-3.0-or-later
// Interactive Accentor documentation site logic (zero external dependencies).

(() => {
  'use strict';

  const REPO_URL = 'https://github.com/PIO-VIA/accentor/blob/main/docs/decisions/';

  // --- 1. Theme toggle (Dark / Light) ---
  const themeBtn = document.getElementById('theme-toggle');
  const rootEl = document.documentElement;

  function applyTheme(theme) {
    rootEl.setAttribute('data-theme', theme);
    if (themeBtn) themeBtn.textContent = theme === 'dark' ? '☀️ Clair' : '🌙 Sombre';
    try {
      localStorage.setItem('accentor-docs-theme', theme);
    } catch {
      // Ignore storage failures in restricted contexts.
    }
  }

  const savedTheme = (() => {
    try {
      return localStorage.getItem('accentor-docs-theme');
    } catch {
      return null;
    }
  })();
  const initialTheme = savedTheme === 'light' || savedTheme === 'dark' ? savedTheme : 'dark';
  applyTheme(initialTheme);

  themeBtn?.addEventListener('click', () => {
    const next = rootEl.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
    applyTheme(next);
  });

  // --- 2. Mobile sidebar toggle ---
  const sidebar = document.getElementById('sidebar');
  const menuToggle = document.getElementById('menu-toggle');
  menuToggle?.addEventListener('click', () => sidebar?.classList.toggle('open'));
  sidebar?.querySelectorAll('.nav-link').forEach((link) => {
    link.addEventListener('click', () => sidebar.classList.remove('open'));
  });

  // --- 3. Scroll-spy for sidebar links ---
  const sections = Array.from(document.querySelectorAll('main section[id]'));
  const navLinks = Array.from(document.querySelectorAll('.sidebar .nav-link'));

  function updateScrollSpy() {
    const scrollPos = window.scrollY + 140;
    let activeId = sections[0]?.id ?? '';
    for (const sec of sections) {
      if (sec.offsetTop <= scrollPos) activeId = sec.id;
    }
    for (const link of navLinks) {
      link.classList.toggle('active', link.getAttribute('href') === `#${activeId}`);
    }
  }
  window.addEventListener('scroll', updateScrollSpy, { passive: true });
  updateScrollSpy();

  // --- 4. Tabs (Installation methods) ---
  document.querySelectorAll('.tabs').forEach((tabBar) => {
    const buttons = tabBar.querySelectorAll('.tab-btn');
    const container = tabBar.parentElement;
    buttons.forEach((btn) => {
      btn.addEventListener('click', () => {
        const target = btn.getAttribute('data-tab');
        buttons.forEach((b) => b.classList.toggle('active', b === btn));
        container?.querySelectorAll('.tab-panel').forEach((panel) => {
          panel.classList.toggle('active', panel.getAttribute('data-panel') === target);
        });
      });
    });
  });

  // --- 5. Copy buttons on code blocks ---
  document.querySelectorAll('.copy-btn').forEach((btn) => {
    btn.addEventListener('click', async () => {
      const code = btn.parentElement?.querySelector('pre code')?.textContent ?? '';
      try {
        await navigator.clipboard.writeText(code);
        btn.textContent = '✓ Copié';
        btn.classList.add('copied');
        setTimeout(() => {
          btn.textContent = 'Copier';
          btn.classList.remove('copied');
        }, 1600);
      } catch {
        btn.textContent = 'Erreur';
      }
    });
  });

  // --- 6. Global documentation search ---
  const searchInput = document.getElementById('global-search');
  const searchResults = document.getElementById('search-results');

  const searchIndex = sections.map((sec) => ({
    id: sec.id,
    title: sec.querySelector('h2, .hero-subtitle')?.textContent?.trim().slice(0, 72) || sec.id,
    text: sec.textContent?.toLowerCase().replace(/\s+/g, ' ') || '',
  }));

  function renderGlobalSearch(raw) {
    if (!searchResults) return;
    const q = raw.trim().toLowerCase();
    if (!q) {
      searchResults.classList.remove('open');
      searchResults.innerHTML = '';
      return;
    }
    const hits = searchIndex.filter((item) => item.text.includes(q) || item.title.toLowerCase().includes(q));
    if (hits.length === 0) {
      searchResults.innerHTML = '<div class="search-result-item"><span>Aucun résultat</span></div>';
    } else {
      searchResults.innerHTML = hits
        .slice(0, 7)
        .map(
          (item) =>
            `<a class="search-result-item" href="#${item.id}"><strong>${item.title}</strong><span>#${item.id}</span></a>`,
        )
        .join('');
    }
    searchResults.classList.add('open');
  }

  searchInput?.addEventListener('input', (e) => renderGlobalSearch(e.target.value));
  searchResults?.addEventListener('click', () => {
    searchResults.classList.remove('open');
    if (searchInput) searchInput.value = '';
  });
  document.addEventListener('click', (e) => {
    if (!searchResults?.contains(e.target) && e.target !== searchInput) {
      searchResults?.classList.remove('open');
    }
  });
  document.addEventListener('keydown', (e) => {
    if (e.key === '/' && document.activeElement?.tagName !== 'INPUT' && document.activeElement?.tagName !== 'TEXTAREA') {
      e.preventDefault();
      searchInput?.focus();
    } else if (e.key === 'Escape') {
      searchResults?.classList.remove('open');
    }
  });

  // --- 7. ADRs Table + Live Filter ---
  const ADRS = [
    ['0001', '0001-target-linux-first.md', 'Target Linux first', 'Accepté'],
    ['0002', '0002-target-gnome-wayland.md', 'Target GNOME on Wayland', 'Accepté'],
    ['0003', '0003-ibus-input-engine.md', 'Use an IBus input engine', 'Accepté'],
    ['0004', '0004-gnome-shell-extension-popup.md', 'Render popup via a GNOME Shell extension', 'Accepté'],
    ['0005', '0005-portable-pure-core.md', 'Keep a portable, dependency-free pure core', 'Accepté'],
    ['0006', '0006-python-first-with-budgets.md', 'Implement engine in Python first with measured budgets', 'Accepté'],
    ['0007', '0007-timer-in-adapter.md', 'Place the hold timer in the adapter, not the core', 'Accepté'],
    ['0008', '0008-engine-as-source-of-truth.md', 'Engine is the single source of truth for keys and commits', 'Accepté'],
    ['0009', '0009-native-ibus-lookup-fallback.md', 'Mandatory fallback to native IBus LookupTable', 'Accepté'],
    ['0010', '0010-session-dbus-ipc.md', 'Communicate between engine and extension over session D-Bus', 'Accepté'],
    ['0011', '0011-gsettings-configuration.md', 'Use GSettings and libadwaita prefs.js for configuration', 'Accepté'],
    ['0012', '0012-never-intercept-system-shortcuts.md', 'Never intercept Ctrl / Alt / Super shortcuts', 'Accepté'],
    ['0013', '0013-zero-keystroke-logging.md', 'Privacy by design: never log typed characters', 'Accepté'],
    ['0014', '0014-gpl-3-or-later-license.md', 'License under GPL-3.0-or-later', 'Accepté'],
    ['0015', '0015-rejected-approaches.md', 'Rejected approaches (independent popup, evdev, Flatpak engine)', 'Accepté'],
    ['0016', '0016-src-package-layout.md', 'Adopt standard src/ package layout', 'Accepté'],
    ['0017', '0017-build-backend-hatchling.md', 'Use hatchling as the PEP 621 build backend', 'Accepté'],
    ['0018', '0018-project-and-dbus-naming.md', 'Project name, D-Bus identifiers, and confirmed budgets', 'Remplacé par 0023'],
    ['0019', '0019-typed-immutable-core-actions.md', 'Typed immutable dataclasses for core actions', 'Accepté'],
    ['0020', '0020-private-log-and-ibus-install.md', 'User-private log path and IBus component installation', 'Accepté'],
    ['0021', '0021-keep-python-engine-phase-3.md', 'Retain Python engine after Phase 3 live measurements', 'Accepté'],
    ['0022', '0022-gnome-shell-50-popup-protocol.md', 'GNOME Shell 50 popup D-Bus contract, positioning, and St CSS', 'Accepté'],
    ['0023', '0023-rename-to-accentor.md', 'Rename project to Accentor', 'Accepté'],
  ];

  const adrTbody = document.getElementById('adr-tbody');
  const adrFilter = document.getElementById('adr-filter');

  function renderAdrs(filter = '') {
    if (!adrTbody) return;
    const q = filter.trim().toLowerCase();
    const rows = ADRS.filter(
      ([num, file, title]) => !q || num.includes(q) || file.includes(q) || title.toLowerCase().includes(q),
    );
    adrTbody.innerHTML = rows
      .map(
        ([num, file, title, status]) =>
          `<tr><td><a href="${REPO_URL}${file}" target="_blank" rel="noopener"><code>ADR ${num}</code></a></td><td>${title}</td><td><span class="badge">${status}</span></td></tr>`,
      )
      .join('');
  }
  renderAdrs();
  adrFilter?.addEventListener('input', (e) => renderAdrs(e.target.value));

  // --- 8. Live Interactive Sandbox (Hold-to-Accent + Android Emoji Board) ---
  const LANG_PACKS = {
    fr: { a: ['à', 'â', 'æ'], e: ['é', 'è', 'ê', 'ë'], i: ['î', 'ï'], o: ['ô', 'œ'], u: ['ù', 'û', 'ü'], c: ['ç'], y: ['ÿ'] },
    es: { a: ['á'], e: ['é'], i: ['í'], n: ['ñ'], o: ['ó'], u: ['ú', 'ü'], '?': ['¿'], '!': ['¡'] },
    de: { a: ['ä'], o: ['ö'], u: ['ü'], s: ['ß'] },
    it: { a: ['à'], e: ['è', 'é'], i: ['ì', 'î'], o: ['ò', 'ó'], u: ['ù'] },
    pt: { a: ['á', 'à', 'â', 'ã'], e: ['é', 'ê'], i: ['í'], o: ['ó', 'ô', 'õ'], u: ['ú'], c: ['ç'] },
  };

  const sandboxLang = document.getElementById('sandbox-lang');
  const sandboxInput = document.getElementById('sandbox-input');
  const sandboxKeys = document.getElementById('sandbox-keys');
  const accentPopup = document.getElementById('demo-accent-popup');

  let currentVariants = [];
  let selectedIdx = 0;
  let holdTimer = null;
  let heldKey = null;

  function insertAtCursor(text, replaceLastChar = false) {
    if (!sandboxInput) return;
    const start = sandboxInput.selectionStart ?? sandboxInput.value.length;
    const end = sandboxInput.selectionEnd ?? sandboxInput.value.length;
    const cutStart = replaceLastChar && start > 0 ? start - 1 : start;
    sandboxInput.value = sandboxInput.value.slice(0, cutStart) + text + sandboxInput.value.slice(end);
    const nextPos = cutStart + text.length;
    sandboxInput.setSelectionRange(nextPos, nextPos);
    sandboxInput.focus();
  }

  function closeAccentPopup() {
    currentVariants = [];
    accentPopup?.classList.remove('open');
  }

  function openAccentPopup(variants, replaceLastChar = false) {
    if (!accentPopup || variants.length === 0) return;
    currentVariants = variants;
    selectedIdx = 0;
    accentPopup.innerHTML = variants
      .map(
        (v, i) =>
          `<button type="button" class="demo-acc-btn${i === 0 ? ' selected' : ''}" data-idx="${i}"><span class="ch">${v}</span><span class="idx">${i + 1}</span></button>`,
      )
      .join('');
    accentPopup.querySelectorAll('.demo-acc-btn').forEach((btn) => {
      btn.addEventListener('click', () => {
        const idx = Number(btn.getAttribute('data-idx'));
        insertAtCursor(currentVariants[idx], replaceLastChar);
        closeAccentPopup();
      });
    });
    accentPopup.classList.add('open');
  }

  function renderQuickKeys() {
    if (!sandboxKeys) return;
    const pack = LANG_PACKS[sandboxLang?.value || 'fr'] || LANG_PACKS.fr;
    const keysHtml = Object.keys(pack)
      .map((k) => `<button type="button" class="demo-key-btn" data-key="${k}">Maintenir « ${k} »</button>`)
      .join('');
    sandboxKeys.innerHTML = `<span style="font-size:0.78rem;color:var(--text-subtle);">Cliquer une touche :</span>${keysHtml}`;
    sandboxKeys.querySelectorAll('.demo-key-btn').forEach((btn) => {
      btn.addEventListener('click', () => {
        const k = btn.getAttribute('data-key');
        if (k && pack[k]) openAccentPopup(pack[k], false);
      });
    });
  }
  renderQuickKeys();
  sandboxLang?.addEventListener('change', () => {
    closeAccentPopup();
    renderQuickKeys();
  });

  // Real keyboard hold inside sandbox input!
  sandboxInput?.addEventListener('keydown', (e) => {
    if (currentVariants.length > 0) {
      if (e.key >= '1' && e.key <= String(currentVariants.length)) {
        e.preventDefault();
        insertAtCursor(currentVariants[Number(e.key) - 1], true);
        closeAccentPopup();
        return;
      }
      if (e.key === 'ArrowRight') {
        e.preventDefault();
        selectedIdx = (selectedIdx + 1) % currentVariants.length;
        accentPopup?.querySelectorAll('.demo-acc-btn').forEach((b, i) => b.classList.toggle('selected', i === selectedIdx));
        return;
      }
      if (e.key === 'ArrowLeft') {
        e.preventDefault();
        selectedIdx = (selectedIdx - 1 + currentVariants.length) % currentVariants.length;
        accentPopup?.querySelectorAll('.demo-acc-btn').forEach((b, i) => b.classList.toggle('selected', i === selectedIdx));
        return;
      }
      if (e.key === 'Enter') {
        e.preventDefault();
        insertAtCursor(currentVariants[selectedIdx], true);
        closeAccentPopup();
        return;
      }
      if (e.key === 'Escape') {
        e.preventDefault();
        closeAccentPopup();
        return;
      }
      if (e.key.toLowerCase() === heldKey) {
        e.preventDefault();
        return;
      }
      closeAccentPopup();
    }

    if (e.ctrlKey || e.altKey || e.metaKey) return;
    const pack = LANG_PACKS[sandboxLang?.value || 'fr'] || LANG_PACKS.fr;
    const lower = e.key.toLowerCase();
    if (!pack[lower]) return;

    if (e.repeat && heldKey === lower) {
      e.preventDefault();
      return;
    }

    heldKey = lower;
    clearTimeout(holdTimer);
    const isUpper = e.key !== lower;
    const variants = pack[lower].map((ch) => (isUpper ? (ch === 'ß' ? 'ẞ' : ch.toUpperCase()) : ch));
    holdTimer = setTimeout(() => {
      openAccentPopup(variants, true);
    }, 300);
  });

  sandboxInput?.addEventListener('keyup', (e) => {
    if (e.key.toLowerCase() === heldKey) {
      clearTimeout(holdTimer);
      heldKey = null;
    }
  });

  // --- Android-style Emoji Board Sandbox ---
  const EMOJI_CATS = [
    { icon: '🕒', items: [['😂', 'rire lol'], ['❤️', 'coeur love heart'], ['🔥', 'feu fire'], ['👍', 'ok pouce'], ['😊', 'sourire smile'], ['✨', 'magie sparkles'], ['🎉', 'fete party'], ['🙏', 'merci thanks'], ['😍', 'amour love'], ['🤔', 'penser think'], ['😎', 'cool'], ['💯', '100'], ['🚀', 'fusee rocket'], ['☕', 'cafe coffee'], ['🐧', 'linux tux'], ['😭', 'pleure cry']] },
    { icon: '😀', items: [['😀', 'sourire smile'], ['😄', 'heureux happy'], ['😂', 'rire mdr lol'], ['🤣', 'rofl mdr'], ['😊', 'timide blush'], ['😉', 'clin oeil wink'], ['😍', 'amour love'], ['🥰', 'coeurs love'], ['😎', 'cool sunglasses'], ['🥳', 'fete party'], ['🤔', 'penser think'], ['🤯', 'choc mind blown'], ['😭', 'pleure cry'], ['😡', 'colere angry'], ['😴', 'dormir sleep'], ['🤖', 'robot ia']] },
    { icon: '👋', items: [['👋', 'salut coucou wave'], ['👌', 'ok parfait'], ['✌️', 'paix peace'], ['👍', 'pouce ok like'], ['👎', 'non dislike'], ['👏', 'bravo clap'], ['🙌', 'hourra'], ['🫶', 'coeur love'], ['🤝', 'accord handshake'], ['🙏', 'merci pray'], ['💪', 'force strong'], ['🧠', 'cerveau brain'], ['👀', 'yeux look'], ['🧑‍💻', 'dev code'], ['🎉', 'fete'], ['💃', 'danse']] },
    { icon: '❤️', items: [['❤️', 'coeur rouge heart love'], ['🧡', 'coeur orange'], ['💛', 'coeur jaune'], ['💚', 'coeur vert'], ['💙', 'coeur bleu'], ['💜', 'coeur violet'], ['💔', 'coeur brise'], ['🔥', 'feu flamme fire'], ['✨', 'etincelles sparkles'], ['⭐', 'etoile star'], ['💯', 'cent parfait'], ['✅', 'valide ok check'], ['❌', 'erreur non'], ['⚡', 'eclair fast'], ['🎵', 'musique music'], ['💬', 'message chat']] },
    { icon: '🐶', items: [['🐶', 'chien dog'], ['🐱', 'chat cat'], ['🦊', 'renard fox'], ['🐼', 'panda'], ['🦁', 'lion'], ['🐧', 'pingouin linux tux'], ['🦉', 'hibou owl'], ['🦋', 'papillon butterfly'], ['🐢', 'tortue turtle'], ['🐬', 'dauphin dolphin'], ['🌸', 'fleur sakura'], ['🌹', 'rose fleur'], ['🍀', 'trefle chance'], ['🌍', 'terre monde earth'], ['☀️', 'soleil sun'], ['🌈', 'arc en ciel rainbow']] },
    { icon: '🍕', items: [['🍏', 'pomme apple'], ['🍓', 'fraise strawberry'], ['🥑', 'avocat avocado'], ['🥐', 'croissant france'], ['🥖', 'baguette pain'], ['🧀', 'fromage cheese'], ['🍔', 'burger'], ['🍟', 'frites fries'], ['🍕', 'pizza'], ['🍜', 'ramen noodles'], ['🍣', 'sushi'], ['🎂', 'gateau cake'], ['🍫', 'chocolat chocolate'], ['☕', 'cafe coffee'], ['🍺', 'biere beer'], ['🥂', 'champagne cheers']] },
    { icon: '⚽', items: [['⚽', 'foot soccer'], ['🏀', 'basket'], ['🎾', 'tennis'], ['🚴', 'velo bike'], ['🏆', 'trophe trophy'], ['🥇', 'or medaille'], ['🎯', 'cible target'], ['🎮', 'jeu gaming'], ['🎲', 'de dice'], ['🧩', 'puzzle'], ['🎨', 'art'], ['🎬', 'cinema film'], ['🎤', 'micro'], ['🎧', 'casque audio'], ['🎸', 'guitare guitar'], ['🎁', 'cadeau gift']] },
    { icon: '💡', items: [['🚗', 'voiture car'], ['🚀', 'fusee rocket'], ['✈️', 'avion plane'], ['🏠', 'maison home'], ['🗼', 'paris tour eiffel'], ['📱', 'telephone phone'], ['💻', 'ordinateur laptop code'], ['⌨️', 'clavier keyboard'], ['💡', 'idee ampoule idea'], ['📷', 'photo camera'], ['⏰', 'alarme clock'], ['📅', 'calendrier calendar'], ['🔒', 'securite lock'], ['🔑', 'cle key'], ['⚙️', 'parametres settings'], ['📦', 'paquet package']] },
  ];

  const emojiToggle = document.getElementById('sandbox-emoji-toggle');
  const emojiBoard = document.getElementById('demo-emoji-board');
  const emojiGrid = document.getElementById('demo-emoji-grid');
  const emojiTabs = document.getElementById('demo-emoji-tabs');
  const emojiSearch = document.getElementById('demo-emoji-search');
  const emojiClose = document.getElementById('demo-emoji-close');
  let activeEmojiCat = 1;

  function renderEmojiBoard() {
    if (!emojiGrid || !emojiTabs) return;
    const q = (emojiSearch?.value || '')
      .normalize('NFD')
      .replace(/[\u0300-\u036f]/g, '')
      .toLowerCase()
      .trim();

    let list;
    if (q) {
      const seen = new Set();
      list = [];
      for (let i = 1; i < EMOJI_CATS.length; i++) {
        for (const [em, kw] of EMOJI_CATS[i].items) {
          if (!seen.has(em) && (kw.includes(q) || em.includes(q))) {
            seen.add(em);
            list.push(em);
          }
        }
      }
    } else {
      list = EMOJI_CATS[activeEmojiCat].items.map(([em]) => em);
    }

    emojiGrid.innerHTML = list
      .map((em) => `<button type="button" class="demo-emoji-cell" data-em="${em}">${em}</button>`)
      .join('');
    emojiGrid.querySelectorAll('.demo-emoji-cell').forEach((btn) => {
      btn.addEventListener('click', () => {
        const em = btn.getAttribute('data-em');
        if (em) insertAtCursor(em, false);
      });
    });

    emojiTabs.innerHTML = EMOJI_CATS.map(
      (cat, idx) =>
        `<button type="button" class="demo-emoji-tab${!q && idx === activeEmojiCat ? ' active' : ''}" data-cat="${idx}">${cat.icon}</button>`,
    ).join('');
    emojiTabs.querySelectorAll('.demo-emoji-tab').forEach((btn) => {
      btn.addEventListener('click', () => {
        if (emojiSearch) emojiSearch.value = '';
        activeEmojiCat = Number(btn.getAttribute('data-cat'));
        renderEmojiBoard();
      });
    });
  }

  emojiToggle?.addEventListener('click', () => {
    const opening = !emojiBoard?.classList.contains('open');
    emojiBoard?.classList.toggle('open', opening);
    if (opening) renderEmojiBoard();
  });
  emojiClose?.addEventListener('click', () => emojiBoard?.classList.remove('open'));
  emojiSearch?.addEventListener('input', renderEmojiBoard);
})();
