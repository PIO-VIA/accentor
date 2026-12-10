// SPDX-License-Identifier: GPL-3.0-or-later
// GNOME Shell 50 Android-style emoji board popup widget (St / Clutter).
// Keeps can_focus=false so the focused application retains text focus and receives
// immediate multi-emoji commits via IBus without losing window focus.

import Clutter from 'gi://Clutter';
import Gio from 'gi://Gio';
import Mtk from 'gi://Mtk';
import St from 'gi://St';

import * as Main from 'resource:///org/gnome/shell/ui/main.js';

import {
    DEFAULT_RECENTS,
    EMOJI_CATEGORIES,
    EMOJI_GRID_COLS,
    getCategoryEmojis,
    moveGridSelection,
    searchEmojis,
    updateRecents,
} from './emoji_data.js';
import {computePopupPosition} from './positioning.js';

const ANIMATION_DURATION_MS = 120;
const INTERFACE_SCHEMA = 'org.gnome.desktop.interface';
const DEFAULT_CATEGORY_INDEX = 1; // Smileys on first open (Recents at index 0)

export class EmojiPopup {
    /**
     * @param {object} options
     * @param {(emoji: string) => void} options.onEmojiPicked
     * @param {() => void} options.onClosed
     * @param {boolean} [options.animationsEnabled]
     * @param {string} [options.themeMode]
     */
    constructor({onEmojiPicked, onClosed, animationsEnabled = true, themeMode = 'auto'}) {
        this._onEmojiPicked = onEmojiPicked;
        this._onClosed = onClosed;
        this._animationsEnabled = animationsEnabled;
        this._themeMode = themeMode;

        this._visible = false;
        this._categoryIndex = DEFAULT_CATEGORY_INDEX;
        this._recents = [...DEFAULT_RECENTS];
        this._searchQuery = '';
        this._currentEmojis = [];
        this._cellButtons = [];
        this._tabButtons = [];
        this._selectedIndex = 0;

        this._container = new St.BoxLayout({
            style_class: 'accentor-emoji-popup',
            orientation: Clutter.Orientation.VERTICAL,
            reactive: true,
            can_focus: false,
            visible: false,
        });

        this._buildChrome();

        Main.layoutManager.addTopChrome(this._container);

        this._interfaceSettings = new Gio.Settings({schema_id: INTERFACE_SCHEMA});
        this._colorSchemeHandlerId = this._interfaceSettings.connect(
            'changed::color-scheme',
            () => this._syncThemeClass()
        );
        this._syncThemeClass();
    }

