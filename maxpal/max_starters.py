"""Deterministic, renderer-aware 1-Click Starters for MaxPal (3ds Max 2024 - 2027)."""

import math
import random

import pymxs  # type: ignore

rt = pymxs.runtime

FX_STARTERS = [
    ("array_scatter", "Procedural Scatter", "5x5 randomized grid of instances from your selection (or a chamfered box)"),
    ("three_point", "3-Point Lighting", "Renderer-aware Key / Fill / Rim studio rig (V-Ray / Corona / Arnold / Native)"),
    ("turntable", "Turntable Camera", "50mm Target Camera orbiting your selection 360 deg over frames 0-120"),
    ("lookdev_stage", "Lookdev Stage", "Studio sweep floor + 18% neutral gray material + dome/sky light"),
]


def _renderer_family():
    """Classify the active renderer into 'vray', 'corona', 'arnold', or 'native'."""
    try:
        cls = str(rt.classOf(rt.renderers.current)).lower()
        if "v_ray" in cls or "vray" in cls:
            return "vray"
        if "corona" in cls:
            return "corona"
        if "arnold" in cls:
            return "arnold"
    except Exception:
        pass
    return "native"


def _get_or_create_layer(name):
    layer = rt.LayerManager.getLayerFromName(name)
    if layer is None:
        layer = rt.LayerManager.newLayerFromName(name)
    return layer


def _selection_bbox(nodes):
    """Return ((cx, cy, cz), radius) world-space bounding box for a list of 3ds Max nodes."""
    min_x = min_y = min_z = float("inf")
    max_x = max_y = max_z = float("-inf")
    for n in nodes:
        try:
            bmin = n.min
            bmax = n.max
            min_x = min(min_x, float(bmin.x))
            min_y = min(min_y, float(bmin.y))
            min_z = min(min_z, float(bmin.z))
            max_x = max(max_x, float(bmax.x))
            max_y = max(max_y, float(bmax.y))
            max_z = max(max_z, float(bmax.z))
        except Exception:
            pass
    if not math.isfinite(min_x):
        return (0.0, 0.0, 0.0), 25.0
    cx = (min_x + max_x) * 0.5
    cy = (min_y + max_y) * 0.5
    cz = (min_z + max_z) * 0.5
    radius = max(max_x - min_x, max_y - min_y, max_z - min_z, 10.0) * 0.5
    return (cx, cy, cz), radius


def _array_scatter():
    sel = [n for n in list(rt.selection) if rt.isValidNode(n)]
    if sel:
        source = sel[0]
        _, radius = _selection_bbox([source])
        spacing = max(radius * 2.6, 20.0)
    else:
        source = rt.ChamferBox(
            name="MaxPal_Scatter_Source",
            length=20.0,
            width=20.0,
            height=20.0,
            fillet=2.0,
            fillet_Segments=3,
        )
        spacing = 40.0

    layer = _get_or_create_layer("MaxPal_Scatter")
    rng = random.Random(42)
    created = []
    grid = 5
    half = (grid - 1) * 0.5
    for gx in range(grid):
        for gy in range(grid):
            inst = rt.instance(source)
            inst.name = f"MaxPal_Inst_{gx}_{gy}"
            px = (gx - half) * spacing + rng.uniform(-spacing * 0.15, spacing * 0.15)
            py = (gy - half) * spacing + rng.uniform(-spacing * 0.15, spacing * 0.15)
            pz = rng.uniform(0.0, spacing * 0.12)
            inst.pos = rt.Point3(px, py, pz)
            rt.rotate(inst, rt.EulerAngles(0.0, 0.0, rng.uniform(0.0, 360.0)))
            s = rng.uniform(0.85, 1.18)
            inst.scale = rt.Point3(s, s, s)
            layer.addNode(inst)
            created.append(inst)

    rt.select(created)
    return True, f"Created {len(created)} randomized instances of '{source.name}' in layer 'MaxPal_Scatter'.", "MaxPal_Scatter"


