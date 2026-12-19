"""Normalize a primitive scene from a JSON file and write it to stdout."""
import argparse
import json
import math
import re
from pathlib import Path

MAX_PARTS, MAX_PALETTE, CUBE = 24, 8, 0.5
SHAPES = ("box", "sphere", "cylinder", "cone", "torus", "capsule", "plane", "ring")
ALIASES = {
    "cube": "box",
    "ball": "sphere",
    "cyl": "cylinder",
    "pill": "capsule",
    "donut": "torus",
    "disc": "cylinder",
    "disk": "cylinder",
}
DEFAULT_COLOR = "#9aa4b2"
NAMED = {
    "white": "#ffffff",
    "black": "#111111",
    "red": "#e5484d",
    "green": "#46a758",
    "blue": "#3e63dd",
    "yellow": "#f5d90a",
    "orange": "#f76b15",
    "purple": "#8e4ec6",
    "pink": "#e93d82",
    "gray": "#8b8d98",
    "grey": "#8b8d98",
    "silver": "#c0c4cc",
    "gold": "#e2b33c",
    "brown": "#8d5a3b",
    "cyan": "#3ec6e0",
    "teal": "#12a594",
    "navy": "#1f2d5c",
    "beige": "#e8dcc2",
    "cream": "#f6efdf",
}


# ------------------------------------------------------------------------------------------------
# validate(): whatever comes in, the browser gets a well-formed, bounded recipe


def _num(v, default, lo=None, hi=None):
    try:
        x = float(v)
    except (ValueError, TypeError, OverflowError):
        return default
    if not math.isfinite(x):
        return default
    if lo is not None:
        x = max(lo, x)
    if hi is not None:
        x = min(hi, x)
    return x


def _vec(v, n, default, lo=-10.0, hi=10.0):
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        v = [v] * n
    if not isinstance(v, (list, tuple)):
        v = []
    out = [_num(x, d, lo, hi) for x, d in zip(list(v)[:n] + [None] * n, default)]
    return out[:n]


def color(v, default=None):
    """Any reasonable color spelling -> '#rrggbb'; `default` when it can't be read."""
    if isinstance(v, bool):
        return default
    if isinstance(v, int) and 0 <= v <= 0xFFFFFF:
        return "#%06x" % v
    if not isinstance(v, str):
        return default
    s = v.strip().lower()
    if s in NAMED:
        return NAMED[s]
    s = s[1:] if s.startswith("#") else s[2:] if s.startswith("0x") else s
    if re.fullmatch(r"[0-9a-f]{3}", s):
        s = "".join(c * 2 for c in s)
    if re.fullmatch(r"[0-9a-f]{8}", s):
        s = s[:6]
    return "#" + s if re.fullmatch(r"[0-9a-f]{6}", s) else default


def _size(shape, raw):
    """Canonical size list for a shape, in metres, allowing a zero top radius."""
    v = (
        raw
        if isinstance(raw, (list, tuple))
        else [raw]
        if isinstance(raw, (int, float)) and not isinstance(raw, bool)
        else []
    )
    v = [_num(x, None) for x in v]
    v = [abs(x) for x in v if x is not None]

    def g(i, d):
        return v[i] if len(v) > i and v[i] > 0 else d

    if shape == "box":
        s = [g(0, 0.1), g(1, g(0, 0.1)), g(2, g(0, 0.1))]
    elif shape == "sphere":
        s = [g(0, 0.05)]
    elif shape in ("cylinder", "cone"):
        if len(v) >= 3:
            s = [v[0], g(1, 0.05), g(2, 0.1)]  # rTop may be 0 (a cone)
        elif shape == "cylinder":
            s = [g(0, 0.05), g(0, 0.05), g(1, 0.1)]
        else:
            s = [0.0, g(0, 0.05), g(1, 0.1)]
    elif shape == "torus":
        s = [g(0, 0.08), g(1, 0.02)]
        s[1] = min(s[1], s[0])
    elif shape == "capsule":
        s = [g(0, 0.03), g(1, 0.08)]
    elif shape == "plane":
        s = [g(0, 0.1), g(1, g(0, 0.1))]
    elif shape == "ring":
        a, b = g(0, 0.04), g(1, 0.07)
        s = [min(a, b), max(a, b)] if a != b else [a, a * 1.5]
    return [
        0.0
        if (shape in ("cylinder", "cone") and i == 0 and x == 0)
        else min(CUBE, max(0.001, x))
        for i, x in enumerate(s)
    ]


