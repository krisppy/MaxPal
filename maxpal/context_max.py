"""Read-only 3ds Max scene context collector and viewport screenshot helper."""

import os
import tempfile


def get_selected_node_paths():
    """Return node names for the currently selected 3ds Max objects."""
    try:
        import pymxs  # type: ignore

        rt = pymxs.runtime
        return [str(n.name) for n in list(rt.selection)]
    except Exception:
        return []


def detect_renderer_name():
    """Return a clean human-readable name for the active 3ds Max production renderer."""
    try:
        import pymxs  # type: ignore

        rt = pymxs.runtime
        rend = rt.renderers.current
        if rend is None:
            return "None"
        cls = str(rt.classOf(rend))
        low = cls.lower()
        if "v_ray" in low or "vray" in low:
            return f"V-Ray ({cls})"
        if "corona" in low:
            return f"Chaos Corona ({cls})"
        if "arnold" in low:
            return f"Arnold ({cls})"
        if "redshift" in low:
            return f"Redshift ({cls})"
        if "octane" in low:
            return f"Octane ({cls})"
        if "art_" in low or low == "art_renderer":
            return f"ART Renderer ({cls})"
        if "scanline" in low:
            return f"Default Scanline ({cls})"
        if "quicksilver" in low:
            return f"Quicksilver ({cls})"
        return cls
    except Exception:
        return "Unknown"


def _max_release_year(rt):
    """Map rt.maxVersion() major number (e.g. 29000 -> 2027) to release string."""
    try:
        mv = list(rt.maxVersion())
        # Max 2024 = 26000, 2025 = 27000, 2026 = 28000, 2027 = 29000
        if len(mv) >= 8 and mv[7]:
            return str(mv[7])
        if mv and int(mv[0]) >= 20000:
            year = 1998 + int(mv[0]) // 1000
            return str(year)
    except Exception:
        pass
    return "2024+"


def collect_scene_context(max_nodes=40):
    """Collect a compact, safe text summary of the open 3ds Max scene."""
    try:
        import pymxs  # type: ignore

        rt = pymxs.runtime
    except ImportError:
        return "3ds Max (`pymxs`) module is not available."

    lines = []
    try:
        ver = _max_release_year(rt)
        scene = str(rt.maxFileName or "").strip() or "untitled.max"
        sys_unit = str(rt.units.SystemType)
        disp_unit = str(rt.units.DisplayType)
        fps = int(rt.frameRate)
        t_start = int(rt.animationRange.start.frame)
        t_end = int(rt.animationRange.end.frame)
        t_cur = int(rt.currentTime.frame)
        renderer = detect_renderer_name()
        lines.append(
            f"3ds Max {ver} | Scene: {scene} | Units: {disp_unit} (System: {sys_unit}) | Up: Z | "
            f"FPS: {fps} | Range: {t_start}-{t_end} (Current: {t_cur}) | Renderer: {renderer}"
        )
    except Exception:
        pass

    try:
        tops = list(rt.rootNode.children)
        lines.append(f"Top-level scene objects ({len(tops)} total):")
        for node in tops[:max_nodes]:
            try:
                cls = str(rt.classOf(node))
                kids = len(list(node.children))
                mods = [str(m.name) for m in list(node.modifiers)]
                mod_str = f", mods: {', '.join(mods[:4])}" if mods else ""
                lines.append(f"  - {node.name} [{cls}, {kids} children{mod_str}]")
            except Exception:
                lines.append(f"  - {getattr(node, 'name', str(node))}")
        if len(tops) > max_nodes:
            lines.append(f"  ... (+{len(tops) - max_nodes} more)")
    except Exception:
        pass

    try:
        sel = list(rt.selection)
        if sel:
            lines.append(f"Selected objects ({len(sel)}):")
            for node in sel[:15]:
                try:
                    cls = str(rt.classOf(node))
                    info = f"  * {node.name} [{cls}]"
                    mods = [str(m.name) for m in list(node.modifiers)]
                    if mods:
                        info += f" (mods: {', '.join(mods[:5])})"
                    try:
                        if rt.superClassOf(node) == rt.GeometryClass:
                            pc = rt.getPolygonCount(node)
                            if pc and len(pc) >= 2:
                                info += f" ({int(pc[1])} verts, {int(pc[0])} faces)"
                    except Exception:
                        pass
                    lines.append(info)
                except Exception:
                    lines.append(f"  * {getattr(node, 'name', str(node))}")
        else:
            lines.append("Selected objects: (none)")
    except Exception:
        pass

    return "\n".join(lines)


def capture_viewport_png():
    """Capture the active 3ds Max viewport to a temporary PNG file.

    Returns:
        (png_path: str, error_msg: str)
    """
    try:
        import pymxs  # type: ignore

        rt = pymxs.runtime
        out_path = os.path.join(tempfile.gettempdir(), "maxpal_viewport.png")
        if os.path.isfile(out_path):
            try:
                os.remove(out_path)
            except OSError:
                pass

        # Primary: native 3ds Max gw.getViewportDib()
        try:
            dib = rt.gw.getViewportDib()
            if dib is not None:
                dib.filename = out_path
                rt.save(dib)
                rt.close(dib)
                if os.path.isfile(out_path) and os.path.getsize(out_path) > 0:
                    return out_path, ""
        except Exception:
            pass

        # Fallback: Qt screen grab of the 3ds Max main window
        try:
            import qtmax  # type: ignore

            win = qtmax.GetQMaxMainWindow()
            if win is not None:
                pixmap = win.grab()
                if pixmap.save(out_path, "PNG") and os.path.isfile(out_path):
                    return out_path, ""
        except Exception:
            pass

        return "", "Viewport capture produced no output file."
    except Exception as exc:
        return "", str(exc)
