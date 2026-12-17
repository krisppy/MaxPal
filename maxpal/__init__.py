"""MaxPal — Native PySide6 AI Co-Pilot for Autodesk 3ds Max (2024 - 2027)."""

import importlib
import sys

__version__ = "1.0.0"
APP_NAME = "MaxPal"
DOCK_OBJECT_NAME = "MaxPalDockWidget"

_dock = None
_panel = None


def reload_modules():
    """Hot-reload all MaxPal Python modules in dependency order."""
    main_win = _get_max_main_window()
    existing = _dock
    if existing is None and main_win is not None:
        try:
            from PySide6 import QtWidgets  # type: ignore

            existing = main_win.findChild(QtWidgets.QDockWidget, DOCK_OBJECT_NAME)
        except Exception:
            existing = None

    was_open = False
    if existing is not None:
        try:
            was_open = bool(existing.isVisible())
        except RuntimeError:
            was_open = False

    close_panel()

    module_names = (
        "maxpal.config",
        "maxpal.chat_history",
        "maxpal.api_client",
        "maxpal.prompts",
        "maxpal.context_max",
        "maxpal.executor",
        "maxpal.max_starters",
        "maxpal.ui_panel",
    )
    for name in module_names:
        mod = importlib.import_module(name)
        importlib.reload(mod)

    root_mod = sys.modules.get("maxpal")
    if root_mod is not None:
        importlib.reload(root_mod)
        if was_open:
            root_mod.open_panel()
    elif was_open:
        open_panel()

    try:
        import pymxs  # type: ignore

        pymxs.runtime.displayTempPrompt(f"{APP_NAME} v{__version__} modules reloaded.", 3000)
    except Exception:
        pass


def _get_max_main_window():
    """Return the QMainWindow for 3ds Max via qtmax (with QApplication fallback)."""
    try:
        import qtmax  # type: ignore

        win = qtmax.GetQMaxMainWindow()
        if win is not None:
            return win
    except Exception:
        pass
    try:
        from PySide6 import QtWidgets  # type: ignore

        for w in QtWidgets.QApplication.topLevelWidgets():
            if isinstance(w, QtWidgets.QMainWindow):
                return w
    except Exception:
        pass
    return None


def close_panel():
    """Shut down and close the dockable MaxPal panel."""
    global _dock, _panel
    if _panel is not None:
        try:
            _panel.shutdown()
        except Exception:
            pass
        _panel = None
    if _dock is not None:
        try:
            _dock.close()
            _dock.deleteLater()
        except Exception:
            pass
        _dock = None
    # Also clean up any surviving dock widget by objectName
    main_win = _get_max_main_window()
    if main_win is not None:
        try:
            from PySide6 import QtWidgets  # type: ignore

            for d in main_win.findChildren(QtWidgets.QDockWidget, DOCK_OBJECT_NAME):
                w = d.widget()
                if w is not None and hasattr(w, "shutdown"):
                    try:
                        w.shutdown()
                    except Exception:
                        pass
                d.close()
                d.deleteLater()
        except Exception:
            pass


def open_panel():
    """Open (or focus) the dockable MaxPal QDockWidget inside 3ds Max."""
    global _dock, _panel
    from PySide6 import QtCore, QtWidgets  # type: ignore
    from maxpal.ui_panel import MaxPalPanel

    main_win = _get_max_main_window()

    # Reuse existing dock if still alive
    if _dock is not None:
        try:
            _dock.show()
            _dock.raise_()
            _dock.activateWindow()
            return _dock
        except RuntimeError:
            _dock = None
            _panel = None

    # Clean up any stale dock widget with the same objectName
    if main_win is not None:
        existing = main_win.findChild(QtWidgets.QDockWidget, DOCK_OBJECT_NAME)
        if existing is not None:
            existing.close()
            existing.deleteLater()

    dock = QtWidgets.QDockWidget(APP_NAME, main_win)
    dock.setObjectName(DOCK_OBJECT_NAME)
    dock.setAllowedAreas(
        QtCore.Qt.LeftDockWidgetArea | QtCore.Qt.RightDockWidgetArea
    )
    dock.setFeatures(
        QtWidgets.QDockWidget.DockWidgetClosable
        | QtWidgets.QDockWidget.DockWidgetMovable
        | QtWidgets.QDockWidget.DockWidgetFloatable
    )

    panel = MaxPalPanel(dock)
    dock.setWidget(panel)
    dock.setMinimumWidth(360)

    def _on_destroyed(*_args):
        global _dock, _panel
        try:
            panel.shutdown()
        except Exception:
            pass
        if _panel is panel:
            _panel = None
        if _dock is dock:
            _dock = None

    dock.destroyed.connect(_on_destroyed)

    if main_win is not None:
        main_win.addDockWidget(QtCore.Qt.RightDockWidgetArea, dock)
        dock.setFloating(True)
        dock.resize(520, 780)
        # Center-right relative to 3ds Max main window
        try:
            geo = main_win.geometry()
            x = max(geo.x() + 40, geo.x() + geo.width() - 560)
            y = max(geo.y() + 60, geo.y() + 90)
            dock.move(x, y)
        except Exception:
            pass
    else:
        dock.resize(520, 780)

    dock.show()
    dock.raise_()
    _dock = dock
    _panel = panel
    return dock


def register_macroscript():
    """Register a 3ds Max MacroScript so MaxPal can be added to toolbars, menus, or hotkeys."""
    try:
        import pymxs  # type: ignore

        rt = pymxs.runtime
        mxs_code = (
            'macroScript MaxPal_Open\n'
            '    category:"KP Labs"\n'
            '    buttonText:"MaxPal"\n'
            '    toolTip:"Open MaxPal AI Co-Pilot"\n'
            '(\n'
            '    on execute do (\n'
            '        python.Execute "import maxpal; maxpal.open_panel()"\n'
            '    )\n'
            ')\n'
            'macroScript MaxPal_Reload\n'
            '    category:"KP Labs"\n'
            '    buttonText:"Reload MaxPal"\n'
            '    toolTip:"Hot-reload MaxPal Python modules"\n'
            '(\n'
            '    on execute do (\n'
            '        python.Execute "import maxpal; maxpal.reload_modules()"\n'
            '    )\n'
            ')\n'
        )
        rt.execute(mxs_code)
        return True
    except Exception:
        return False


def install_menu():
    """Add a 'MaxPal' menu to 3ds Max's main Qt menu bar (plus MacroScript registration)."""
    register_macroscript()
    try:
        main_win = _get_max_main_window()
        if main_win is None:
            return False
        menu_bar = main_win.menuBar()
        if menu_bar is None:
            return False

        # Avoid duplicate menu entries
        for act in menu_bar.actions():
            if act.text().replace("&", "") == APP_NAME:
                menu_bar.removeAction(act)

        menu = menu_bar.addMenu(APP_NAME)
        act_open = menu.addAction("Open MaxPal")
        act_open.triggered.connect(lambda: open_panel())
        act_reload = menu.addAction("Reload Modules (dev)")
        act_reload.triggered.connect(lambda: reload_modules())
        return True
    except Exception:
        return False