def _create_area_light(family, name, pos_pt, target_pt, mult, color_rgb, size):
    """Create a renderer-appropriate area/spot light aimed at target_pt."""
    r, g, b = [int(max(0, min(255, round(c * 255)))) for c in color_rgb]
    col = rt.Color(r, g, b)

    if family == "vray" and hasattr(rt, "VRayLight"):
        lt = rt.VRayLight(
            name=name,
            type=0,  # Plane
            pos=pos_pt,
            multiplier=mult * 25.0,
            color=col,
            size0=size,
            size1=size,
        )
        lt.targeted = True
        lt.target.pos = target_pt
        return lt, "VRayLight"

    if family == "corona" and hasattr(rt, "CoronaLight"):
        lt = rt.CoronaLight(
            name=name,
            shape=1,  # Rectangle
            pos=pos_pt,
            intensity=mult * 35.0,
            color=col,
            width=size,
            height=size,
        )
        lt.targeted = True
        lt.target.pos = target_pt
        return lt, "CoronaLight"

    if family == "arnold" and hasattr(rt, "Arnold_Light"):
        lt = rt.Arnold_Light(
            name=name,
            shapeType=1,  # Quad
            pos=pos_pt,
            intensity=mult * 5.0,
            exposure=6.0,
            color=col,
            quadLength=size,
            quadWidth=size,
        )
        try:
            lt.targeted = True
            lt.target.pos = target_pt
        except Exception:
            pass
        return lt, "Arnold_Light"

    # Native 3ds Max fallback: TargetSpot
    tgt = rt.Targetobject(name=name + "_Target", pos=target_pt)
    lt = rt.TargetSpot(
        name=name,
        pos=pos_pt,
        target=tgt,
        multiplier=mult,
        rgb=col,
        hotspot=45.0,
        falloff=75.0,
    )
    lt.baseObject.castShadows = True
    return lt, "TargetSpot"


def _three_point():
    sel = [n for n in list(rt.selection) if rt.isValidNode(n)]
    center, radius = _selection_bbox(sel) if sel else ((0.0, 0.0, 0.0), 30.0)
    dist = max(radius * 4.0, 80.0)
    size = max(radius * 1.6, 30.0)
    target_pt = rt.Point3(center[0], center[1], center[2])
    family = _renderer_family()
    layer = _get_or_create_layer("MaxPal_Lighting")

    # 3ds Max is Z-up, front camera looks along +Y
    spec = [
        ("MaxPal_Key", (dist, -dist, dist * 0.85), 1.0, (1.0, 0.96, 0.90)),
        ("MaxPal_Fill", (-dist, -dist * 0.75, dist * 0.45), 0.35, (0.85, 0.92, 1.0)),
        ("MaxPal_Rim", (0.0, dist, dist * 0.95), 0.8, (1.0, 1.0, 1.0)),
    ]
    kind = "TargetSpot"
    for name, offset, mult, rgb in spec:
        pos_pt = rt.Point3(center[0] + offset[0], center[1] + offset[1], center[2] + offset[2])
        lt, kind = _create_area_light(family, name, pos_pt, target_pt, mult, rgb, size)
        layer.addNode(lt)
        try:
            if lt.target is not None:
                layer.addNode(lt.target)
        except Exception:
            pass

    return True, f"Created 3-point lighting rig ({kind}) around {'selection' if sel else 'origin'} in layer 'MaxPal_Lighting'.", "MaxPal_Lighting"