    _buildChrome() {
        // --- Header: Android-style search bar pill + close button ---
        const header = new St.BoxLayout({
            style_class: 'accentor-emoji-header',
            orientation: Clutter.Orientation.HORIZONTAL,
            x_expand: true,
        });

        this._searchBox = new St.BoxLayout({
            style_class: 'accentor-emoji-search',
            orientation: Clutter.Orientation.HORIZONTAL,
            x_expand: true,
            y_align: Clutter.ActorAlign.CENTER,
        });

        this._searchLabel = new St.Label({
            text: '🔍 Taper pour chercher…',
            style_class: 'accentor-emoji-search-placeholder',
            x_expand: true,
            y_align: Clutter.ActorAlign.CENTER,
        });
        this._searchBox.add_child(this._searchLabel);

        const closeBtn = new St.Button({
            style_class: 'accentor-emoji-close',
            label: '✕',
            reactive: true,
            track_hover: true,
            can_focus: false,
            y_align: Clutter.ActorAlign.CENTER,
        });
        closeBtn.connect('clicked', () => {
            this.hide();
            this._onClosed?.();
        });

        header.add_child(this._searchBox);
        header.add_child(closeBtn);
        this._container.add_child(header);

        // --- Category subtitle bar ---
        this._categoryLabel = new St.Label({
            text: EMOJI_CATEGORIES[this._categoryIndex].label,
            style_class: 'accentor-emoji-section',
        });
        this._container.add_child(this._categoryLabel);

        // --- Scrollable 8-column Emoji Grid ---
        this._scrollView = new St.ScrollView({
            style_class: 'accentor-emoji-scroll',
            hscrollbar_policy: St.PolicyType.NEVER,
            vscrollbar_policy: St.PolicyType.AUTOMATIC,
            overlay_scrollbars: true,
            x_expand: true,
            y_expand: true,
            reactive: true,
        });

        this._gridBox = new St.BoxLayout({
            style_class: 'accentor-emoji-grid',
            orientation: Clutter.Orientation.VERTICAL,
            x_expand: true,
        });
        this._scrollView.set_child(this._gridBox);
        this._container.add_child(this._scrollView);

        // --- Bottom Android-style Category Tab Bar ---
        const tabBar = new St.BoxLayout({
            style_class: 'accentor-emoji-tabs',
            orientation: Clutter.Orientation.HORIZONTAL,
            x_expand: true,
        });

        this._tabButtons = [];
        for (let i = 0; i < EMOJI_CATEGORIES.length; i++) {
            const cat = EMOJI_CATEGORIES[i];
            const tabBtn = new St.Button({
                style_class: 'accentor-emoji-tab',
                label: cat.icon,
                reactive: true,
                track_hover: true,
                can_focus: false,
                x_expand: true,
            });
            const catIdx = i;
            tabBtn.connect('clicked', () => {
                this._searchQuery = '';
                this._categoryIndex = catIdx;
                this._selectedIndex = 0;
                this._renderGrid();
            });
            this._tabButtons.push(tabBtn);
            tabBar.add_child(tabBtn);
        }
        this._container.add_child(tabBar);
    }

    setAnimationsEnabled(enabled) {
        this._animationsEnabled = Boolean(enabled);
    }

    setThemeMode(mode) {
        this._themeMode = mode === 'light' || mode === 'dark' ? mode : 'auto';
        this._syncThemeClass();
    }

    _shouldAnimate() {
        return this._animationsEnabled && St.Settings.get().enable_animations;
    }

    _syncThemeClass() {
        let isDark;
        if (this._themeMode === 'dark')
            isDark = true;
        else if (this._themeMode === 'light')
            isDark = false;
        else
            isDark = this._interfaceSettings.get_string('color-scheme') === 'prefer-dark';

        this._container.remove_style_class_name(isDark ? 'accentor-light' : 'accentor-dark');
        this._container.add_style_class_name(isDark ? 'accentor-dark' : 'accentor-light');
    }

    /**
     * Show the Android-style emoji board anchored near the text cursor.
     *
     * @param {number} x
     * @param {number} y
     * @param {number} w
     * @param {number} h
     */
    show(x, y, w, h) {
        this._searchQuery = '';
        this._selectedIndex = 0;
        this._renderGrid();

        this._container.remove_all_transitions();
        this._container.opacity = 0;
        this._container.show();

        const [, natWidth] = this._container.get_preferred_width(-1);
        const [, natHeight] = this._container.get_preferred_height(-1);

        const cursor = this._normalizeCursorRect(x, y, w, h);
        const monitors = Main.layoutManager.monitors.map(m => ({
            x: m.x,
            y: m.y,
            width: m.width,
            height: m.height,
        }));
        const fallbackRect = this._getFallbackRect();
        const scaleFactor = St.ThemeContext.get_for_stage(global.stage).scale_factor;

        const pos = computePopupPosition({
            cursor,
            popupSize: {width: natWidth, height: natHeight},
            monitors,
            fallbackRect,
            scaleFactor,
        });

        this._container.set_position(pos.x, pos.y);
        this._visible = true;

        if (this._shouldAnimate()) {
            const offset = pos.placement === 'below' ? -6 : 6;
            this._container.translation_y = offset;
            this._container.ease({
                opacity: 255,
                translation_y: 0,
                duration: ANIMATION_DURATION_MS,
                mode: Clutter.AnimationMode.EASE_OUT_QUAD,
            });
        } else {
            this._container.translation_y = 0;
            this._container.opacity = 255;
        }
    }

