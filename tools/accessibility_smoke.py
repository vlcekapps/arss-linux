#!/usr/bin/env python3
"""Launch ARSS and assert its essential AT-SPI contract.

Run this inside the graphical user session.  It deliberately uses temporary XDG
directories, does no network work and terminates the child application after
the accessibility tree is inspected.
"""

from __future__ import annotations

import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

import gi

gi.require_version("Atspi", "2.0")
from gi.repository import Atspi, GLib  # noqa: E402


PROJECT = Path(__file__).resolve().parent.parent


def children(node: Atspi.Accessible) -> list[Atspi.Accessible]:
    result: list[Atspi.Accessible] = []
    try:
        count = node.get_child_count()
    except GLib.Error:
        return result
    for index in range(count):
        try:
            child = node.get_child_at_index(index)
        except GLib.Error:
            continue
        if child is not None:
            result.append(child)
    return result


def walk(root: Atspi.Accessible) -> list[Atspi.Accessible]:
    found: list[Atspi.Accessible] = []
    seen: set[Atspi.Accessible] = set()
    pending = [root]
    while pending and len(found) < 2_000:
        current = pending.pop()
        if current in seen:
            continue
        seen.add(current)
        found.append(current)
        pending.extend(reversed(children(current)))
    return found


def safe_name(node: Atspi.Accessible) -> str:
    try:
        return node.get_name() or ""
    except GLib.Error:
        return ""


def safe_role(node: Atspi.Accessible) -> Atspi.Role:
    try:
        return node.get_role()
    except GLib.Error:
        return Atspi.Role.INVALID


def safe_description(node: Atspi.Accessible) -> str:
    try:
        return node.get_description() or ""
    except GLib.Error:
        return ""


def safe_action_count(node: Atspi.Accessible) -> int:
    try:
        return node.get_n_actions()
    except GLib.Error:
        return 0


def selected_value_text(node: Atspi.Accessible) -> str:
    """Return the human-readable value exposed by a selection control."""

    # Modern GTK exports GtkDropDown's selected string as VALUE_TEXT.  This is
    # the primary AT-SPI representation consumed by Orca; retain the selection
    # interface below for older toolkit versions and other native controls.
    try:
        value = node.get_value_iface()
        if value is not None:
            text = (value.get_text() or "").strip()
            if text:
                return text
    except (GLib.Error, AttributeError):
        pass

    try:
        selection = node.get_selection_iface()
        child = (
            selection.get_selected_child(0)
            if selection is not None
            and selection.get_n_selected_children() == 1
            else None
        )
    except GLib.Error:
        child = None
    if child is not None:
        name = safe_name(child).strip()
        if name:
            return name
        nested_name = next(
            (
                safe_name(descendant).strip()
                for descendant in walk(child)[1:]
                if safe_name(descendant).strip()
            ),
            "",
        )
        if nested_name:
            return nested_name

    # GtkDropDown uses a GtkLabel inside its closed button to present the
    # selected item.  GTK's AT-SPI backend exposes that visible text child even
    # on releases where neither Value nor Selection is registered on the
    # COMBO_BOX itself.  This is the same native tree available to Orca.
    for descendant in walk(node)[1:]:
        if safe_role(descendant) not in {Atspi.Role.LABEL, Atspi.Role.TEXT}:
            continue
        name = safe_name(descendant).strip()
        if not name:
            continue
        try:
            states = descendant.get_state_set()
            if not states.contains(Atspi.StateType.SHOWING):
                continue
        except GLib.Error:
            continue
        return name
    return ""


def is_native_menu_button_wrapper(
    node: Atspi.Accessible,
    name: str,
    role: Atspi.Role,
    has_popup: bool,
    actions: int,
) -> bool:
    """Accept only the named GTK wrapper around an actionable MenuButton child."""

    if (
        role is not Atspi.Role.PUSH_BUTTON
        or not has_popup
        or actions > 0
        or not (
            name
            in {
                "RSS options",
                "Podcast options",
                "Možnosti RSS",
                "Možnosti podcastů",
            }
            or name.startswith("Options: ")
            or name.startswith("Možnosti: ")
            or name.startswith(("Country, ", "Země, ", "Station, ", "Stanice, "))
        )
    ):
        return False
    return any(
        safe_name(descendant).strip() == name
        and safe_role(descendant)
        in {Atspi.Role.PUSH_BUTTON_MENU, Atspi.Role.TOGGLE_BUTTON}
        and safe_action_count(descendant) > 0
        for descendant in walk(node)[1:]
    )


def find_application() -> Atspi.Accessible | None:
    desktop = Atspi.get_desktop(0)
    for application in children(desktop):
        nodes = walk(application)
        if any(safe_role(node) is Atspi.Role.FRAME and safe_name(node) == "ARSS" for node in nodes):
            return application
    return None