def _turntable():
    sel = [n for n in list(rt.selection) if rt.isValidNode(n)]
    if not sel:
        return False, "Select the object(s) to orbit first.", ""
    center, radius = _selection_bbox(sel)
    dist = max(radius * 4.2, 80.0)

    layer = _get_or_create_layer("MaxPal_Turntable")
    pivot = rt.Dummy(name="MaxPal_Turntable_Pivot", pos=rt.Point3(center[0], center[1], center[2]))
    tgt = rt.Targetobject(name="MaxPal_Turntable_Target", pos=rt.Point3(center[0], center[1], center[2]))
    cam = rt.Targetcamera(
        name="MaxPal_Turntable_Cam",
        pos=rt.Point3(center[0], center[1] - dist, center[2] + radius * 0.65),
        target=tgt,
    )
    try:
        cam.fov = 39.6  # ~50mm equivalent on 36mm sensor
    except Exception:
        pass
    cam.parent = pivot
    tgt.parent = pivot

    # Linear 360-degree Z-axis rotation over frames 0..120
    rt.animationRange = rt.Interval(0, 120)
    ctrl = rt.Euler_XYZ()
    rt.setPropertyController(pivot.controller, "Rotation", ctrl)
    z_ctrl = rt.getPropertyController(ctrl, "Z_Rotation")
    k0 = rt.addNewKey(z_ctrl, 0)
    k0.value = 0.0
    k1 = rt.addNewKey(z_ctrl, 120)
    k1.value = 360.0
    for k in (k0, k1):
        try:
            k.inTangentType = rt.Name("linear")
            k.outTangentType = rt.Name("linear")
        except Exception:
            pass

    for node in (pivot, tgt, cam):
        layer.addNode(node)
    rt.select(cam)
    return True, "Created turntable camera 'MaxPal_Turntable_Cam' (frames 0-120, linear 360 deg Z-orbit).", cam.name


def _lookdev_stage():
    family = _renderer_family()
    layer = _get_or_create_layer("MaxPal_Lookdev")

    floor = rt.Plane(
        name="MaxPal_Stage_Floor",
        length=400.0,
        width=400.0,
        lengthsegs=4,
        widthsegs=4,
        pos=rt.Point3(0.0, 0.0, 0.0),
    )
    layer.addNode(floor)

    # Create 18% neutral gray material matching active renderer
    mat_name = "MaxPal_NeutralGray_Mtl"
    gray = rt.Color(46, 46, 46)
    if family == "vray" and hasattr(rt, "VRayMtl"):
        mat = rt.VRayMtl(name=mat_name, diffuse=gray, reflection_glossiness=0.55)
        mat_kind = "VRayMtl"
    elif family == "corona" and hasattr(rt, "CoronaPhysicalMtl"):
        mat = rt.CoronaPhysicalMtl(name=mat_name, baseColor=gray, baseRoughness=0.5)
        mat_kind = "CoronaPhysicalMtl"
    elif family == "arnold" and hasattr(rt, "ai_standard_surface"):
        mat = rt.ai_standard_surface(name=mat_name, base_color=gray, specular_roughness=0.5)
        mat_kind = "ai_standard_surface"
    else:
        mat = rt.PhysicalMaterial(name=mat_name, base_color=gray, roughness=0.5)
        mat_kind = "PhysicalMaterial"
    floor.material = mat

    # Dome / Sky light matching active renderer
    if family == "vray" and hasattr(rt, "VRayLight"):
        dome = rt.VRayLight(name="MaxPal_Dome", type=1, multiplier=1.0, pos=rt.Point3(0.0, 0.0, 120.0))
        light_kind = "VRayLight (Dome)"
    elif family == "arnold" and hasattr(rt, "Arnold_Light"):
        dome = rt.Arnold_Light(name="MaxPal_Skydome", shapeType=6, intensity=1.0, pos=rt.Point3(0.0, 0.0, 120.0))
        light_kind = "Arnold_Light (Skydome)"
    else:
        dome = rt.Skylight(name="MaxPal_Skylight", multiplier=1.0, pos=rt.Point3(0.0, 0.0, 120.0))
        light_kind = "Skylight"
    layer.addNode(dome)

    return True, f"Created Lookdev Stage (floor + {mat_kind} + {light_kind}) in layer 'MaxPal_Lookdev'.", floor.name


_DISPATCH = {
    "array_scatter": _array_scatter,
    "three_point": _three_point,
    "turntable": _turntable,
    "lookdev_stage": _lookdev_stage,
}


def run_fx_starter(starter_id):
    """Run a starter inside one 3ds Max undo chunk. Returns (ok, message, created_node)."""
    fn = _DISPATCH.get(starter_id)
    if fn is None:
        return False, f"Unhandled starter: {starter_id}", ""
    result = (False, f"Starter '{starter_id}' did not return a result.", "")
    with pymxs.undo(True, f"MaxPal {starter_id}"):
        try:
            result = fn()
        except Exception as exc:
            result = (False, f"Starter '{starter_id}' failed: {exc}", "")
    try:
        rt.redrawViews()
    except Exception:
        pass
    return result
