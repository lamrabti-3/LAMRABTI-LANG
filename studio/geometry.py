# -*- coding: utf-8 -*-
"""Small, strict 2D drafting language for the LAM-E studio.

Coordinates and dimensions use the selected drawing unit. The renderer receives
plain numeric geometry; no Python code from a drawing file is ever evaluated.
"""
from __future__ import annotations

import math
import re
from typing import Any


class DrawingError(Exception):
    def __init__(self, message: str, line: int | None = None):
        super().__init__(message)
        self.line = line
        self.message = message


_NUMBER = r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)"
_POINT = rf"\(\s*({_NUMBER})\s*,\s*({_NUMBER})\s*\)"
_NAME = r'"([^"\n]{1,80})"'
_COLOR_NAMES = {
    "أسود": "#20252b", "اسود": "#20252b", "black": "#20252b",
    "أبيض": "#ffffff", "ابيض": "#ffffff", "white": "#ffffff",
    "أزرق": "#2476c7", "ازرق": "#2476c7", "blue": "#2476c7",
    "أحمر": "#d64545", "احمر": "#d64545", "red": "#d64545",
    "أخضر": "#228b62", "اخضر": "#228b62", "green": "#228b62",
    "ذهبي": "#b58a32", "gold": "#b58a32",
    "رمادي": "#737b86", "gray": "#737b86", "grey": "#737b86",
    "بنفسجي": "#8055aa", "purple": "#8055aa",
}
_UNIT_ALIASES = {
    "متر": ("m", 1.0), "م": ("m", 1.0), "m": ("m", 1.0),
    "سنتيمتر": ("cm", 0.01), "سم": ("cm", 0.01), "cm": ("cm", 0.01),
    "ملليمتر": ("mm", 0.001), "مليمتر": ("mm", 0.001), "مم": ("mm", 0.001), "mm": ("mm", 0.001),
}


def _strip_comment(line: str) -> str:
    in_string = False
    escaped = False
    i = 0
    while i < len(line):
        ch = line[i]
        if escaped:
            escaped = False
        elif ch == "\\" and in_string:
            escaped = True
        elif ch == '"':
            in_string = not in_string
        elif not in_string and line.startswith("//", i):
            return line[:i]
        i += 1
    return line


def _number(raw: str, line: int, label: str) -> float:
    try:
        value = float(raw)
    except ValueError as exc:
        raise DrawingError(f"قيمة {label} ليست رقماً صالحاً.", line) from exc
    if not math.isfinite(value):
        raise DrawingError(f"قيمة {label} يجب أن تكون عدداً محدوداً.", line)
    return value


def _color(raw: str | None, line: int) -> str:
    if not raw:
        return _COLOR_NAMES["أسود"]
    value = _COLOR_NAMES.get(raw.strip().lower(), raw.strip())
    if not re.fullmatch(r"#[0-9a-fA-F]{6}", value):
        raise DrawingError(
            f"اللون غير معروف: {raw}. استخدم اسماً عربياً مثل ذهبي أو رمزاً مثل #b58a32.",
            line,
        )
    return value


def _point(match: re.Match[str], offset: int = 1) -> tuple[float, float]:
    return float(match.group(offset)), float(match.group(offset + 1))