def inspect(application: Atspi.Accessible) -> None:
    nodes = walk(application)
    by_role: dict[Atspi.Role, list[Atspi.Accessible]] = {}
    for node in nodes:
        by_role.setdefault(safe_role(node), []).append(node)

    tabs = by_role.get(Atspi.Role.PAGE_TAB, [])
    tab_names = {safe_name(tab) for tab in tabs}
    if len(tabs) != 4:
        raise AssertionError(f"Expected four tabs, got {len(tabs)}: {tab_names}")
    expected_english = {"RSS", "Podcasts", "TV guide", "Settings"}
    expected_czech = {"RSS", "Podcasty", "TV program", "Nastavení"}
    if frozenset(tab_names) not in {
        frozenset(expected_english),
        frozenset(expected_czech),
    }:
        raise AssertionError(f"Main tabs are missing or unnamed: {tab_names}")
    selected_tabs: list[str] = []
    focused_tabs: list[str] = []
    not_focusable: list[str] = []
    for tab in tabs:
        name = safe_name(tab)
        try:
            states = tab.get_state_set()
            if states.contains(Atspi.StateType.SELECTED):
                selected_tabs.append(name)
            if states.contains(Atspi.StateType.FOCUSED):
                focused_tabs.append(name)
            if not states.contains(Atspi.StateType.FOCUSABLE):
                not_focusable.append(name)
        except GLib.Error:
            not_focusable.append(name)
    if not_focusable:
        raise AssertionError(
            f"Every main tab must be keyboard focusable: {not_focusable}"
        )
    if selected_tabs != ["RSS"]:
        raise AssertionError(
            f"The initial RSS tab must be the only selected tab: {selected_tabs}"
        )
    if focused_tabs != ["RSS"]:
        raise AssertionError(
            "The named RSS tab must receive initial keyboard/Orca focus; "
            f"focused tabs: {focused_tabs}"
        )
    headings = by_role.get(Atspi.Role.HEADING, [])
    heading_names = {safe_name(item) for item in headings}
    if len(headings) != 1 or not heading_names.intersection({"RSS feeds", "RSS kanály"}):
        raise AssertionError(
            "Only the selected page heading must be exposed; "
            f"got {len(headings)} headings: {heading_names}"
        )
    entries = by_role.get(Atspi.Role.ENTRY, [])
    if not any("RSS" in safe_name(entry) for entry in entries):
        raise AssertionError("The RSS filter entry has no accessible name")
    buttons = by_role.get(Atspi.Role.PUSH_BUTTON, []) + by_role.get(Atspi.Role.PUSH_BUTTON_MENU, [])
    if len(buttons) < 5:
        raise AssertionError(f"Too few keyboard actions are exposed: {len(buttons)}")


def synthesize_key(keyval: int, text: str = "") -> bool:
    if Atspi.generate_keyboard_event(
        keyval,
        None,
        Atspi.KeySynthType.SYM,
    ):
        return True
    try:
        device = Atspi.DeviceA11yManager.try_new()
        if device is None:
            return False
        capabilities = device.get_capabilities()
        device.set_capabilities(
            capabilities | Atspi.DeviceCapability.KEYBOARD_SYNTH
        )
        device.notify_key(True, 0, keyval, 0, text)
        device.notify_key(False, 0, keyval, 0, text)
        # notify_key() reports whether an AT listener consumed the event, not
        # whether the compositor delivered it; callers verify the resulting
        # focus or popup state.
        return True
    except (GLib.Error, AttributeError):
        return False


def synthesize_enter() -> bool:
    return synthesize_key(0xFF0D, "\r")


def activate(node: Atspi.Accessible) -> None:
    try:
        actions = node.get_n_actions()
    except GLib.Error:
        actions = 0
    if actions < 1:
        try:
            has_popup = node.get_state_set().contains(Atspi.StateType.HAS_POPUP)
        except GLib.Error:
            has_popup = False
        if has_popup:
            ancestor: Atspi.Accessible | None = node
            while ancestor is not None and safe_role(ancestor) is not Atspi.Role.FRAME:
                try:
                    ancestor = ancestor.get_parent()
                except GLib.Error:
                    ancestor = None
            if ancestor is not None:
                try:
                    ancestor.grab_focus()
                except GLib.Error:
                    pass
                time.sleep(0.1)
            try:
                node.grab_focus()
            except GLib.Error:
                pass
            deadline = time.monotonic() + 1.0
            while time.monotonic() < deadline:
                try:
                    if node.get_state_set().contains(Atspi.StateType.FOCUSED):
                        break
                except GLib.Error:
                    break
                time.sleep(0.05)
            if synthesize_enter():
                return
        try:
            parent = node.get_parent()
            index = node.get_index_in_parent()
            if parent is not None and parent.is_selection() and parent.select_child(index):
                return
        except GLib.Error:
            pass
        ancestry: list[tuple[str, str, int, list[str], dict[str, str]]] = []
        current: Atspi.Accessible | None = node
        for _index in range(4):
            if current is None:
                break
            try:
                count = current.get_n_actions()
            except GLib.Error:
                count = 0
            try:
                states = [str(state) for state in current.get_state_set().get_states()]
                attributes = dict(current.get_attributes())
            except GLib.Error:
                states = []
                attributes = {}
            ancestry.append(
                (str(safe_role(current)), safe_name(current), count, states, attributes)
            )
            try:
                current = current.get_parent()
            except GLib.Error:
                break
        raise AssertionError(
            f"{safe_name(node)!r} has no accessible action: {ancestry}"
        )
    if not node.do_action(0):
        raise AssertionError(f"Accessible action failed for {safe_name(node)!r}")


