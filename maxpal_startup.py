"""Auto-startup script for MaxPal inside Autodesk 3ds Max (2024 - 2027).

Place this file in your 3ds Max user startup scripts folder, e.g.:
  %LOCALAPPDATA%\\Autodesk\\3dsMax\\2027 - 64bit\\ENU\\scripts\\startup\\maxpal_startup.py

It adds the MaxPal package directory to sys.path and registers the 'MaxPal' menu
and 'KP Labs' MacroScript on startup without blocking 3ds Max launch.
"""

import os
import sys


def _bootstrap():
    # Look for 'maxpal' package in the parent userScripts folder (or optional MAXPAL_SRC_DIR env)
    candidates = []
    env_dir = os.environ.get("MAXPAL_SRC_DIR", "").strip()
    if env_dir:
        candidates.append(env_dir)

    here = os.path.dirname(os.path.abspath(__file__))
    candidates.append(os.path.dirname(here))  # .../ENU/scripts

    try:
        import pymxs  # type: ignore

        rt = pymxs.runtime
        user_scripts = str(rt.getDir(rt.Name("userScripts")) or "").strip()
        if user_scripts:
            candidates.append(user_scripts)
    except Exception:
        pass

    for path in candidates:
        if path and os.path.isdir(os.path.join(path, "maxpal")) and path not in sys.path:
            sys.path.insert(0, path)

    try:
        import maxpal

        # Defer menu install slightly so 3ds Max's main QMainWindow menuBar is ready
        try:
            from PySide6 import QtCore  # type: ignore

            QtCore.QTimer.singleShot(1500, maxpal.install_menu)
        except Exception:
            maxpal.install_menu()
    except Exception as exc:
        print(f"[MaxPal] Startup skipped: {exc}")


_bootstrap()
