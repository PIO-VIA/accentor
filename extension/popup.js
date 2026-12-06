// SPDX-License-Identifier: GPL-3.0-or-later
// GNOME Shell 50 St/Clutter accent popup widget.

import Clutter from 'gi://Clutter';
import Gio from 'gi://Gio';
import Mtk from 'gi://Mtk';
import St from 'gi://St';

import * as Main from 'resource:///org/gnome/shell/ui/main.js';

import {computePopupPosition} from './positioning.js';

const ANIMATION_DURATION_MS = 110;
const INTERFACE_SCHEMA = 'org.gnome.desktop.interface';

export class AccentPopup {
    /**
     * @param {object} options
     * @param {(index: number) => void} options.onVariantClicked
     * @param {boolean} [options.animationsEnabled]
     */
    constructor({onVariantClicked, animationsEnabled = true, themeMode = 'auto'}) {
        this._onVariantClicked = onVariantClicked;
        this._animationsEnabled = animationsEnabled;
        this._themeMode = themeMode;
        this._items = [];
        this._selectedIndex = 0;
        this._visible = false;

        this._container = new St.BoxLayout({
            style_class: 'accentor-popup',
            orientation: Clutter.Orientation.HORIZONTAL,
            reactive: true,
            can_focus: false,
            visible: false,
        });

        Main.layoutManager.addTopChrome(this._container, {
            affectsInputRegion: true,
        });

        // Follow GNOME system light/dark color-scheme live.
        this._interfaceSettings = new Gio.Settings({schema_id: INTERFACE_SCHEMA});
        this._colorSchemeHandlerId = this._interfaceSettings.connect(
            'changed::color-scheme',
            () => this._syncThemeClass()
        );
        this._syncThemeClass();
    }

    setAnimationsEnabled(enabled) {
        this._animationsEnabled = Boolean(enabled);
    }

    /**
     * Set theme preference: 'auto' (follow system), 'light', or 'dark'.
     *
     * @param {string} mode
     */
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
     * Show variants anchored to cursor rect (or fallback position if absent/invalid).
     *
     * @param {string[]} variants
     * @param {number} selected
     * @param {number} x
     * @param {number} y
     * @param {number} w
     * @param {number} h
     */
    show(variants, selected, x, y, w, h) {
        if (!Array.isArray(variants) || variants.length === 0) {
            this.hide();
            return;
        }

        this._rebuildItems(variants, selected);
        this._container.remove_all_transitions();

        // Ensure layout calculates natural preferred size before positioning.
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
            const offset = pos.placement === 'below' ? -4 : 4;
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

    /**
     * Move highlight to the given variant index.
     *
     * @param {number} index
     */
    select(index) {
        if (!this._visible || index < 0 || index >= this._items.length)
            return;

        if (this._items[this._selectedIndex])
            this._items[this._selectedIndex].remove_style_class_name('accentor-item-selected');

        this._selectedIndex = index;
        this._items[this._selectedIndex].add_style_class_name('accentor-item-selected');
    }

    hide() {
        this._visible = false;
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

    _rebuildItems(variants, selected) {
        this._container.destroy_all_children();
        this._items = [];

        const clampedSelected = Math.min(Math.max(0, selected), variants.length - 1);
        this._selectedIndex = clampedSelected;

        for (let i = 0; i < variants.length; i++) {
            const cell = new St.BoxLayout({
                orientation: Clutter.Orientation.VERTICAL,
                x_align: Clutter.ActorAlign.CENTER,
                y_align: Clutter.ActorAlign.CENTER,
            });

            const charLabel = new St.Label({
                text: variants[i],
                style_class: 'accentor-char',
                x_align: Clutter.ActorAlign.CENTER,
            });
            const indexLabel = new St.Label({
                text: String(i + 1),
                style_class: 'accentor-index',
                x_align: Clutter.ActorAlign.CENTER,
            });

            cell.add_child(charLabel);
            cell.add_child(indexLabel);

            const button = new St.Button({
                style_class: i === clampedSelected
                    ? 'accentor-item accentor-item-selected'
                    : 'accentor-item',
                reactive: true,
                track_hover: true,
                can_focus: false,
                child: cell,
            });

            const variantIndex = i;
            button.connect('clicked', () => {
                this._onVariantClicked(variantIndex);
            });

            this._items.push(button);
            this._container.add_child(button);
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
        this._items = [];
        this._onVariantClicked = null;
    }
}