def click(node: Atspi.Accessible) -> None:
    try:
        bounds = node.get_extents(Atspi.CoordType.SCREEN)
    except GLib.Error as error:
        raise AssertionError(f"Cannot locate {safe_name(node)!r}") from error
    if bounds.width <= 0 or bounds.height <= 0:
        raise AssertionError(f"{safe_name(node)!r} has no clickable bounds")
    if not Atspi.generate_mouse_event(
        bounds.x + bounds.width // 2,
        bounds.y + bounds.height // 2,
        "b1c",
    ):
        raise AssertionError(f"Pointer activation failed for {safe_name(node)!r}")


def open_popup(
    application: Atspi.Accessible,
    button: Atspi.Accessible,
    predicate,
) -> list[Atspi.Accessible]:
    """Try the real keyboard path, with an X11 pointer fallback for CI."""

    activate(button)
    try:
        return wait_until(application, predicate, timeout=1.0)
    except AssertionError:
        # Some nested test sessions deny synthesized keyboard input even over
        # Xwayland. The deterministic unit test covers Enter/Space directly;
        # this fallback still verifies the resulting AT-SPI menu structure.
        click(button)
        return wait_until(application, predicate)


def wait_until(
    application: Atspi.Accessible,
    predicate,
    *,
    timeout: float = 5.0,
) -> list[Atspi.Accessible]:
    deadline = time.monotonic() + timeout
    latest: list[Atspi.Accessible] = []
    while time.monotonic() < deadline:
        latest = walk(application)
        if predicate(latest):
            return latest
        time.sleep(0.05)
    raise AssertionError("The expected accessibility state did not appear")


def is_native_list_item(node: Atspi.Accessible) -> bool:
    if safe_role(node) is not Atspi.Role.LIST_ITEM:
        return False
    try:
        parent = node.get_parent()
    except GLib.Error:
        return False
    return (
        parent is not None
        and safe_role(parent) is Atspi.Role.LIST
        and bool(safe_name(parent).strip())
    )


def is_native_dropdown_display_proxy(node: Atspi.Accessible) -> bool:
    """Recognize GtkDropDown's selected-item renderer, not a tab stop."""

    # GTK's private GtkListItemWidget renderer is GENERIC/PANEL and inherits
    # FOCUSABLE even though GtkDropDown.grab_focus() targets the toggle button.
    # Keep this exception tied to that exact native ancestor chain.
    if (
        safe_role(node) is not Atspi.Role.PANEL
        or safe_name(node).strip()
        or safe_action_count(node) != 1
    ):
        return False
    try:
        states = node.get_state_set()
        if (
            not states.contains(Atspi.StateType.FOCUSABLE)
            or not states.contains(Atspi.StateType.SHOWING)
            or states.contains(Atspi.StateType.FOCUSED)
        ):
            return False
        current = node.get_parent()
    except GLib.Error:
        return False

    display_children = children(node)
    if (
        len(display_children) != 1
        or safe_role(display_children[0]) is not Atspi.Role.PANEL
        or safe_name(display_children[0]).strip()
    ):
        return False

    toggle_name = ""
    for _depth in range(8):
        if current is None:
            return False
        role = safe_role(current)
        name = safe_name(current).strip()
        if role is Atspi.Role.PANEL:
            if toggle_name or name:
                return False
            try:
                panel_states = current.get_state_set()
                if (
                    panel_states.contains(Atspi.StateType.FOCUSABLE)
                    or not panel_states.contains(Atspi.StateType.SHOWING)
                ):
                    return False
            except GLib.Error:
                return False
        elif role is Atspi.Role.TOGGLE_BUTTON:
            if toggle_name or not name or safe_action_count(current) < 1:
                return False
            try:
                toggle_states = current.get_state_set()
                if not (
                    toggle_states.contains(Atspi.StateType.FOCUSABLE)
                    and toggle_states.contains(Atspi.StateType.SHOWING)
                ):
                    return False
            except GLib.Error:
                return False
            toggle_name = name
        elif role is Atspi.Role.COMBO_BOX:
            if not toggle_name or name != toggle_name:
                return False
            try:
                owner_states = current.get_state_set()
            except GLib.Error:
                return False
            return (
                owner_states.contains(Atspi.StateType.SHOWING)
                and owner_states.contains(Atspi.StateType.HAS_POPUP)
                and bool(selected_value_text(current))
            )
        else:
            return False
        try:
            current = current.get_parent()
        except GLib.Error:
            return False
    return False


def focus_node_diagnostics(node: Atspi.Accessible) -> dict[str, object]:
    """Describe a rejected focus node without relying on toolkit internals."""

    ancestry: list[dict[str, object]] = []
    current: Atspi.Accessible | None = node
    for _depth in range(10):
        if current is None:
            break
        try:
            states = current.get_state_set()
            state_flags = {
                name: states.contains(state)
                for name, state in {
                    "focusable": Atspi.StateType.FOCUSABLE,
                    "focused": Atspi.StateType.FOCUSED,
                    "showing": Atspi.StateType.SHOWING,
                    "visible": Atspi.StateType.VISIBLE,
                    "sensitive": Atspi.StateType.SENSITIVE,
                    "has_popup": Atspi.StateType.HAS_POPUP,
                }.items()
            }
            interfaces = {
                "actions": safe_action_count(current),
                "selection": current.is_selection(),
                "value": current.is_value(),
                "text": current.is_text(),
            }
            parent = current.get_parent()
        except GLib.Error:
            break
        ancestry.append(
            {
                "role": str(safe_role(current)),
                "name": safe_name(current),
                "states": state_flags,
                "interfaces": interfaces,
            }
        )
        current = parent
    return {
        "ancestry": ancestry,
        "children": [
            (str(safe_role(child)), safe_name(child))
            for child in children(node)
        ],
    }


