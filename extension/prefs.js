// SPDX-License-Identifier: GPL-3.0-or-later
// Libadwaita preferences window for the Accentor GNOME Shell extension.

import Adw from 'gi://Adw';
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import Gtk from 'gi://Gtk';

import {ExtensionPreferences} from 'resource:///org/gnome/Shell/Extensions/js/extensions/prefs.js';

const THEME_VALUES = ['auto', 'light', 'dark'];
const THEME_LABELS = ['Follow System', 'Light', 'Dark'];
const EMOJI_TRIGGER_VALUES = ['hold', 'tap'];
const EMOJI_TRIGGER_LABELS = ['Hold Key (Default)', 'Tap Key'];
const EMOJI_KEY_VALUES = ['alt_l', 'alt_r', 'ctrl_r', 'menu', 'f9', 'f12'];
const EMOJI_KEY_LABELS = [
    'Left Alt',
    'Right Alt / AltGr',
    'Right Ctrl',
    'Menu Key',
    'F9',
    'F12',
];
const FALLBACK_LANGUAGES = [
    {code: 'fr', label: 'Français (fr)'},
    {code: 'es', label: 'Español (es)'},
];

/**
 * Extract [meta].name from a language pack TOML file without external dependencies.
 *
 * @param {string} tomlText
 * @param {string} fallbackCode
 * @returns {string}
 */
function parsePackDisplayName(tomlText, fallbackCode) {
    const match = tomlText.match(/^\s*name\s*=\s*"([^"]+)"/m);
    const name = match ? match[1].trim() : fallbackCode;
    return `${name} (${fallbackCode})`;
}

/**
 * Discover installed and user TOML language packs from standard directories.
 *
 * @param {string} extensionPath
 * @returns {Array<{code: string, label: string}>}
 */
function discoverLanguageChoices(extensionPath) {
    const userDir = GLib.build_filenamev([GLib.get_user_config_dir(), 'accentor', 'languages']);
    const candidateDirs = [
        '/usr/share/accentor/languages',
        GLib.build_filenamev([extensionPath, '..', 'data', 'languages']),
        userDir,
    ];

    const byCode = new Map();
    for (const dirPath of candidateDirs) {
        const dir = Gio.File.new_for_path(dirPath);
        if (!dir.query_exists(null))
            continue;
        let enumerator;
        try {
            enumerator = dir.enumerate_children(
                'standard::name,standard::type',
                Gio.FileQueryInfoFlags.NONE,
                null
            );
            let info;
            while ((info = enumerator.next_file(null)) !== null) {
                const name = info.get_name();
                if (!name.endsWith('.toml'))
                    continue;
                const code = name.slice(0, -5);
                const file = dir.get_child(name);
                const [, bytes] = file.load_contents(null);
                const text = new TextDecoder('utf-8').decode(bytes);
                byCode.set(code, parsePackDisplayName(text, code));
            }
        } catch {
            // Ignore unreadable optional directories.
        } finally {
            enumerator?.close(null);
        }
    }

    if (byCode.size === 0)
        return FALLBACK_LANGUAGES;

    return Array.from(byCode.entries())
        .sort(([a], [b]) => a.localeCompare(b))
        .map(([code, label]) => ({code, label}));
}