def compile_drawing(source: str) -> dict[str, Any]:
    """Parse a LAM 2D drawing file into validated, ordered drawing operations."""
    if len(source) > 120_000:
        raise DrawingError("الملف كبير جداً؛ الحد الأقصى 120000 حرف.")

    unit_name = "m"
    unit_factor = 1.0
    grid = 0.5
    commands: list[dict[str, Any]] = []
    names: set[str] = set()
    source_lines = source.splitlines()

    patterns = [
        ("line", re.compile(
            rf'^(?:خط|جدار|line)\s+{_NAME}\s+من\s*{_POINT}\s+إلى\s*{_POINT}'
            rf'(?:\s+سماكة\s+({_NUMBER}))?(?:\s+لون\s+"([^"\n]+)")?$', re.UNICODE)),
        ("polar_line", re.compile(
            rf'^(?:خط|جدار|line)\s+{_NAME}\s+من\s*{_POINT}\s+طول\s+({_NUMBER})'
            rf'\s+زاوية\s+({_NUMBER})(?:\s+سماكة\s+({_NUMBER}))?'
            rf'(?:\s+لون\s+"([^"\n]+)")?$', re.UNICODE)),
        ("rect", re.compile(
            rf'^(?:مستطيل|rect)\s+{_NAME}\s+عند\s*{_POINT}\s+طول\s+({_NUMBER})'
            rf'\s+عرض\s+({_NUMBER})(?:\s+سماكة\s+({_NUMBER}))?'
            rf'(?:\s+لون\s+"([^"\n]+)")?$', re.UNICODE)),
        ("circle", re.compile(
            rf'^(?:دائرة|circle)\s+{_NAME}\s+مركز\s*{_POINT}\s+نصف_قطر\s+({_NUMBER})'
            rf'(?:\s+سماكة\s+({_NUMBER}))?(?:\s+لون\s+"([^"\n]+)")?$', re.UNICODE)),
        ("door", re.compile(
            rf'^(?:باب|door)\s+{_NAME}\s+من\s*{_POINT}\s+إلى\s*{_POINT}'
            rf'(?:\s+اتجاه\s+"(داخل|خارج)")?$', re.UNICODE)),
        ("window", re.compile(
            rf'^(?:نافذة|شباك|window)\s+{_NAME}\s+من\s*{_POINT}\s+إلى\s*{_POINT}$', re.UNICODE)),
        ("dimension", re.compile(
            rf'^(?:قياس|بُعد|بعد|dimension)\s+{_NAME}\s+من\s*{_POINT}\s+إلى\s*{_POINT}'
            rf'(?:\s+إزاحة\s+({_NUMBER}))?$', re.UNICODE)),
        ("text", re.compile(
            rf'^(?:اكتب|نص|label)\s+{_NAME}\s+عند\s*{_POINT}$', re.UNICODE)),
        ("point", re.compile(
            rf'^(?:نقطة|point)\s+{_NAME}\s+عند\s*{_POINT}(?:\s+لون\s+"([^"\n]+)")?$', re.UNICODE)),
    ]

    for line_number, raw in enumerate(source_lines, start=1):
        line = _strip_comment(raw).strip().rstrip(";").strip()
        if not line:
            continue

        unit_match = re.fullmatch(r"(?:وحدات|unit)\s*=\s*([\w]+)", line, re.UNICODE | re.IGNORECASE)
        if unit_match:
            key = unit_match.group(1)
            if key not in _UNIT_ALIASES:
                raise DrawingError("وحدة الرسم غير مدعومة. اختر متر أو سنتيمتر أو ملليمتر.", line_number)
            unit_name, unit_factor = _UNIT_ALIASES[key]
            continue

        grid_match = re.fullmatch(rf"(?:شبكة|grid)\s*=\s*({_NUMBER})", line, re.UNICODE | re.IGNORECASE)
        if grid_match:
            grid = _number(grid_match.group(1), line_number, "الشبكة")
            if grid <= 0:
                raise DrawingError("قيمة الشبكة يجب أن تكون أكبر من صفر.", line_number)
            continue

        matched = False
        for kind, pattern in patterns:
            match = pattern.fullmatch(line)
            if not match:
                continue
            matched = True
            groups = match.groups()
            name = groups[0]
            if name in names:
                raise DrawingError(f'الاسم مكرر: "{name}". استخدم اسماً مختلفاً لكل عنصر.', line_number)
            names.add(name)

            if kind in ("line", "polar_line"):
                if kind == "line":
                    x1, y1, x2, y2 = map(float, groups[1:5])
                    width_raw, color_raw = groups[5], groups[6]
                else:
                    x1, y1 = map(float, groups[1:3])
                    length = _number(groups[3], line_number, "طول الخط")
                    angle = math.radians(_number(groups[4], line_number, "زاوية الخط"))
                    if length <= 0:
                        raise DrawingError("طول الخط يجب أن يكون أكبر من صفر.", line_number)
                    x2 = x1 + length * math.cos(angle)
                    y2 = y1 + length * math.sin(angle)
                    width_raw, color_raw = groups[5], groups[6]
                width = _number(width_raw, line_number, "السماكة") if width_raw else 0.04
                color = _color(color_raw, line_number)
                if math.hypot(x2 - x1, y2 - y1) <= 1e-12:
                    raise DrawingError("الخط طوله صفر؛ غيّر إحداثيات نقطة النهاية.", line_number)
                if width <= 0:
                    raise DrawingError("سماكة الخط يجب أن تكون أكبر من صفر.", line_number)
                command = {"kind": "line", "name": name, "x1": x1, "y1": y1,
                           "x2": x2, "y2": y2, "width": width, "color": color}

            elif kind == "rect":
                x, y = map(float, groups[1:3])
                width_value = _number(groups[3], line_number, "الطول")
                height_value = _number(groups[4], line_number, "العرض")
                stroke = _number(groups[5], line_number, "السماكة") if groups[5] else 0.04
                color = _color(groups[6], line_number)
                if width_value <= 0 or height_value <= 0:
                    raise DrawingError("طول المستطيل وعرضه يجب أن يكونا أكبر من صفر.", line_number)
                if stroke <= 0:
                    raise DrawingError("سماكة الخط يجب أن تكون أكبر من صفر.", line_number)
                command = {"kind": kind, "name": name, "x": x, "y": y,
                           "width": width_value, "height": height_value,
                           "stroke": stroke, "color": color}

            elif kind == "circle":
                x, y = map(float, groups[1:3])
                radius = _number(groups[3], line_number, "نصف القطر")
                stroke = _number(groups[4], line_number, "السماكة") if groups[4] else 0.04
                color = _color(groups[5], line_number)
                if radius <= 0:
                    raise DrawingError("نصف القطر يجب أن يكون أكبر من صفر.", line_number)
                if stroke <= 0:
                    raise DrawingError("سماكة الخط يجب أن تكون أكبر من صفر.", line_number)
                command = {"kind": kind, "name": name, "x": x, "y": y,
                           "radius": radius, "stroke": stroke, "color": color}

            elif kind in ("door", "window", "dimension"):
                x1, y1, x2, y2 = map(float, groups[1:5])
                distance = math.hypot(x2 - x1, y2 - y1)
                if distance <= 1e-12:
                    raise DrawingError("طول العنصر يجب أن يكون أكبر من صفر.", line_number)
                if kind == "door":
                    direction = groups[5] if groups[5] else "داخل"
                    command = {"kind": kind, "name": name, "x1": x1, "y1": y1,
                               "x2": x2, "y2": y2, "direction": direction, "distance": distance}
                elif kind == "window":
                    command = {"kind": kind, "name": name, "x1": x1, "y1": y1,
                               "x2": x2, "y2": y2, "distance": distance}
                else:
                    offset = _number(groups[5], line_number, "إزاحة القياس") if groups[5] else None
                    command = {"kind": kind, "name": name, "x1": x1, "y1": y1,
                               "x2": x2, "y2": y2, "distance": distance,
                               "offset": offset}

            elif kind == "text":
                x, y = map(float, groups[1:3])
                command = {"kind": kind, "name": name, "x": x, "y": y}

            else:  # point
                x, y = map(float, groups[1:3])
                color = _color(groups[3], line_number)
                command = {"kind": kind, "name": name, "x": x, "y": y, "color": color}

            command["line"] = line_number
            commands.append(command)
            break

        if not matched:
            raise DrawingError(
                "أمر رسم غير مفهوم. المتاح: خط، جدار، مستطيل، دائرة، باب، نافذة، قياس، اكتب، نقطة.",
                line_number,
            )

    if not commands:
        raise DrawingError("لم أجد أوامر رسم. أضف خطاً أو مستطيلاً أو دائرة على الأقل.")

    _assign_dimension_offsets(commands)

    return {
        "version": "0.8.1",
        "unit": unit_name,
        "unit_factor": unit_factor,
        "grid": grid,
        "commands": commands,
        "count": len(commands),
        "bounds": _bounds(commands),
    }