def inspect_focus_contract(application: Atspi.Accessible) -> None:
    """Reject silent wrapper stops and controls without an operable interface."""

    forbidden_roles = {Atspi.Role.PANEL}
    action_roles = {
        Atspi.Role.PAGE_TAB,
        Atspi.Role.PUSH_BUTTON,
        Atspi.Role.PUSH_BUTTON_MENU,
        Atspi.Role.TOGGLE_BUTTON,
        Atspi.Role.CHECK_BOX,
        Atspi.Role.RADIO_BUTTON,
        Atspi.Role.MENU_ITEM,
        Atspi.Role.LINK,
    }
    value_roles = {Atspi.Role.SLIDER, Atspi.Role.SPIN_BUTTON}
    composite_roles = {
        Atspi.Role.COMBO_BOX,
        Atspi.Role.LIST,
        Atspi.Role.MENU,
        Atspi.Role.SWITCH,
    }
    text_roles = {
        Atspi.Role.ENTRY,
        Atspi.Role.LABEL,
        Atspi.Role.PASSWORD_TEXT,
        Atspi.Role.TEXT,
    }
    failures: list[tuple[str, str, str]] = []
    for node in walk(application):
        try:
            states = node.get_state_set()
            if not states.contains(
                Atspi.StateType.FOCUSABLE
            ) or not states.contains(Atspi.StateType.SHOWING):
                continue
            has_popup = states.contains(Atspi.StateType.HAS_POPUP)
        except GLib.Error:
            continue
        role = safe_role(node)
        name = safe_name(node).strip()
        if is_native_dropdown_display_proxy(node):
            continue
        if not name:
            failures.append((str(role), name, "missing name"))
            continue
        if role in forbidden_roles:
            failures.append((str(role), name, "focusable wrapper"))
            continue
        if role is Atspi.Role.LIST_ITEM:
            duplicate = False
            for descendant in walk(node)[1:]:
                try:
                    descendant_focusable = descendant.get_state_set().contains(
                        Atspi.StateType.FOCUSABLE
                    )
                except GLib.Error:
                    descendant_focusable = False
                if descendant_focusable and safe_name(descendant).strip() == name:
                    duplicate = True
                    break
            if duplicate:
                failures.append((str(role), name, "duplicate primary focus"))
                continue
        actions = safe_action_count(node)
        try:
            has_value = node.is_value()
        except GLib.Error:
            has_value = False
        try:
            has_text = node.is_text()
        except GLib.Error:
            has_text = False
        try:
            has_selection = node.is_selection()
        except GLib.Error:
            has_selection = False
        operable = (
            role in action_roles
            and actions > 0
            or role in value_roles
            and has_value
            or role in text_roles
            and has_text
            or role in composite_roles
            and (actions > 0 or has_value or has_selection)
            or is_native_list_item(node)
            or is_native_menu_button_wrapper(
                node,
                name,
                role,
                has_popup,
                actions,
            )
        )
        if not operable:
            failures.append((str(role), name, "no action/value/text interface"))
    if failures:
        rejected_nodes: list[dict[str, object]] = []
        for node in walk(application):
            if (
                safe_role(node) is not Atspi.Role.PANEL
                or safe_name(node).strip()
            ):
                continue
            try:
                states = node.get_state_set()
                if not (
                    states.contains(Atspi.StateType.FOCUSABLE)
                    and states.contains(Atspi.StateType.SHOWING)
                ):
                    continue
            except GLib.Error:
                continue
            rejected_nodes.append(focus_node_diagnostics(node))
        raise AssertionError(
            f"Invalid keyboard focus stops: {failures}; "
            f"unnamed panel diagnostics: {rejected_nodes}"
        )


