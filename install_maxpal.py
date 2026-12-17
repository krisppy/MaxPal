"""1-Click Installer for MaxPal (Autodesk 3ds Max 2024 - 2027).

Run this file inside 3ds Max via:
  Scripting -> Run Script... -> select install_maxpal.py
(or drag-and-drop it into a 3ds Max viewport).

It copies the `maxpal` package into your 3ds Max User Scripts directory,
installs `maxpal_startup.py` into User Startup Scripts, adds the `MaxPal`
menu & `KP Labs` MacroScript, and opens MaxPal immediately.
"""

import os
import shutil
import sys


def install():
    import pymxs  # type: ignore

    rt = pymxs.runtime
    src_root = os.path.dirname(os.path.abspath(__file__))
    src_pkg = os.path.join(src_root, "maxpal")
    src_startup = os.path.join(src_root, "maxpal_startup.py")

    if not os.path.isdir(src_pkg):
        raise RuntimeError(f"Could not find 'maxpal' folder next to install_maxpal.py ({src_root})")

    user_scripts = str(rt.getDir(rt.Name("userScripts"))).strip()
    user_startup = str(rt.getDir(rt.Name("userStartupScripts"))).strip()
    os.makedirs(user_scripts, exist_ok=True)
    os.makedirs(user_startup, exist_ok=True)

    dst_pkg = os.path.join(user_scripts, "maxpal")
    if os.path.abspath(src_pkg) != os.path.abspath(dst_pkg):
        if os.path.isdir(dst_pkg):
            shutil.rmtree(dst_pkg)
        shutil.copytree(src_pkg, dst_pkg, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))

    if os.path.isfile(src_startup):
        shutil.copy2(src_startup, os.path.join(user_startup, "maxpal_startup.py"))

    if user_scripts not in sys.path:
        sys.path.insert(0, user_scripts)

    import maxpal

    maxpal.install_menu()
    maxpal.open_panel()
    rt.displayTempPrompt(f"MaxPal v{maxpal.__version__} installed and ready!", 5000)
    print(f"[MaxPal] Installed to {dst_pkg} and {user_startup}")


if __name__ == "__main__":
    install()