export default class AccentorPreferences extends ExtensionPreferences {
    fillPreferencesWindow(window) {
        const settings = this.getSettings();
        const languages = discoverLanguageChoices(this.path);

        const page = new Adw.PreferencesPage({
            title: 'General',
            icon_name: 'preferences-desktop-keyboard-symbolic',
        });

        // --- Typing Behavior ---
        const typingGroup = new Adw.PreferencesGroup({
            title: 'Typing',
            description: 'Changes apply immediately without restarting the input engine.',
        });

        const holdRow = new Adw.SpinRow({
            title: 'Hold Threshold',
            subtitle: 'Milliseconds to hold a key before showing accent variants',
            adjustment: new Gtk.Adjustment({
                lower: 50,
                upper: 2000,
                step_increment: 25,
                page_increment: 100,
                value: settings.get_int('hold-ms'),
            }),
        });
        settings.bind('hold-ms', holdRow, 'value', Gio.SettingsBindFlags.DEFAULT);
        typingGroup.add(holdRow);

        const currentLang = settings.get_string('language');
        if (!languages.some(item => item.code === currentLang))
            languages.push({code: currentLang, label: currentLang});

        const langModel = Gtk.StringList.new(languages.map(item => item.label));
        const langRow = new Adw.ComboRow({
            title: 'Language Pack',
            subtitle: 'Active accent mapping (bundled or custom TOML pack)',
            model: langModel,
        });
        const initialLangIdx = Math.max(0, languages.findIndex(item => item.code === currentLang));
        langRow.selected = initialLangIdx;

        langRow.connect('notify::selected', () => {
            const chosen = languages[langRow.selected];
            if (chosen && settings.get_string('language') !== chosen.code)
                settings.set_string('language', chosen.code);
        });
        typingGroup.add(langRow);

        const userLangDir = GLib.build_filenamev([
            GLib.get_user_config_dir(),
            'accentor',
            'languages',
        ]);
        const customPacksRow = new Adw.ActionRow({
            title: 'Custom Language Packs',
            subtitle: `Drop .toml files in ${userLangDir}`,
        });
        typingGroup.add(customPacksRow);

        page.add(typingGroup);

        // --- Emoji Board ---
        const emojiGroup = new Adw.PreferencesGroup({
            title: 'Emoji Board',
            description: 'Open an Android-style emoji board anchored to the cursor.',
        });

        const emojiEnabledRow = new Adw.SwitchRow({
            title: 'Enable Emoji Board',
            subtitle: 'Enable the emoji grid trigger key',
        });
        settings.bind('emoji-enabled', emojiEnabledRow, 'active', Gio.SettingsBindFlags.DEFAULT);
        emojiGroup.add(emojiEnabledRow);

        const emojiKeyModel = Gtk.StringList.new(EMOJI_KEY_LABELS);
        const emojiKeyRow = new Adw.ComboRow({
            title: 'Trigger Key',
            subtitle: 'Choose which key opens or closes the emoji board',
            model: emojiKeyModel,
        });
        const initialKeyIdx = Math.max(
            0,
            EMOJI_KEY_VALUES.indexOf(settings.get_string('emoji-key'))
        );
        emojiKeyRow.selected = initialKeyIdx;
        emojiKeyRow.connect('notify::selected', () => {
            const chosen = EMOJI_KEY_VALUES[emojiKeyRow.selected] ?? 'alt_l';
            if (settings.get_string('emoji-key') !== chosen)
                settings.set_string('emoji-key', chosen);
        });
        emojiGroup.add(emojiKeyRow);

        const triggerModel = Gtk.StringList.new(EMOJI_TRIGGER_LABELS);
        const triggerRow = new Adw.ComboRow({
            title: 'Trigger Mode',
            subtitle: 'Hold the selected key (uses Hold Threshold) or tap it alone',
            model: triggerModel,
        });
        const initialTriggerIdx = Math.max(
            0,
            EMOJI_TRIGGER_VALUES.indexOf(settings.get_string('emoji-trigger'))
        );
        triggerRow.selected = initialTriggerIdx;
        triggerRow.connect('notify::selected', () => {
            const chosen = EMOJI_TRIGGER_VALUES[triggerRow.selected] ?? 'hold';
            if (settings.get_string('emoji-trigger') !== chosen)
                settings.set_string('emoji-trigger', chosen);
        });
        emojiGroup.add(triggerRow);

        page.add(emojiGroup);

        // --- Appearance ---
        const appearanceGroup = new Adw.PreferencesGroup({
            title: 'Popup Appearance',
        });

        const themeModel = Gtk.StringList.new(THEME_LABELS);
        const themeRow = new Adw.ComboRow({
            title: 'Color Theme',
            subtitle: 'Match GNOME color scheme or force light/dark style',
            model: themeModel,
        });
        const initialThemeIdx = Math.max(0, THEME_VALUES.indexOf(settings.get_string('theme')));
        themeRow.selected = initialThemeIdx;

        themeRow.connect('notify::selected', () => {
            const chosen = THEME_VALUES[themeRow.selected] ?? 'auto';
            if (settings.get_string('theme') !== chosen)
                settings.set_string('theme', chosen);
        });
        appearanceGroup.add(themeRow);

        const animRow = new Adw.SwitchRow({
            title: 'Popup Animations',
            subtitle: 'Smooth fade and slide transitions (also respects GNOME Reduce Animation)',
        });
        settings.bind('animations', animRow, 'active', Gio.SettingsBindFlags.DEFAULT);
        appearanceGroup.add(animRow);

        page.add(appearanceGroup);
        window.add(page);
    }
}