def inspect_settings(application: Atspi.Accessible) -> None:
    nodes = walk(application)
    settings = next(
        (
            node
            for node in nodes
            if safe_role(node) is Atspi.Role.PAGE_TAB
            and safe_name(node) in {"Settings", "Nastavení"}
        ),
        None,
    )
    if settings is None:
        raise AssertionError("The Settings tab is missing")
    activate(settings)
    expected_headings = (
        {"Settings", "Common settings", "RSS settings", "Podcast settings", "About ARSS"},
        {"Nastavení", "Společná nastavení", "Nastavení RSS", "Nastavení podcastů", "O aplikaci ARSS"},
    )

    def settings_ready(current: list[Atspi.Accessible]) -> bool:
        names = [
            safe_name(node)
            for node in current
            if safe_role(node) is Atspi.Role.HEADING
        ]
        return len(names) == 5 and set(names) in expected_headings

    nodes = wait_until(application, settings_ready)
    headings = [node for node in nodes if safe_role(node) is Atspi.Role.HEADING]
    if len(headings) != 5:
        raise AssertionError(
            "Only five Settings headings should be exposed, got "
            f"{len(headings)}: {[safe_name(item) for item in headings]}"
        )
    for item in headings:
        try:
            attributes = item.get_attributes()
        except GLib.Error as error:
            raise AssertionError("A heading has no accessible attributes") from error
        if str(attributes.get("level", "")) not in {"1", "2"}:
            raise AssertionError(
                f"Heading {safe_name(item)!r} has no semantic level: {attributes}"
            )
    dropdowns = [node for node in nodes if safe_role(node) is Atspi.Role.COMBO_BOX]
    if len(dropdowns) != 3:
        raise AssertionError(f"Expected three Settings drop-downs, got {len(dropdowns)}")
    unnamed = [node for node in dropdowns if not safe_name(node).strip()]
    if unnamed:
        raise AssertionError(f"Settings contains {len(unnamed)} unnamed drop-downs")
    background_switches = [
        node
        for node in nodes
        if safe_role(node) is Atspi.Role.SWITCH
        and safe_name(node) in {"Background checks", "Kontroly na pozadí"}
    ]
    if len(background_switches) != 1:
        raise AssertionError(
            "Settings must expose one named background-check switch, got "
            f"{[(safe_name(node), str(safe_role(node))) for node in nodes if safe_role(node) is Atspi.Role.SWITCH]}"
        )
    background_switch = background_switches[0]
    try:
        focusable = background_switch.get_state_set().contains(
            Atspi.StateType.FOCUSABLE
        )
    except GLib.Error:
        focusable = False
    if not focusable or not safe_description(background_switch).strip():
        raise AssertionError(
            "The background-check switch must be focusable and have a description"
        )
    try:
        key_bindings = [
            background_switch.get_key_binding(index).strip()
            for index in range(background_switch.get_n_actions())
        ]
    except GLib.Error:
        key_bindings = []
    nonempty_bindings = [
        binding
        for binding in key_bindings
        if any(part.strip() for part in binding.split(";"))
    ]
    if nonempty_bindings:
        raise AssertionError(
            "The background-check switch must not expose an ambiguous "
            f"single-letter mnemonic: {nonempty_bindings}"
        )
    previews = [
        node
        for node in nodes
        if safe_role(node) is Atspi.Role.PUSH_BUTTON
        and safe_name(node)
        in {
            "Play RSS sound preview",
            "Play podcast sound preview",
            "Přehrát ukázku zvuku RSS",
            "Přehrát ukázku zvuku podcastů",
        }
    ]
    if previews:
        raise AssertionError(
            "Settings must not expose application-specific notification sound "
            f"preview buttons: {[safe_name(node) for node in previews]}"
        )
    expected_english = {
        "Application language",
        "Automatic RSS check",
        "Automatic podcast check",
    }
    expected_czech = {
        "Jazyk aplikace",
        "Automatická kontrola RSS",
        "Automatická kontrola podcastů",
    }
    names = {safe_name(control) for control in dropdowns}
    if names not in (expected_english, expected_czech):
        raise AssertionError(f"Settings controls have ambiguous names: {sorted(names)}")