def _assign_dimension_offsets(commands: list[dict[str, Any]]) -> None:
    """Give nearby parallel dimensions separate lanes unless the user sets one."""
    placed: list[dict[str, float | str]] = []
    for item in commands:
        if item["kind"] != "dimension":
            continue
        dx = item["x2"] - item["x1"]
        dy = item["y2"] - item["y1"]
        horizontal = abs(dx) >= abs(dy)
        axis = "h" if horizontal else "v"
        center = (item["y1"] + item["y2"]) / 2 if horizontal else (item["x1"] + item["x2"]) / 2
        start, end = sorted((item["x1"], item["x2"]) if horizontal else (item["y1"], item["y2"]))
        if item.get("offset") is None:
            overlapping_lanes = 0
            for prior in placed:
                if prior["axis"] != axis or abs(float(prior["center"]) - center) > 1.25:
                    continue
                overlap = min(end, float(prior["end"])) - max(start, float(prior["start"]))
                if overlap > 0:
                    overlapping_lanes += 1
            item["offset"] = 0.8 + 0.65 * overlapping_lanes
        placed.append({"axis": axis, "center": center, "start": start, "end": end})


def _bounds(commands: list[dict[str, Any]]) -> dict[str, float]:
    xs: list[float] = []
    ys: list[float] = []
    for item in commands:
        kind = item["kind"]
        if kind in ("line", "dimension", "door", "window"):
            xs.extend((item["x1"], item["x2"]))
            ys.extend((item["y1"], item["y2"]))
            if kind == "dimension":
                dx = item["x2"] - item["x1"]
                dy = item["y2"] - item["y1"]
                distance = math.hypot(dx, dy) or 1.0
                nx, ny = -dy / distance, dx / distance
                offset = float(item.get("offset", 0.8))
                xs.extend((item["x1"] + nx * offset, item["x2"] + nx * offset))
                ys.extend((item["y1"] + ny * offset, item["y2"] + ny * offset))
            if kind == "door":
                radius = item["distance"]
                xs.extend((item["x1"] - radius, item["x1"] + radius))
                ys.extend((item["y1"] - radius, item["y1"] + radius))
        elif kind == "rect":
            xs.extend((item["x"], item["x"] + item["width"]))
            ys.extend((item["y"], item["y"] + item["height"]))
        elif kind == "circle":
            xs.extend((item["x"] - item["radius"], item["x"] + item["radius"]))
            ys.extend((item["y"] - item["radius"], item["y"] + item["radius"]))
        else:
            xs.append(item["x"])
            ys.append(item["y"])
    return {"min_x": min(xs), "max_x": max(xs), "min_y": min(ys), "max_y": max(ys)}
