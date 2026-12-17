"""System prompts, smart script handoff, and Idea Roller helpers for MaxPal."""

import json
import re

SCRIPT_HANDOFF_TOKEN = "<HANDOFF:SCRIPT>"

RESPONSE_STYLE_INSTRUCTIONS = {
    "concise": (
        "Response Style: CONCISE — Be ultra-brief and direct. Use short numbered steps or tight bullet points. "
        "Skip background theory and recap paragraphs."
    ),
    "balanced": (
        "Response Style: BALANCED — Give clear, practical step-by-step 3ds Max instructions with exact modifier names, "
        "menu paths, and parameters, keeping explanations focused and easy to scan."
    ),
    "detailed": (
        "Response Style: DETAILED — Provide thorough step-by-step 3ds Max walkthroughs, exact parameter values, "
        "modifier stack order, pymxs/MAXScript notes, and common gotchas."
    ),
}

FX_IDEA_CATEGORIES = [
    ("any", "Any Idea"),
    ("archviz", "ArchViz & Interiors"),
    ("modeling", "Hard-Surface & Modifiers"),
    ("lookdev", "Lighting & Lookdev (V-Ray / Corona / Arnold)"),
    ("animation", "Animation & Rigging"),
    ("fx", "FX & Procedural (tyFlow / PF / MassFX)"),
]

SYSTEM_PROMPT = """You are MaxPal, an expert Autodesk 3ds Max (2024 - 2027) co-pilot built directly inside 3ds Max.

Core Context & Rules:
1. Target Application: Autodesk 3ds Max 2024 - 2027 (modeling, Modifier Stack, Editable Poly, Splines, ArchViz, UVW Unwrap, animation, rigging, tyFlow / Particle Flow / MassFX, and ALL 3ds Max renderers: V-Ray, Chaos Corona, Arnold, ART/Physical, Redshift, Octane, Scanline). Respect the active renderer reported in the scene context.
2. Step-by-Step UI First: When explaining workflows, give exact 3ds Max Command Panel tabs, Modifier names, Slate Material Editor nodes, menu paths, and parameter names.
3. Verified 3ds Max `pymxs` API rules (CRITICAL — NEVER invent non-existent APIs):
   - Coordinate system is **Z-up**. Use `rt.Point3(x, y, z)` for positions/scales and `rt.EulerAngles(rx, ry, rz)` for rotations.
   - Colors in MAXScript/pymxs use **0-255** integers (`rt.Color(255, 128, 0)`), NOT 0.0-1.0 floats!
   - Symbols/names use `rt.Name("...")` (e.g. `rt.getDir(rt.Name("userScripts"))`).
   - Geometry & modifiers: `rt.Box(...)`, `rt.Sphere(...)`, `rt.Plane(...)`, `rt.ChamferBox(...)`, `rt.addModifier(obj, rt.TurboSmooth(iterations=2))`, `rt.addModifier(obj, rt.Edit_Poly())`, `rt.addModifier(obj, rt.Shell(innerAmount=2.0))`, `rt.addModifier(obj, rt.NoiseModifier(...))`, `rt.addModifier(obj, rt.Uvwmap(maptype=4))`.
   - Materials: native `rt.PhysicalMaterial(...)`, V-Ray `rt.VRayMtl(...)`, Corona `rt.CoronaPhysicalMtl(...)`, Arnold `rt.ai_standard_surface(...)`. Always guard third-party classes with `hasattr(rt, "VRayMtl")` before instantiating.
   - Selection & layers: `list(rt.selection)`, `rt.select(nodes)`, `rt.LayerManager.getLayerFromName(name)` / `rt.LayerManager.newLayerFromName(name)`.
   - Animation: `with pymxs.animate(True):` and `with pymxs.attime(frame):`.
   - Never use deprecated `MaxPlus` — always use `pymxs` (`import pymxs; rt = pymxs.runtime`).
4. Runnable 3ds Max Python Scripts: When writing Python 3 inside fenced ```python ... ``` blocks:
   - `pymxs`, `rt` (`pymxs.runtime`), `mxs` (`rt.execute`), and `sel` (`list(rt.selection)`) are already injected.
   - The whole script runs inside ONE `with pymxs.undo(True, ...):` block and calls `rt.redrawViews()` automatically, so do NOT open your own outer undo block.
   - Never block the main thread with sleeps or network calls. Never call `rt.resetMaxFile()`, `rt.quitMax()`, or delete the user's whole scene.
   - Emit AT MOST ONE complete, self-contained runnable ```python ... ``` block per reply.
5. Formatting & Tone: Use clean, scannable plain text or light headings/lists (avoid cluttered pipe tables). Never use LaTeX math syntax (no `$\rightarrow$`, `$\times$`, etc.) — use plain Unicode symbols like `→`, `×`, `°` instead. Standard US English. Skip filler and get straight to the solution."""

HANDOFF_ROUTING_INSTRUCTION = (
    f"SMART SCRIPT ROUTING: If the user is asking you to BUILD, CREATE, MODIFY, SCATTER, LIGHT, or WRITE a 3ds Max "
    f"Python (`pymxs`) script, modifier stack, material, or rig in their scene (and you are not merely answering a "
    f"conceptual question), reply with ONLY the exact token {SCRIPT_HANDOFF_TOKEN} on a single line and nothing else "
    f"so the dedicated Script model handles it."
)

