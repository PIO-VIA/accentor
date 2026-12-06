// SPDX-License-Identifier: GPL-3.0-or-later
// GNOME Shell 50 extension entrypoint for accent-hold.
// Owns session D-Bus service io.github.pio_via.AccentHold.Popup and renders
// the cursor-anchored popup; all keyboard decisions remain in the IBus engine.

import Gio from 'gi://Gio';
import GLib from 'gi://GLib';

import {Extension} from 'resource:///org/gnome/shell/extensions/extension.js';

import {AccentPopup} from './popup.js';

const DBUS_BUS_NAME = 'io.github.pio_via.AccentHold.Popup';
const DBUS_OBJECT_PATH = '/io/github/pio_via/AccentHold/Popup';
const DBUS_INTERFACE_VERSION = 1;
const DBUS_XML_FILENAME = 'io.github.pio_via.AccentHold.Popup.xml';

/**
 * Load the shared D-Bus introspection XML bundled with the extension (or from repo data/dbus/).
 *
 * @param {string} extensionPath
 * @returns {string}
 */
function loadSharedDbusXml(extensionPath) {
    const candidates = [
        GLib.build_filenamev([extensionPath, 'dbus', DBUS_XML_FILENAME]),
        GLib.build_filenamev([extensionPath, '..', 'data', 'dbus', DBUS_XML_FILENAME]),
    ];

    for (const filePath of candidates) {
        const file = Gio.File.new_for_path(filePath);
        if (file.query_exists(null)) {
            const [, bytes] = file.load_contents(null);
            return new TextDecoder('utf-8').decode(bytes);
        }
    }

    throw new Error(`accent-hold: shared D-Bus XML not found (${DBUS_XML_FILENAME})`);
}

export default class AccentHoldExtension extends Extension {
    constructor(metadata) {
        super(metadata);
        this._popup = null;
        this._dbusImpl = null;
        this._busOwnerId = 0;
    }

    enable() {
        const dbusXml = loadSharedDbusXml(this.path);

        this._popup = new AccentPopup({
            onVariantClicked: index => {
                if (this._dbusImpl) {
                    this._dbusImpl.emit_signal(
                        'VariantClicked',
                        new GLib.Variant('(i)', [index])
                    );
                }
            },
        });

        const serviceImpl = {
            get InterfaceVersion() {
                return DBUS_INTERFACE_VERSION;
            },

            Show: (variants, selected, x, y, w, h) => {
                this._popup?.show(variants, selected, x, y, w, h);
            },

            Select: index => {
                this._popup?.select(index);
            },

            Hide: () => {
                this._popup?.hide();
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

    disable() {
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
    }
}