def _half(shape, size):
    """Half extents of a primitive in its own frame (three.js default orientation)."""
    if shape == "box":
        return [size[0] / 2, size[1] / 2, size[2] / 2]
    if shape == "sphere":
        return [size[0]] * 3
    if shape in ("cylinder", "cone"):
        r = max(size[0], size[1])
        return [r, size[2] / 2, r]
    if shape == "torus":
        r = size[0] + size[1]
        return [r, r, size[1]]
    if shape == "capsule":
        return [size[0], size[1] / 2 + size[0], size[0]]
    if shape == "plane":
        return [size[0] / 2, size[1] / 2, 0.001]
    if shape == "ring":
        return [size[1], size[1], 0.001]


def validate(recipe):
    """Normalize primitive fields, discard unknown shapes and fit a half-metre cube."""
    r = recipe if isinstance(recipe, dict) else {}
    name = (
        r.get("name")
        if isinstance(r.get("name"), str) and r.get("name").strip()
        else "model"
    )
    name = re.sub(r"\s+", " ", name).strip()[:40]
    pal = r.get("palette") if isinstance(r.get("palette"), list) else []
    palette = []
    for c in pal:
        c = color(c)
        if c and c not in palette:
            palette.append(c)
        if len(palette) == MAX_PALETTE:
            break
    palette = palette[:MAX_PALETTE]
    raw = r.get("parts") if isinstance(r.get("parts"), list) else []
    parts = []
    for p in raw:
        if len(parts) >= MAX_PARTS:
            break
        if not isinstance(p, dict):
            continue
        shape = str(p.get("shape") or "").strip().lower()
        shape = ALIASES.get(shape, shape)
        if shape not in SHAPES:
            continue
        fallback_color = (
            palette[len(parts) % len(palette)] if palette else DEFAULT_COLOR
        )
        q = {
            "shape": shape,
            "size": _size(shape, p.get("size")),
            "pos": _vec(p.get("pos"), 3, [0, 0, 0]),
            "rot": _vec(p.get("rot"), 3, [0, 0, 0], -2 * math.pi, 2 * math.pi),
            "color": color(p.get("color"), fallback_color),
            "emissive": color(p.get("emissive"))
            if p.get("emissive") not in (None, "", 0, "#000000", "#000")
            else None,
            "metal": _num(p.get("metal"), 0.1, 0, 1),
            "rough": _num(p.get("rough"), 0.6, 0, 1),
            "opacity": _num(p.get("opacity"), 1.0, 0.05, 1),
        }
        parts.append(q)
    if not parts:
        raise ValueError("Expected at least one primitive")
    if not palette:
        for q in parts:
            if q.get("color") and q["color"] not in palette:
                palette.append(q["color"])
        palette = palette[:MAX_PALETTE] or [DEFAULT_COLOR]

    _fit(parts)
    for q in parts:  # round for a small payload
        if "size" in q:
            q["size"] = [round(x, 7) for x in q["size"]]
        for k in ("pos", "rot"):
            q[k] = [round(x, 4) + 0.0 for x in q[k]]
        for k in ("metal", "rough", "opacity"):
            if k in q:
                q[k] = round(q[k], 3)
    return {"name": name, "palette": palette, "parts": parts}


def bounds(parts):
    """Use a conservative bounding sphere for each rotated part."""
    if not parts:
        raise ValueError("Empty scene")
    lo, hi = [math.inf] * 3, [-math.inf] * 3
    for p in parts:
        h = _half(p["shape"], p["size"])
        if any(p["rot"]):
            h = [math.hypot(*h)] * 3
        for i, v in enumerate(p["pos"]):
            lo[i] = min(lo[i], v - h[i])
            hi[i] = max(hi[i], v + h[i])
    return lo, hi


def _fit(parts):
    lo, hi = bounds(parts)
    extent = max(b - a for a, b in zip(lo, hi))
    scale = (0.35 if extent < 0.2 else min(CUBE, extent)) / extent
    offset = [(lo[0] + hi[0]) / 2, lo[1], (lo[2] + hi[2]) / 2]
    for p in parts:
        p["size"] = [v * scale for v in p["size"]]
        p["pos"] = [(a - b) * scale for a, b in zip(p["pos"], offset)]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scene", type=Path)
    args = parser.parse_args()
    try:
        if args.scene.stat().st_size > 128_000:
            raise ValueError("Maximum input size is 128 KB")
        result = validate(json.loads(args.scene.read_text(encoding="utf-8")))
        print(json.dumps(result, indent=2, allow_nan=False))
    except (OSError, ValueError, RecursionError) as error:
        parser.error(str(error))