    hide() {
        this._visible = false;
        this._searchQuery = '';
        this._container.remove_all_transitions();

        if (!this._container.visible)
            return;

        if (this._shouldAnimate()) {
            this._container.ease({
                opacity: 0,
                duration: Math.round(ANIMATION_DURATION_MS * 0.7),
                mode: Clutter.AnimationMode.EASE_OUT_QUAD,
                onComplete: () => {
                    if (!this._visible)
                        this._container.hide();
                },
            });
        } else {
            this._container.hide();
        }
    }

    /**
     * Handle keyboard navigation and live search forwarded from the IBus engine.
     *
     * @param {string} action - 'left' | 'right' | 'up' | 'down' | 'return' | 'tab' | 'backspace' | 'char'
     * @param {string} [text]
     */
    handleKey(action, text = '') {
        if (!this._visible)
            return;

        if (action === 'left' || action === 'right' || action === 'up' || action === 'down') {
            if (this._currentEmojis.length === 0)
                return;
            const next = moveGridSelection(
                this._selectedIndex,
                this._currentEmojis.length,
                action,
                EMOJI_GRID_COLS
            );
            this._setSelectedIndex(next);
            return;
        }

        if (action === 'return') {
            const chosen = this._currentEmojis[this._selectedIndex];
            if (chosen)
                this._pickEmoji(chosen);
            return;
        }

        if (action === 'tab') {
            this._searchQuery = '';
            this._categoryIndex = (this._categoryIndex + 1) % EMOJI_CATEGORIES.length;
            this._selectedIndex = 0;
            this._renderGrid();
            return;
        }

        if (action === 'backspace') {
            if (this._searchQuery.length > 0) {
                this._searchQuery = this._searchQuery.slice(0, -1);
                this._selectedIndex = 0;
                this._renderGrid();
            }
            return;
        }

        if (action === 'char' && text) {
            this._searchQuery += text;
            this._selectedIndex = 0;
            this._renderGrid();
        }
    }

    _pickEmoji(emoji) {
        this._recents = updateRecents(this._recents, emoji);
        this._onEmojiPicked?.(emoji);
        if (this._categoryIndex === 0 && !this._searchQuery)
            this._renderGrid();
    }

    _renderGrid() {
        this._gridBox.destroy_all_children();
        this._cellButtons = [];

        const isSearching = this._searchQuery.trim().length > 0;
        if (isSearching) {
            this._searchLabel.text = `🔍 ${this._searchQuery}`;
            this._searchLabel.remove_style_class_name('accentor-emoji-search-placeholder');
            this._searchLabel.add_style_class_name('accentor-emoji-search-text');
            this._currentEmojis = searchEmojis(this._searchQuery);
            this._categoryLabel.text = this._currentEmojis.length > 0
                ? `Résultats (${this._currentEmojis.length})`
                : 'Aucun émoji trouvé';
        } else {
            this._searchLabel.text = '🔍 Taper pour chercher…';
            this._searchLabel.remove_style_class_name('accentor-emoji-search-text');
            this._searchLabel.add_style_class_name('accentor-emoji-search-placeholder');
            this._currentEmojis = getCategoryEmojis(this._categoryIndex, this._recents);
            this._categoryLabel.text = EMOJI_CATEGORIES[this._categoryIndex].label;
        }

        // Update active category tab styling
        for (let i = 0; i < this._tabButtons.length; i++) {
            const btn = this._tabButtons[i];
            if (!isSearching && i === this._categoryIndex)
                btn.add_style_class_name('accentor-emoji-tab-active');
            else
                btn.remove_style_class_name('accentor-emoji-tab-active');
        }

        if (this._currentEmojis.length === 0) {
            const emptyLabel = new St.Label({
                text: 'Essayez : rire, coeur, feu, ok, cafe…',
                style_class: 'accentor-emoji-empty',
                x_align: Clutter.ActorAlign.CENTER,
                x_expand: true,
            });
            this._gridBox.add_child(emptyLabel);
            return;
        }

        this._selectedIndex = Math.max(0, Math.min(this._selectedIndex, this._currentEmojis.length - 1));

        for (let rowStart = 0; rowStart < this._currentEmojis.length; rowStart += EMOJI_GRID_COLS) {
            const row = new St.BoxLayout({
                style_class: 'accentor-emoji-row',
                orientation: Clutter.Orientation.HORIZONTAL,
            });

            for (let col = 0; col < EMOJI_GRID_COLS; col++) {
                const idx = rowStart + col;
                if (idx >= this._currentEmojis.length)
                    break;
                const emoji = this._currentEmojis[idx];
                const btn = new St.Button({
                    style_class: idx === this._selectedIndex
                        ? 'accentor-emoji-cell accentor-emoji-cell-selected'
                        : 'accentor-emoji-cell',
                    label: emoji,
                    reactive: true,
                    track_hover: true,
                    can_focus: false,
                });
                const cellIndex = idx;
                btn.connect('clicked', () => {
                    this._setSelectedIndex(cellIndex);
                    this._pickEmoji(emoji);
                });
                this._cellButtons.push(btn);
                row.add_child(btn);
            }
            this._gridBox.add_child(row);
        }

        const vadj = this._scrollView.vadjustment;
        if (vadj)
            vadj.set_value(0);
    }

