![MaxPal Banner](assets/maxpal-banner.png)

# MaxPal (`v1.0.0`)

Native **PySide6** dockable AI Co-Pilot for **Autodesk 3ds Max (`2024 – 2027`)** — zero GPU VRAM overhead, Chat-First `<HANDOFF:SCRIPT>` smart routing, undoable `pymxs` script execution, renderer-aware 1-click starters, Viewport Vision, and local multi-chat history.

> **Support Development ($5+ on Gumroad):** MaxPal is open-source (GPL-3.0-or-later). If it saves you time in Autodesk 3ds Max, please consider picking it up for **$5+ on [Gumroad](https://pkrisppy.gumroad.com/l/skcwl)** — every purchase directly helps support ongoing maintenance and new free 3D tools.

Part of the **KP Labs** 3D AI Co-Pilot suite (`BlendPal`, `CinePal`, `HoudiPal`, `MayaPal`, `MaxPal`).

---

## Features

- **Native 3ds Max Dockable Panel (`PySide6` + `qtmax`):** Docks cleanly to the left or right of 3ds Max's main window or floats freely, inheriting 3ds Max's native dark Qt theme with Autodesk teal accents and HiDPI + **UI Text Size** (`100%–250%`) scaling.
- **10 Zero-VRAM AI Providers:** OpenRouter, OpenAI, Anthropic (Claude), Google Gemini, DeepSeek, Ollama (Local), Claude Code CLI, OpenAI Codex CLI, Antigravity CLI (`agy`), and Custom OpenAI-Compatible endpoints.
- **Chat-First Smart Routing (`Auto / Chat / Script`):** Answers conceptual and workflow questions cleanly in chat, and automatically hands off scene-building tasks to your dedicated Script model via `<HANDOFF:SCRIPT>`.
- **Single-Undo `pymxs` Script Runner:** Every AI-generated Python block executes inside one `pymxs.undo(True, "MaxPal AI Script")` block with automatic `rt.redrawViews()`, stdout/stderr capture, and 1-click **Auto-Fix** on tracebacks.
- **Multi-Renderer Aware:** Automatically detects your active 3ds Max renderer (**V-Ray**, **Chaos Corona**, **Arnold**, **ART / Physical**, **Redshift**, **Octane**, **Scanline**) and adapts scene context, prompts, and starters accordingly.
- **4 Deterministic 1-Click Starters:**
  - **Procedural Scatter:** 5×5 randomized grid of instances from your selection (or a ChamferBox) in a dedicated `MaxPal_Scatter` layer.
  - **3-Point Lighting:** Renderer-aware Key / Fill / Rim studio rig (`VRayLight` / `CoronaLight` / `Arnold_Light` / `TargetSpot`).
  - **Turntable Camera:** 50mm `Targetcamera` orbiting your selection 360° linearly over frames `0–120`.
  - **Lookdev Stage:** Studio floor + 18% neutral gray material (`VRayMtl` / `CoronaPhysicalMtl` / `ai_standard_surface` / `PhysicalMaterial`) + dome/sky light.
- **Viewport Vision & Idea Roller:** Attach a snapshot of your active viewport (`gw.getViewportDib()`) to any prompt, or roll 3 tailored 3ds Max ideas (ArchViz, Hard-Surface, Lookdev, Animation, FX).
- **100% Local Multi-Chat History:** Auto-saved atomically as JSON files in `<3ds Max plugcfg>/maxpal_chats/`.

---

## Installation

### Option 1 — 1-Click Installer (Recommended)
1. Extract the release folder anywhere on disk.
2. In 3ds Max (`2024 – 2027`), go to **Scripting → Run Script…** and choose `install_maxpal.py` (or drag-and-drop `install_maxpal.py` into the viewport).
3. MaxPal copies itself into your User Scripts directory, installs `maxpal_startup.py` into User Startup Scripts, adds the **MaxPal** menu (plus a `KP Labs → MaxPal` MacroScript for toolbars/hotkeys), and opens immediately.

### Option 2 — Manual Install
1. Copy the `maxpal/` folder into `%LOCALAPPDATA%\Autodesk\3dsMax\<YEAR> - 64bit\ENU\scripts\`.
2. Copy `maxpal_startup.py` into `%LOCALAPPDATA%\Autodesk\3dsMax\<YEAR> - 64bit\ENU\scripts\startup\`.
3. Restart 3ds Max and click **MaxPal → Open MaxPal** in the top menu bar.

---

## Headless Verification

```powershell
& "C:\Program Files\Autodesk\3ds Max 2027\3dsmaxbatch.exe" "tests\verify_maxpal.py" -v 4
```

Expected output in `%TEMP%\maxpal_verify_out.txt`: `MAXPAL_VERIFY_OK`.

---

## License

GNU General Public License v3.0 or later (`GPL-3.0-or-later`). See [LICENSE](LICENSE).