def inspect_subscription_menu(application: Atspi.Accessible) -> None:
    expected_page_items = (
        {
            "Add address",
            "Search directory",
            "Import OPML",
            "Export OPML",
        },
        {
            "Přidat adresu",
            "Vyhledat v katalogu",
            "Importovat OPML",
            "Exportovat OPML",
        },
    )

    def menu_names(current: list[Atspi.Accessible]) -> list[str]:
        return [
            safe_name(node).strip()
            for node in current
            if safe_role(node) is Atspi.Role.MENU
        ]

    def includes_expected_page_items(
        current: list[Atspi.Accessible],
    ) -> bool:
        names = {
            safe_name(node)
            for node in current
            if safe_role(node) is Atspi.Role.MENU_ITEM
        }
        return any(
            expected.issubset(names)
            for expected in expected_page_items
        )

    nodes = walk(application)
    more_candidates = [
        node
        for node in nodes
        if safe_name(node) in {"RSS options", "Možnosti RSS"}
        and safe_role(node)
        in {
            Atspi.Role.PUSH_BUTTON,
            Atspi.Role.PUSH_BUTTON_MENU,
            Atspi.Role.TOGGLE_BUTTON,
        }
    ]
    more_button = max(
        more_candidates,
        key=safe_action_count,
        default=None,
    )
    if more_button is None:
        raise AssertionError("The named RSS options menu button is missing")
    nodes = open_popup(
        application,
        more_button,
        includes_expected_page_items,
    )
    rss_menu_names = menu_names(nodes)
    if safe_name(more_button) not in rss_menu_names:
        raise AssertionError(
            "The RSS options MENU itself must share its button's accessible "
            f"name; got {rss_menu_names}"
        )
    page_items = {
        safe_name(node)
        for node in nodes
        if safe_role(node) is Atspi.Role.MENU_ITEM
    }
    if not any(
        expected.issubset(page_items)
        for expected in expected_page_items
    ):
        raise AssertionError(f"The RSS options menu is incomplete: {page_items}")
    # Activating the actionable child of the native menu button again closes
    # its popover and restores access to the subscription-row Options button.
    activate(more_button)
    wait_until(
        application,
        lambda current: not any(
            safe_role(node) is Atspi.Role.MENU_ITEM
            and safe_name(node) in page_items
            for node in current
        ),
    )
    nodes = walk(application)
    candidates = [
        node
        for node in nodes
        if safe_role(node)
        in {Atspi.Role.PUSH_BUTTON, Atspi.Role.PUSH_BUTTON_MENU, Atspi.Role.TOGGLE_BUTTON}
        and (
            safe_name(node).startswith("Options: ")
            or safe_name(node).startswith("Možnosti: ")
        )
    ]
    menu_button = next(
        (node for node in candidates if safe_role(node) is Atspi.Role.TOGGLE_BUTTON),
        candidates[0] if candidates else None,
    )
    if menu_button is None:
        exposed_buttons = [
            (str(safe_role(node)), safe_name(node))
            for node in nodes
            if safe_role(node)
            in {Atspi.Role.PUSH_BUTTON, Atspi.Role.PUSH_BUTTON_MENU, Atspi.Role.MENU}
        ]
        raise AssertionError(
            "No named subscription Options menu button is exposed: "
            f"{exposed_buttons}"
        )
    try:
        nodes = open_popup(
            application,
            menu_button,
            lambda current: any(safe_role(node) is Atspi.Role.MENU for node in current)
            and len(
                [node for node in current if safe_role(node) is Atspi.Role.MENU_ITEM]
            )
            >= 5,
        )
    except AssertionError as error:
        exposed = [
            (str(safe_role(node)), safe_name(node))
            for node in walk(application)
            if safe_name(node).strip()
        ]
        raise AssertionError(f"Native subscription menu was not exposed: {exposed}") from error
    subscription_menu_names = menu_names(nodes)
    if safe_name(menu_button) not in subscription_menu_names:
        raise AssertionError(
            "The subscription MENU itself must share its button's accessible "
            f"name; got {subscription_menu_names}"
        )
    menu_items = [
        safe_name(node)
        for node in nodes
        if safe_role(node) is Atspi.Role.MENU_ITEM
    ]
    if any(not name.strip() for name in menu_items):
        def text_value(node: Atspi.Accessible) -> str:
            try:
                return node.get_text(0, -1) if node.is_text() else ""
            except GLib.Error:
                return ""

        def action_values(node: Atspi.Accessible) -> list[str]:
            try:
                return [node.get_action_name(index) for index in range(node.get_n_actions())]
            except GLib.Error:
                return []

        details = [
            (
                safe_name(node),
                text_value(node),
                action_values(node),
                [
                    (
                        str(safe_role(child)),
                        safe_name(child),
                        text_value(child),
                        action_values(child),
                    )
                    for child in walk(node)[1:]
                ],
            )
            for node in nodes
            if safe_role(node) is Atspi.Role.MENU_ITEM
        ]
        raise AssertionError(f"The subscription menu has unnamed items: {details}")
    # Opening a different page closes the native row popover; no synthetic
    # Escape event is needed and the test remains keyboard-layout independent.
    nodes = walk(application)
    podcast = next(
        node
        for node in nodes
        if safe_role(node) is Atspi.Role.PAGE_TAB
        and safe_name(node) in {"Podcasts", "Podcasty"}
    )
    activate(podcast)
    nodes = wait_until(
        application,
        lambda current: any(
            safe_role(node) is Atspi.Role.PAGE_TAB
            and safe_name(node) in {"Podcasts", "Podcasty"}
            and node.get_state_set().contains(Atspi.StateType.SELECTED)
            and node.get_state_set().contains(Atspi.StateType.FOCUSED)
            for node in current
        ),
    )
    nodes = wait_until(
        application,
        lambda current: any(
            safe_role(node) is Atspi.Role.HEADING
            and safe_name(node) in {"Podcasts", "Podcasty"}
            for node in current
        ),
    )
    podcast_candidates = [
        node
        for node in nodes
        if safe_name(node) in {"Podcast options", "Možnosti podcastů"}
        and safe_role(node)
        in {
            Atspi.Role.PUSH_BUTTON,
            Atspi.Role.PUSH_BUTTON_MENU,
            Atspi.Role.TOGGLE_BUTTON,
        }
    ]
    podcast_options = max(
        podcast_candidates,
        key=safe_action_count,
        default=None,
    )
    if podcast_options is None:
        raise AssertionError("The named Podcast options menu button is missing")
    nodes = open_popup(
        application,
        podcast_options,
        includes_expected_page_items,
    )
    podcast_menu_names = menu_names(nodes)
    if safe_name(podcast_options) not in podcast_menu_names:
        raise AssertionError(
            "The Podcast options MENU itself must share its button's accessible "
            f"name; got {podcast_menu_names}"
        )
    podcast_items = {
        safe_name(node)
        for node in nodes
        if safe_role(node) is Atspi.Role.MENU_ITEM
    }
    if not includes_expected_page_items(nodes):
        raise AssertionError(
            f"The Podcast options menu is incomplete: {podcast_items}"
        )