    _setSelectedIndex(nextIndex) {
        if (nextIndex < 0 || nextIndex >= this._cellButtons.length)
            return;
        if (this._cellButtons[this._selectedIndex])
            this._cellButtons[this._selectedIndex].remove_style_class_name('accentor-emoji-cell-selected');
        this._selectedIndex = nextIndex;
        const activeBtn = this._cellButtons[this._selectedIndex];
        activeBtn.add_style_class_name('accentor-emoji-cell-selected');

        // Keep highlighted row visible when navigating with Up/Down arrows.
        const vadj = this._scrollView.vadjustment;
        if (vadj) {
            const rowIdx = Math.floor(nextIndex / EMOJI_GRID_COLS);
            const approxRowHeight = 42;
            const top = rowIdx * approxRowHeight;
            const bottom = top + approxRowHeight;
            if (top < vadj.value)
                vadj.set_value(top);
            else if (bottom > vadj.value + vadj.page_size)
                vadj.set_value(Math.max(0, bottom - vadj.page_size));
        }
    }

    _normalizeCursorRect(x, y, w, h) {
        if (x < 0 && y < 0)
            return null;

        let rect = new Mtk.Rectangle({x, y, width: Math.max(0, w), height: Math.max(0, h)});
        const focusWindow = global.display.focus_window;
        if (!global.stage.key_focus && focusWindow &&
            typeof focusWindow.protocol_to_stage_rect === 'function') {
            rect = focusWindow.protocol_to_stage_rect(rect);
        }

        return {
            x: rect.x,
            y: rect.y,
            width: rect.width,
            height: rect.height,
        };
    }

    _getFallbackRect() {
        const focusWindow = global.display.focus_window;
        if (focusWindow) {
            const frame = focusWindow.get_frame_rect();
            return {x: frame.x, y: frame.y, width: frame.width, height: frame.height};
        }
        const monitor = Main.layoutManager.currentMonitor ?? Main.layoutManager.primaryMonitor;
        if (!monitor)
            return null;
        return {x: monitor.x, y: monitor.y, width: monitor.width, height: monitor.height};
    }

    destroy() {
        this._visible = false;
        if (this._interfaceSettings && this._colorSchemeHandlerId) {
            this._interfaceSettings.disconnect(this._colorSchemeHandlerId);
            this._colorSchemeHandlerId = 0;
        }
        this._interfaceSettings = null;

        if (this._container) {
            this._container.remove_all_transitions();
            Main.layoutManager.removeChrome(this._container);
            this._container.destroy();
            this._container = null;
        }
        this._cellButtons = [];
        this._tabButtons = [];
        this._onEmojiPicked = null;
        this._onClosed = null;
    }
}
