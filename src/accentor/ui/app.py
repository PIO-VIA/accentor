# SPDX-License-Identifier: GPL-3.0-or-later
"""Standalone GTK4 + libadwaita Language Manager and Preferences app for Accentor.

Works with or without the GNOME Shell extension enabled, and updates the live IBus
engine and GNOME Shell popup immediately via GSettings without restarting.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import gi

from accentor.constants import APP_ID, DEFAULT_HOLD_MS, DEFAULT_LANGUAGE, MAX_HOLD_MS, MIN_HOLD_MS
from accentor.engine.settings import _open_gsettings
from accentor.languages import LanguagePackError, user_languages_dir
from accentor.ui.language_manager import (
    LanguagePackSummary,
    create_user_language_pack,
    delete_user_language_pack,
    import_user_language_pack,
    list_language_summaries,
)

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
gi.require_version("Gio", "2.0")
from gi.repository import Adw, Gio, Gtk  # noqa: E402 - gi.require_version must precede import

_THEME_VALUES = ("auto", "light", "dark")
_THEME_LABELS = ("Follow System", "Light", "Dark")
_EMOJI_TRIGGER_VALUES = ("hold", "tap")
_EMOJI_TRIGGER_LABELS = ("Hold Key (Default)", "Tap Key")
_EMOJI_KEY_VALUES = ("alt_l", "alt_r", "ctrl_r", "menu", "f9", "f12")
_EMOJI_KEY_LABELS = (
    "Left Alt",
    "Right Alt / AltGr",
    "Right Ctrl",
    "Menu Key",
    "F9",
    "F12",
)


class AccentorPreferencesApp(Adw.Application):
    """Libadwaita application for choosing/managing Accentor languages and settings."""

    def __init__(self) -> None:
        super().__init__(
            application_id=APP_ID,
            flags=Gio.ApplicationFlags.DEFAULT_FLAGS,
        )
        self._window: Any = None
        self._settings: Any = _open_gsettings()
        self._active_language: str = self._read_initial_language()
        self._summaries: list[LanguagePackSummary] = []

        self._languages_group: Any = None
        self._language_rows: list[Any] = []
        self._preview_group: Any = None
        self._preview_rows: list[Any] = []

    def _read_initial_language(self) -> str:
        if self._settings is not None:
            configured = str(self._settings.get_string("language")).strip()
            if configured:
                return configured
        return DEFAULT_LANGUAGE

    def do_activate(self) -> None:
        """Create or present the main libadwaita preferences window."""
        if self._window is not None:
            self._window.present()
            return

        win = Adw.PreferencesWindow(
            application=self,
            title="Accentor",
            default_width=640,
            default_height=680,
            search_enabled=True,
        )
        self._window = win

        win.add(self._build_languages_page())
        win.add(self._build_settings_page())

        self._refresh_languages()
        if self._settings is None:
            self._toast("GSettings schema not compiled yet — run 'make install' to persist.")
        win.present()

    def _toast(self, message: str) -> None:
        if self._window is not None:
            self._window.add_toast(Adw.Toast.new(message))

    # --- Page 1: Languages ---

    def _build_languages_page(self) -> Any:
        page = Adw.PreferencesPage(
            title="Languages",
            icon_name="preferences-desktop-locale-symbolic",
        )

        self._languages_group = Adw.PreferencesGroup(
            title="Active Language",
            description=(
                "Select the language pack used when holding keys. "
                "Changes apply immediately without restarting Accentor."
            ),
        )
        page.add(self._languages_group)

        self._preview_group = Adw.PreferencesGroup(
            title="Key Variants Preview",
            description="Hold any letter below to display its numbered variants.",
        )
        page.add(self._preview_group)

        manage_group = Adw.PreferencesGroup(
            title="Custom Language Packs",
            description=f"User packs are stored in {user_languages_dir()}",
        )

        create_row = Adw.ActionRow(
            title="Create New Language Pack",
            subtitle="Define custom key → accent mappings directly in Accentor",
            activatable=True,
        )
        create_btn = Gtk.Button(
            label="Create…",
            valign=Gtk.Align.CENTER,
        )
        create_btn.add_css_class("suggested-action")
        create_btn.connect("clicked", lambda _btn: self._open_create_dialog())
        create_row.add_suffix(create_btn)
        create_row.set_activatable_widget(create_btn)
        manage_group.add(create_row)

        import_row = Adw.ActionRow(
            title="Import TOML Language Pack",
            subtitle="Validate and install an existing .toml file into your user directory",
            activatable=True,
        )
        import_btn = Gtk.Button(
            label="Import…",
            valign=Gtk.Align.CENTER,
        )
        import_btn.connect("clicked", lambda _btn: self._open_import_dialog())
        import_row.add_suffix(import_btn)
        import_row.set_activatable_widget(import_btn)
        manage_group.add(import_row)

        page.add(manage_group)
        return page

    def _refresh_languages(self) -> None:
        for row in self._language_rows:
            self._languages_group.remove(row)
        self._language_rows.clear()

        self._summaries = list_language_summaries()
        if self._summaries and not any(s.code == self._active_language for s in self._summaries):
            self._active_language = self._summaries[0].code

        radio_leader: Any = None
        for summary in self._summaries:
            badge = (
                "Custom override"
                if summary.overrides_builtin
                else ("Custom pack" if summary.is_user_pack else "Built-in")
            )
            row = Adw.ActionRow(
                title=f"{summary.name} ({summary.code})",
                subtitle=f"{badge} — {summary.preview}",
                activatable=True,
            )

            check = Gtk.CheckButton(valign=Gtk.Align.CENTER)
            if radio_leader is None:
                radio_leader = check
            else:
                check.set_group(radio_leader)
            check.set_active(summary.code == self._active_language)
            check.connect("toggled", self._on_language_toggled, summary.code)
            row.add_prefix(check)
            row.set_activatable_widget(check)

            if summary.is_user_pack:
                del_btn = Gtk.Button(
                    icon_name="user-trash-symbolic",
                    tooltip_text=f"Remove custom pack ({summary.code}.toml)",
                    valign=Gtk.Align.CENTER,
                )
                del_btn.add_css_class("flat")
                del_btn.connect("clicked", self._on_delete_pack_clicked, summary.code)
                row.add_suffix(del_btn)

            self._languages_group.add(row)
            self._language_rows.append(row)

        self._refresh_preview()

    def _refresh_preview(self) -> None:
        for row in self._preview_rows:
            self._preview_group.remove(row)
        self._preview_rows.clear()

        active = next((s for s in self._summaries if s.code == self._active_language), None)
        if active is None:
            return

        self._preview_group.set_description(
            f"Active pack: {active.name} ({active.code}) — press 1-9 or arrows after holding a key."
        )
        for base, variants in active.lowercase_mapping:
            numbered = "   ".join(f"{idx}:{ch}" for idx, ch in enumerate(variants, start=1))
            row = Adw.ActionRow(
                title=f"Hold  '{base}'",
                subtitle=numbered,
            )
            self._preview_group.add(row)
            self._preview_rows.append(row)

    def _select_language(self, code: str) -> None:
        self._active_language = code
        if self._settings is not None and self._settings.get_string("language") != code:
            self._settings.set_string("language", code)
        self._refresh_preview()
        active = next((s for s in self._summaries if s.code == code), None)
        if active is not None:
            self._toast(f"Active language switched to {active.name} ({active.code})")

    def _on_language_toggled(self, button: Any, code: str) -> None:
        if button.get_active() and code != self._active_language:
            self._select_language(code)

    def _on_delete_pack_clicked(self, _button: Any, code: str) -> None:
        try:
            removed = delete_user_language_pack(code)
        except LanguagePackError as exc:
            self._toast(str(exc))
            return
        if not removed:
            return
        self._refresh_languages()
        if not any(s.code == self._active_language for s in self._summaries):
            self._select_language(DEFAULT_LANGUAGE)
        elif self._active_language == code:
            # Restored built-in pack if it was an override; re-trigger live reload.
            if self._settings is not None:
                self._settings.set_string("language", self._active_language)
            self._refresh_preview()
        self._toast(f"Removed custom language pack '{code}'")

    def _open_import_dialog(self) -> None:
        dialog = Gtk.FileDialog(title="Import Accentor Language Pack (.toml)")
        toml_filter = Gtk.FileFilter()
        toml_filter.set_name("TOML language packs (*.toml)")
        toml_filter.add_pattern("*.toml")
        filters = Gio.ListStore.new(Gtk.FileFilter)
        filters.append(toml_filter)
        dialog.set_filters(filters)
        dialog.open(self._window, None, self._on_import_dialog_done)

    def _on_import_dialog_done(self, dialog: Any, result: Any) -> None:
        try:
            gfile = dialog.open_finish(result)
        except Exception:
            return
        if gfile is None or gfile.get_path() is None:
            return
        try:
            pack, _dest = import_user_language_pack(Path(gfile.get_path()))
        except LanguagePackError as exc:
            self._toast(f"Invalid language pack: {exc}")
            return
        self._active_language = pack.code
        if self._settings is not None:
            self._settings.set_string("language", pack.code)
        self._refresh_languages()
        self._toast(f"Imported and activated {pack.name} ({pack.code})")

    def _open_create_dialog(self) -> None:
        dialog = Adw.Dialog(
            title="New Language Pack",
            content_width=460,
            content_height=460,
        )

        toolbar = Adw.ToolbarView()
        header = Adw.HeaderBar()
        cancel_btn = Gtk.Button(label="Cancel")
        cancel_btn.connect("clicked", lambda _b: dialog.close())
        header.pack_start(cancel_btn)

        save_btn = Gtk.Button(label="Save")
        save_btn.add_css_class("suggested-action")
        header.pack_end(save_btn)
        toolbar.add_top_bar(header)

        content = Gtk.Box(
            orientation=Gtk.Orientation.VERTICAL,
            spacing=12,
            margin_top=16,
            margin_bottom=16,
            margin_start=16,
            margin_end=16,
        )

        meta_group = Adw.PreferencesGroup()
        code_row = Adw.EntryRow(title="Language code (e.g. pl, nl, sv)")
        name_row = Adw.EntryRow(title="Display name (e.g. Polski)")
        meta_group.add(code_row)
        meta_group.add(name_row)
        content.append(meta_group)

        hint = Gtk.Label(
            label="Variants (one key per line, e.g. 'e = é è ê ë'):",
            xalign=0.0,
        )
        hint.add_css_class("dim-label")
        content.append(hint)

        text_view = Gtk.TextView(monospace=True, wrap_mode=Gtk.WrapMode.WORD_CHAR)
        text_view.get_buffer().set_text("a = à â\ne = é è ê ë\n")
        scrolled = Gtk.ScrolledWindow(
            min_content_height=150,
            vexpand=True,
            has_frame=True,
            child=text_view,
        )
        content.append(scrolled)

        error_label = Gtk.Label(label="", xalign=0.0, wrap=True, visible=False)
        error_label.add_css_class("error")
        content.append(error_label)

        def _on_save(_btn: Any) -> None:
            buf = text_view.get_buffer()
            raw_map = buf.get_text(buf.get_start_iter(), buf.get_end_iter(), False)
            try:
                pack, _dest = create_user_language_pack(
                    code=code_row.get_text(),
                    name=name_row.get_text(),
                    mapping_text=raw_map,
                )
            except LanguagePackError as exc:
                error_label.set_label(str(exc))
                error_label.set_visible(True)
                return
            dialog.close()
            self._active_language = pack.code
            if self._settings is not None:
                self._settings.set_string("language", pack.code)
            self._refresh_languages()
            self._toast(f"Created and activated {pack.name} ({pack.code})")

        save_btn.connect("clicked", _on_save)
        toolbar.set_content(content)
        dialog.set_child(toolbar)
        dialog.present(self._window)

    # --- Page 2: Settings ---

    def _build_settings_page(self) -> Any:
        page = Adw.PreferencesPage(
            title="Settings",
            icon_name="preferences-system-symbolic",
        )

        typing_group = Adw.PreferencesGroup(
            title="Typing Behavior",
            description="Applied live to the Accentor IBus engine.",
        )

        initial_hold = (
            self._settings.get_int("hold-ms") if self._settings is not None else DEFAULT_HOLD_MS
        )
        hold_row = Adw.SpinRow(
            title="Hold Threshold (ms)",
            subtitle="Duration to hold a key before showing the accent popup",
            adjustment=Gtk.Adjustment(
                lower=MIN_HOLD_MS,
                upper=MAX_HOLD_MS,
                step_increment=25,
                page_increment=100,
                value=initial_hold,
            ),
        )
        if self._settings is not None:
            self._settings.bind("hold-ms", hold_row, "value", Gio.SettingsBindFlags.DEFAULT)
        typing_group.add(hold_row)
        page.add(typing_group)

        emoji_group = Adw.PreferencesGroup(
            title="Emoji Board",
            description="Open an Android-style emoji board anchored to the cursor.",
        )

        emoji_enabled_row = Adw.SwitchRow(
            title="Enable Emoji Board",
            subtitle="Choose a key below to open or toggle the emoji board",
        )
        schema = self._settings.props.settings_schema if self._settings is not None else None
        if self._settings is not None and schema is not None and schema.has_key("emoji-enabled"):
            self._settings.bind(
                "emoji-enabled", emoji_enabled_row, "active", Gio.SettingsBindFlags.DEFAULT
            )
        else:
            emoji_enabled_row.set_active(True)
        emoji_group.add(emoji_enabled_row)

        emoji_key_row = Adw.ComboRow(
            title="Trigger Key",
            subtitle="Key used to open the emoji board (works in hold or tap mode)",
            model=Gtk.StringList.new(list(_EMOJI_KEY_LABELS)),
        )
        if self._settings is not None and schema is not None and schema.has_key("emoji-key"):
            current_key = self._settings.get_string("emoji-key")
            if current_key in _EMOJI_KEY_VALUES:
                emoji_key_row.set_selected(_EMOJI_KEY_VALUES.index(current_key))
            emoji_key_row.connect("notify::selected", self._on_emoji_key_changed)
        emoji_group.add(emoji_key_row)

        trigger_row = Adw.ComboRow(
            title="Trigger Mode",
            subtitle="Hold the chosen key (uses Hold Threshold) or tap it alone",
            model=Gtk.StringList.new(list(_EMOJI_TRIGGER_LABELS)),
        )
        if self._settings is not None and schema is not None and schema.has_key("emoji-trigger"):
            current_trigger = self._settings.get_string("emoji-trigger")
            if current_trigger in _EMOJI_TRIGGER_VALUES:
                trigger_row.set_selected(_EMOJI_TRIGGER_VALUES.index(current_trigger))
            trigger_row.connect("notify::selected", self._on_emoji_trigger_changed)
        emoji_group.add(trigger_row)
        page.add(emoji_group)

        appearance_group = Adw.PreferencesGroup(
            title="Popup Appearance",
            description="Applied live to the GNOME Shell extension popup.",
        )

        theme_row = Adw.ComboRow(
            title="Color Theme",
            subtitle="Follow GNOME dark/light preference or force one theme",
            model=Gtk.StringList.new(list(_THEME_LABELS)),
        )
        if self._settings is not None:
            current_theme = self._settings.get_string("theme")
            if current_theme in _THEME_VALUES:
                theme_row.set_selected(_THEME_VALUES.index(current_theme))
            theme_row.connect("notify::selected", self._on_theme_changed)
        appearance_group.add(theme_row)

        anim_row = Adw.SwitchRow(
            title="Popup Animations",
            subtitle="Smooth fade/slide transitions (respects GNOME Reduce Animation)",
        )
        if self._settings is not None:
            self._settings.bind("animations", anim_row, "active", Gio.SettingsBindFlags.DEFAULT)
        else:
            anim_row.set_active(True)
        appearance_group.add(anim_row)

        page.add(appearance_group)
        return page

    def _on_theme_changed(self, row: Any, _param: Any) -> None:
        if self._settings is None:
            return
        idx = int(row.get_selected())
        if 0 <= idx < len(_THEME_VALUES):
            chosen = _THEME_VALUES[idx]
            if self._settings.get_string("theme") != chosen:
                self._settings.set_string("theme", chosen)

    def _on_emoji_key_changed(self, row: Any, _param: Any) -> None:
        if self._settings is None:
            return
        idx = int(row.get_selected())
        if 0 <= idx < len(_EMOJI_KEY_VALUES):
            chosen = _EMOJI_KEY_VALUES[idx]
            if self._settings.get_string("emoji-key") != chosen:
                self._settings.set_string("emoji-key", chosen)

    def _on_emoji_trigger_changed(self, row: Any, _param: Any) -> None:
        if self._settings is None:
            return
        idx = int(row.get_selected())
        if 0 <= idx < len(_EMOJI_TRIGGER_VALUES):
            chosen = _EMOJI_TRIGGER_VALUES[idx]
            if self._settings.get_string("emoji-trigger") != chosen:
                self._settings.set_string("emoji-trigger", chosen)


def main(argv: list[str] | None = None) -> int:
    """Launch the standalone Accentor Preferences & Language Manager window."""
    app = AccentorPreferencesApp()
    return int(app.run(sys.argv if argv is None else [sys.argv[0], *argv]))


if __name__ == "__main__":
    raise SystemExit(main())