def inspect_invalid_form(application: Atspi.Accessible) -> None:
    nodes = walk(application)
    rss = next(
        node
        for node in nodes
        if safe_role(node) is Atspi.Role.PAGE_TAB and safe_name(node) == "RSS"
    )
    activate(rss)
    nodes = wait_until(
        application,
        lambda current: any(
            safe_role(node) is Atspi.Role.HEADING
            and safe_name(node) in {"RSS feeds", "RSS kanály"}
            for node in current
        ),
    )
    options_candidates = [
        node
        for node in nodes
        if safe_name(node) in {"RSS options", "Možnosti RSS"}
        and safe_role(node)
        in {
            Atspi.Role.PUSH_BUTTON,
            Atspi.Role.PUSH_BUTTON_MENU,
            Atspi.Role.TOGGLE_BUTTON,
        }
    ]
    options = max(
        options_candidates,
        key=safe_action_count,
        default=None,
    )
    if options is None:
        raise AssertionError("The RSS options menu button is missing")
    nodes = open_popup(
        application,
        options,
        lambda current: any(
            safe_role(node) is Atspi.Role.MENU_ITEM
            and safe_name(node) in {"Add address", "Přidat adresu"}
            for node in current
        ),
    )
    add = next(
        node
        for node in nodes
        if safe_role(node) is Atspi.Role.MENU_ITEM
        and safe_name(node) in {"Add address", "Přidat adresu"}
    )
    activate(add)
    nodes = wait_until(
        application,
        lambda current: any(
            safe_role(node) is Atspi.Role.HEADING
            and safe_name(node)
            in {"New RSS or Atom feed", "Nový RSS nebo Atom kanál"}
            for node in current
        ),
    )
    # GTK can expose the address as editable TEXT while the RSS filter in
    # the main window is an ENTRY. Match the actual field in both locales.
    form_entries = [
        node
        for node in nodes
        if safe_role(node) in {Atspi.Role.ENTRY, Atspi.Role.TEXT}
        and node.get_state_set().contains(Atspi.StateType.EDITABLE)
    ]
    address_names = {"Feed address", "Adresa feedu"}
    if not any(safe_name(node) in address_names for node in form_entries):
        raise AssertionError(
            "The Add address form has no named editable address field: "
            f"{[safe_name(node) for node in form_entries]}"
        )
    submit = next(
        (
            node
            for node in nodes
            if safe_role(node) is Atspi.Role.PUSH_BUTTON
            and safe_name(node) in {"Add", "Přidat"}
        ),
        None,
    )
    if submit is None:
        raise AssertionError("The form submit button is missing")
    activate(submit)

    def invalid_is_exposed(current: list[Atspi.Accessible]) -> bool:
        for node in current:
            if safe_role(node) not in {Atspi.Role.ENTRY, Atspi.Role.TEXT}:
                continue
            if safe_name(node) not in address_names:
                continue
            try:
                if node.get_state_set().contains(Atspi.StateType.INVALID_ENTRY):
                    return True
            except GLib.Error:
                pass
            try:
                attributes = node.get_attributes()
                if any(
                    "invalid" in str(key).casefold()
                    and str(value).casefold() not in {"", "false", "none"}
                    for key, value in attributes.items()
                ):
                    return True
            except GLib.Error:
                pass
        return False

    try:
        nodes = wait_until(application, invalid_is_exposed)
    except AssertionError as error:
        details = []
        for node in walk(application):
            if safe_role(node) not in {Atspi.Role.ENTRY, Atspi.Role.TEXT}:
                continue
            try:
                states = [str(state) for state in node.get_state_set().get_states()]
                attributes = dict(node.get_attributes())
            except GLib.Error:
                continue
            details.append((safe_name(node), states, attributes))
        raise AssertionError(f"Invalid input state was not exposed: {details}") from error
    nodes = wait_until(
        application,
        lambda current: any(
            safe_role(node) is Atspi.Role.STATUS_BAR and safe_name(node).strip()
            for node in current
        ),
    )
    statuses = [
        safe_name(node)
        for node in nodes
        if safe_role(node) is Atspi.Role.STATUS_BAR and safe_name(node).strip()
    ]
    if not statuses:
        raise AssertionError("Invalid input has no AT-visible textual explanation")


def guide_choice_button(nodes: list[Atspi.Accessible], labels: set[str]) -> Atspi.Accessible | None:
    return next((
        node for node in nodes
        if safe_name(node) in labels and safe_action_count(node) > 0
        and safe_role(node) in {
            Atspi.Role.TOGGLE_BUTTON, Atspi.Role.PUSH_BUTTON_MENU, Atspi.Role.PUSH_BUTTON,
        }
        and node.get_state_set().contains(Atspi.StateType.SENSITIVE)
    ), None)


def inspect_choice_menu(
    application: Atspi.Accessible, labels: set[str], count: int
) -> None:
    """Walking the guide menus must not report selected or unselected rows."""

    nodes = wait_until(application, lambda items: guide_choice_button(items, labels) is not None)
    button = guide_choice_button(nodes, labels)
    assert button is not None
    current = safe_name(button).split(", ", 1)[1]
    opened = open_popup(application, button, lambda items: any(
        safe_role(item) is Atspi.Role.MENU_ITEM
        and safe_name(item) == current
        and item.get_state_set().contains(Atspi.StateType.FOCUSED)
        for item in items
    ))
    choices = [item for item in opened if safe_role(item) is Atspi.Role.MENU_ITEM]
    names = {safe_name(item).strip() for item in choices}
    if len(choices) != count or len(names) != count or "" in names or current not in names:
        raise AssertionError(f"Expected {count} named guide choices, got {names}")
    for item in choices:
        states = item.get_state_set()
        if not safe_action_count(item) or any(
            states.contains(state) for state in (Atspi.StateType.SELECTABLE, Atspi.StateType.SELECTED)
        ):
            raise AssertionError(f"Guide choice is not a focus-only action: {safe_name(item)}")
    # Confirm the existing choice to leave the search fixture unchanged.
    activate(next(item for item in choices if safe_name(item) == current))
    wait_until(application, lambda items: not any(
        safe_role(item) is Atspi.Role.MENU_ITEM and safe_name(item) == current
        for item in items
    ))


