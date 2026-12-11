// SPDX-License-Identifier: GPL-3.0-or-later
// GNOME Shell 50 extension entrypoint for Accentor.
// Owns session D-Bus service io.github.pio_via.Accentor.Popup and renders
// the cursor-anchored popup; all keyboard decisions remain in the IBus engine.

import Gio from 'gi://Gio';
import GLib from 'gi://GLib';

import {Extension} from 'resource:///org/gnome/shell/extensions/extension.js';

import {EmojiPopup} from './emoji_popup.js';
import {AccentPopup} from './popup.js';

const DBUS_BUS_NAME = 'io.github.pio_via.Accentor.Popup';
const DBUS_OBJECT_PATH = '/io/github/pio_via/Accentor/Popup';
const DBUS_INTERFACE_VERSION = 2;
const DBUS_XML_FILENAME = 'io.github.pio_via.Accentor.Popup.xml';

/**
 * Locate the shared D-Bus introspection XML bundled with the extension (or from repo data/dbus/).
 *
 * @param {string} extensionPath
 * @returns {Gio.File}
 */
function findSharedDbusXmlFile(extensionPath) {
    const candidates = [
        GLib.build_filenamev([extensionPath, 'dbus', DBUS_XML_FILENAME]),
        GLib.build_filenamev([extensionPath, '..', 'data', 'dbus', DBUS_XML_FILENAME]),
    ];

    for (const filePath of candidates) {
        const file = Gio.File.new_for_path(filePath);
        if (file.query_exists(null))
            return file;
    }

    throw new Error(`accentor: shared D-Bus XML not found (${DBUS_XML_FILENAME})`);
}

export default class AccentorExtension extends Extension {
    constructor(metadata) {
        super(metadata);
        this._popup = null;
        this._emojiPopup = null;
        this._dbusImpl = null;
        this._busOwnerId = 0;
        this._settings = null;
        this._settingsHandlers = [];
        this._cancellable = null;
    }

    enable() {
        const dbusXmlFile = findSharedDbusXmlFile(this.path);
        this._settings = this._tryGetSettings();
        this._cancellable = new Gio.Cancellable();

        const animationsEnabled = this._settings ? this._settings.get_boolean('animations') : true;
        const themeMode = this._settings ? this._settings.get_string('theme') : 'auto';

        this._popup = new AccentPopup({
            animationsEnabled,
            themeMode,
            onVariantClicked: index => {
                if (this._dbusImpl) {
                    this._dbusImpl.emit_signal(
                        'VariantClicked',
                        new GLib.Variant('(i)', [index])
                    );
                }
            },
        });

        this._emojiPopup = new EmojiPopup({
            animationsEnabled,
            themeMode,
            onEmojiPicked: emoji => {
                if (this._dbusImpl) {
                    this._dbusImpl.emit_signal(
                        'EmojiPicked',
                        new GLib.Variant('(s)', [emoji])
                    );
                }
            },
            onClosed: () => {
                if (this._dbusImpl)
                    this._dbusImpl.emit_signal('EmojiClosed', null);
            },
        });

        if (this._settings) {
            this._settingsHandlers.push(
                this._settings.connect('changed::animations', () => {
                    const enabled = this._settings.get_boolean('animations');
                    this._popup?.setAnimationsEnabled(enabled);
                    this._emojiPopup?.setAnimationsEnabled(enabled);
                }),
                this._settings.connect('changed::theme', () => {
                    const mode = this._settings.get_string('theme');
                    this._popup?.setThemeMode(mode);
                    this._emojiPopup?.setThemeMode(mode);
                })
            );
        }

        dbusXmlFile.load_contents_async(this._cancellable, (file, res) => {
            let bytes;
            try {
                [, bytes] = file.load_contents_finish(res);
            } catch {
                return;
            }
            if (!this._cancellable || this._cancellable.is_cancelled())
                return;

            const dbusXml = new TextDecoder('utf-8').decode(bytes);
            this._exportDbusService(dbusXml);
        });
    }

    _exportDbusService(dbusXml) {
        const serviceImpl = {
            get InterfaceVersion() {
                return DBUS_INTERFACE_VERSION;
            },

            Show: (variants, selected, x, y, w, h) => {
                this._emojiPopup?.hide();
                this._popup?.show(variants, selected, x, y, w, h);
            },

            Select: index => {
                this._popup?.select(index);
            },

            Hide: () => {
                this._popup?.hide();
            },

            ShowEmoji: (x, y, w, h) => {
                this._popup?.hide();
                this._emojiPopup?.show(x, y, w, h);
            },

            HideEmoji: () => {
                this._emojiPopup?.hide();
            },

            EmojiKey: (action, text) => {
                this._emojiPopup?.handleKey(action, text);
            },
        };

        this._dbusImpl = Gio.DBusExportedObject.wrapJSObject(dbusXml, serviceImpl);
        this._dbusImpl.export(Gio.DBus.session, DBUS_OBJECT_PATH);

        this._busOwnerId = Gio.bus_own_name(
            Gio.BusType.SESSION,
            DBUS_BUS_NAME,
            Gio.BusNameOwnerFlags.NONE,
            null,
            null,
            null
        );
    }

    _tryGetSettings() {
        try {
            return this.getSettings();
        } catch {
            return null;
        }
    }

    disable() {
        if (this._cancellable) {
            this._cancellable.cancel();
            this._cancellable = null;
        }

        if (this._settings) {
            for (const handlerId of this._settingsHandlers)
                this._settings.disconnect(handlerId);
            this._settingsHandlers = [];
            this._settings = null;
        }

        if (this._busOwnerId !== 0) {
            Gio.bus_unown_name(this._busOwnerId);
            this._busOwnerId = 0;
        }

        if (this._dbusImpl) {
            this._dbusImpl.unexport();
            this._dbusImpl = null;
        }

        if (this._popup) {
            this._popup.destroy();
            this._popup = null;
        }

        if (this._emojiPopup) {
            this._emojiPopup.destroy();
            this._emojiPopup = null;
        }
    }
}