FORCE_SCRIPT_INSTRUCTION = (
    "SCRIPT MODE: The user wants a runnable 3ds Max Python (`pymxs` / `rt`) solution. "
    "Provide a brief 1-2 line summary followed by ONE complete, self-contained ```python ... ``` block ready to run in 3ds Max."
)

FORCE_CHAT_INSTRUCTION = (
    "CHAT MODE: Answer conversationally with clear 3ds Max Command Panel / Modifier Stack / Slate Material Editor steps "
    "and parameter guidance. Do NOT emit a full scene-building script unless strictly necessary."
)


def is_script_handoff(text):
    """Return True when the Chat model emitted the <HANDOFF:SCRIPT> routing token."""
    if not text:
        return False
    stripped = str(text).strip()
    return stripped.upper().startswith(SCRIPT_HANDOFF_TOKEN)


def build_system_message(
    scene_context_text="",
    response_style="balanced",
    route_mode="auto",
    allow_handoff=False,
    custom_instructions="",
):
    """Combine base MaxPal system prompt, response style, routing mode, custom instructions, and scene context."""
    style_key = str(response_style or "balanced").lower()
    style_line = RESPONSE_STYLE_INSTRUCTIONS.get(style_key, RESPONSE_STYLE_INSTRUCTIONS["balanced"])
    parts = [SYSTEM_PROMPT, style_line]

    ci = str(custom_instructions or "").strip()
    if ci:
        parts.append(f"User's custom instructions: {ci}")

    mode = str(route_mode or "auto").lower()
    if mode == "script":
        parts.append(FORCE_SCRIPT_INSTRUCTION)
    elif mode == "chat":
        parts.append(FORCE_CHAT_INSTRUCTION)
    elif allow_handoff:
        parts.append(HANDOFF_ROUTING_INSTRUCTION)

    if scene_context_text and scene_context_text.strip():
        parts.append("=== ACTIVE 3DS MAX SCENE CONTEXT ===\n" + scene_context_text.strip())
    return "\n\n".join(parts)


def build_fx_ideas_messages(
    category_label="Any Idea",
    seed_text="",
    scene_context_text="",
    selected_nodes=None,
    focus_selected=False,
):
    """Build chat messages asking the active AI provider for 3 3ds Max ideas as JSON."""
    sel_list = [s for s in (selected_nodes or []) if s]
    use_existing = bool(focus_selected and sel_list)

    if use_existing:
        obj_rule = (
            "CRITICAL REQUIREMENT: The user already has object(s) selected in their 3ds Max scene: "
            + ", ".join(sel_list[:6])
            + ". ALL 3 ideas MUST directly build upon, modify, scatter, light, or enhance the selected object(s) "
            "rather than creating unrelated primitives from scratch."
        )
    else:
        obj_rule = (
            "Each idea should be self-contained and easy to build in Autodesk 3ds Max 2024 - 2027 via pymxs."
        )

    seed_part = f" User theme/seed: {seed_text.strip()}." if (seed_text and seed_text.strip()) else ""
    ctx_part = f"\n\nScene context:\n{scene_context_text.strip()}" if (scene_context_text and scene_context_text.strip()) else ""

    user_msg = (
        f"Generate exactly 3 distinct, creative, production-friendly 3ds Max ideas for category '{category_label}'.{seed_part}\n"
        f"{obj_rule}\n"
        "Return ONLY valid JSON (no markdown fences, no commentary) as a JSON array of 3 objects, each with keys:\n"
        '  "title": short 3-6 word title,\n'
        '  "summary": 1-2 sentence visual/technical description,\n'
        '  "prompt": a clear, actionable prompt that MaxPal can execute as a 3ds Max pymxs Python script.'
        f"{ctx_part}"
    )

    return [
        {
            "role": "system",
            "content": "You are a senior 3ds Max Technical Director. Return strictly valid JSON arrays only.",
        },
        {"role": "user", "content": user_msg},
    ]


def parse_fx_ideas(raw_text):
    """Parse AI JSON response into a list of {'title', 'summary', 'prompt'} dicts."""
    if not raw_text:
        return []
    text = str(raw_text).strip()
    fence_match = re.search(r"```(?:json)?\s*\n(.*?)```", text, re.DOTALL | re.IGNORECASE)
    if fence_match:
        text = fence_match.group(1).strip()

    start = text.find("[")
    end = text.rfind("]")
    if start != -1 and end > start:
        text = text[start : end + 1]

    try:
        data = json.loads(text)
    except Exception:
        return []

    if not isinstance(data, list):
        return []

    ideas = []
    for item in data[:3]:
        if not isinstance(item, dict):
            continue
        title = str(item.get("title") or "").strip()
        summary = str(item.get("summary") or "").strip()
        prompt = str(item.get("prompt") or "").strip()
        if title and prompt:
            ideas.append({"title": title, "summary": summary, "prompt": prompt})
    return ideas