def inspect_guide_fixture(environment: dict[str, str]) -> None:
    """Exercise the guide search through the real AT-SPI text interface."""

    process = subprocess.Popen(
        [sys.executable, str(PROJECT / "tools" / "accessibility_fixture_app.py")],
        cwd=PROJECT,
        env=environment,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    try:
        application = None
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline and process.poll() is None:
            application = find_application()
            if application is not None and any(
                safe_role(node) is Atspi.Role.HEADING
                and safe_name(node)
                in {"Television and radio guide", "Televizní a rozhlasový program"}
                for node in walk(application)
            ):
                break
            application = None
            time.sleep(0.1)
        if process.poll() is not None:
            output, error = process.communicate()
            raise RuntimeError(
                f"Guide accessibility fixture exited early ({process.returncode})\n{output}\n{error}"
            )
        if application is None:
            raise RuntimeError("The guide accessibility fixture did not appear")
        nodes = wait_until(
            application,
            lambda current: any(
                safe_role(node) is Atspi.Role.ENTRY
                and safe_name(node) in {"Search stations", "Hledat stanici"}
                and node.get_state_set().contains(Atspi.StateType.SENSITIVE)
                for node in current
            ),
        )
        search = next(
            node
            for node in nodes
            if safe_role(node) is Atspi.Role.ENTRY
            and safe_name(node) in {"Search stations", "Hledat stanici"}
        )
        inspect_choice_menu(application, {"Country, Czech Republic", "Země, Česká republika"}, 27)
        inspect_choice_menu(application, {"Station, Prima", "Stanice, Prima"}, 5)
        try:
            states = search.get_state_set()
            editable = search.is_editable_text()
            text_interface = search.is_text()
        except GLib.Error as error:
            raise AssertionError("Station search has no usable AT-SPI interfaces") from error
        if not (
            states.contains(Atspi.StateType.FOCUSABLE)
            and editable
            and text_interface
        ):
            raise AssertionError("Station search is not a focusable editable AT-SPI text control")
        editable_interface = search.get_editable_text_iface()
        text_interface = search.get_text_iface()
        if editable_interface is None or text_interface is None:
            raise AssertionError("Station search did not return its AT-SPI text interfaces")
        try:
            search.grab_focus()
        except GLib.Error:
            # A bare Xvfb session has no window manager to arbitrate global
            # focus.  The FOCUSABLE state above remains mandatory; the actual
            # release gate is the AT-SPI EditableText mutation and read-back.
            pass
        if not editable_interface.set_text_contents("sest"):
            raise AssertionError("AT-SPI could not edit the station search")
        if Atspi.Text.get_text(text_interface, 0, -1) != "sest":
            raise AssertionError("Station search did not expose its edited AT-SPI text")
        inspect_choice_menu(application, {"Station, Nova Sport 6", "Stanice, Nova Sport 6"}, 1)
        inspect_focus_contract(application)
    finally:
        process.terminate()
        try:
            _output, error = process.communicate(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            _output, error = process.communicate(timeout=5)
        if error.strip():
            print(error, file=sys.stderr)

def main() -> int:
    with tempfile.TemporaryDirectory(prefix="arss-atspi-") as temporary:
        environment = os.environ.copy()
        environment["XDG_DATA_HOME"] = str(Path(temporary) / "data")
        environment["XDG_CONFIG_HOME"] = str(Path(temporary) / "config")
        # AT-SPI's legacy key synthesizer cannot inject into a native Wayland
        # client.  Xwayland lets this smoke exercise the real Enter path while
        # the accessibility tree and production app remain toolkit-identical.
        if environment.get("DISPLAY"):
            environment["GDK_BACKEND"] = "x11"
            # Fedora 45 nightly's GTK 4.23/IBus X11 input context currently
            # recurses while constructing a text widget.  This process-local
            # fallback keeps the synthetic-key harness independent of that
            # X11-only stack bug; the normal Wayland application continues to
            # use the user's configured input method.
            environment["GTK_IM_MODULE"] = "gtk-im-context-simple"
        process = subprocess.Popen(
            [sys.executable, "-m", "arss"],
            cwd=PROJECT,
            env=environment,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        try:
            application = None
            deadline = time.monotonic() + 10
            while time.monotonic() < deadline and process.poll() is None:
                application = find_application()
                if application is not None:
                    break
                time.sleep(0.1)
            if process.poll() is not None:
                output, error = process.communicate()
                raise RuntimeError(f"ARSS exited early ({process.returncode})\n{output}\n{error}")
            if application is None:
                raise RuntimeError("ARSS did not appear in the AT-SPI tree")
            wait_until(
                application,
                lambda current: any(
                    safe_role(node) is Atspi.Role.PAGE_TAB
                    and safe_name(node) == "RSS"
                    and node.get_state_set().contains(
                        Atspi.StateType.FOCUSED
                    )
                    for node in current
                ),
                timeout=2.0,
            )
            inspect(application)
            inspect_focus_contract(application)
            inspect_subscription_menu(application)
            inspect_settings(application)
            inspect_invalid_form(application)
            inspect_focus_contract(application)
        finally:
            process.terminate()
            try:
                _output, error = process.communicate(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                _output, error = process.communicate(timeout=5)
            if error.strip():
                print(error, file=sys.stderr)
        inspect_guide_fixture(environment)
        print("AT-SPI smoke test passed")
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
