"""Safe, undoable Python (`pymxs`) script executor for MaxPal inside Autodesk 3ds Max."""

import contextlib
import io
import re
import traceback

_PYTHON_FENCE_RE = re.compile(
    r"```(?:python|py)\s*\n(.*?)```",
    re.DOTALL | re.IGNORECASE,
)


def extract_all_python_blocks(markdown_text):
    """Return a list of all fenced ```python ... ``` code blocks from an AI response."""
    if not markdown_text:
        return []
    return [m.strip() for m in _PYTHON_FENCE_RE.findall(markdown_text) if m.strip()]


def extract_last_python_block(markdown_text):
    """Return the last fenced ```python ... ``` code block from an AI response, or ''."""
    blocks = extract_all_python_blocks(markdown_text)
    return blocks[-1] if blocks else ""


def execute_max_script(code):
    """Execute a Python snippet in 3ds Max inside a single undo context with stdout/traceback capture.

    Must be called on 3ds Max's main thread. `pymxs`, `rt` (`pymxs.runtime`),
    `mxs` (`rt.execute`), and `sel` (list of currently selected scene nodes) are pre-injected.

    Returns:
        (ok: bool, output_text: str, traceback_text: str)
    """
    if not code or not code.strip():
        return False, "", "No Python code to execute."

    try:
        import pymxs  # type: ignore

        rt = pymxs.runtime
    except ImportError:
        pymxs = None
        rt = None

    exec_globals = {"__name__": "__main__", "__builtins__": __builtins__}
    if pymxs is not None and rt is not None:
        exec_globals["pymxs"] = pymxs
        exec_globals["rt"] = rt
        exec_globals["mxs"] = rt.execute
        try:
            exec_globals["sel"] = list(rt.selection)
        except Exception:
            exec_globals["sel"] = []

    stdout_buf = io.StringIO()
    stderr_buf = io.StringIO()
    ok = True
    tb_text = ""

    def _run_compiled(compiled_obj):
        nonlocal ok, tb_text
        try:
            exec(compiled_obj, exec_globals, exec_globals)
        except (KeyboardInterrupt, SystemExit):
            raise
        except BaseException:
            ok = False
            tb_text = traceback.format_exc()

    try:
        compiled = compile(code, "<maxpal_ai_script>", "exec")
        with contextlib.redirect_stdout(stdout_buf), contextlib.redirect_stderr(stderr_buf):
            if pymxs is not None:
                with pymxs.undo(True, "MaxPal AI Script"):
                    _run_compiled(compiled)
            else:
                _run_compiled(compiled)
    except (KeyboardInterrupt, SystemExit):
        raise
    except BaseException:
        ok = False
        tb_text = traceback.format_exc()
    finally:
        if rt is not None:
            try:
                rt.redrawViews()
            except Exception:
                pass

    out_parts = []
    if stdout_buf.getvalue().strip():
        out_parts.append(stdout_buf.getvalue().strip())
    if stderr_buf.getvalue().strip():
        out_parts.append("[stderr]\n" + stderr_buf.getvalue().strip())
    return ok, "\n".join(out_parts), tb_text
