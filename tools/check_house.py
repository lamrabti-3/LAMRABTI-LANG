#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Validate syntax, unique names, floor footprints and key dimensions."""
from __future__ import annotations
import sys
from pathlib import Path
from collections import Counter
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from studio.geometry import compile_drawing, DrawingError

path = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "examples" / "house-4-floors.lam"
try:
    result = compile_drawing(path.read_text(encoding="utf-8"))
except (OSError, DrawingError) as exc:
    print(f"HOUSE CHECK FAILED: {exc}")
    raise SystemExit(1)
commands = result["commands"]
names = [item["name"] for item in commands]
duplicates = [name for name, count in Counter(names).items() if count > 1]
if duplicates:
    print("Duplicate names:", ", ".join(duplicates))
    raise SystemExit(1)
expected = {
    "الأرضي": (0.0, 12.0, 16.0, 26.0),
    "الطابق 1": (16.0, 28.0, 16.0, 26.0),
    "الطابق 2": (0.0, 12.0, 1.0, 11.0),
    "الطابق 3": (16.0, 28.0, 1.0, 11.0),
}
for prefix, bounds in expected.items():
    walls = [c for c in commands if c["kind"] == "line" and c["name"].startswith(prefix) and "جدار خارجي" in c["name"]]
    if len(walls) < 8:
        print(f"Missing perimeter walls for {prefix}")
        raise SystemExit(1)
    xs = [v for c in walls for v in (c["x1"], c["x2"])]
    ys = [v for c in walls for v in (c["y1"], c["y2"])]
    actual = (min(xs), max(xs), min(ys), max(ys))
    if any(abs(a-b) > 1e-8 for a,b in zip(actual,bounds)):
        print(f"Footprint mismatch for {prefix}: {actual}")
        raise SystemExit(1)

dimensions = {c["name"]: c["distance"] for c in commands if c["kind"] == "dimension"}
required = {
    "الأرضي عرض المبنى": 12.0,
    "الأرضي عمق المبنى": 10.0,
    "الواجهة الأمامية عرض الواجهة 12 م": 12.0,
    "الواجهة الأمامية ارتفاع حتى السطح 12.8 م": 12.8,
}
for name, value in required.items():
    if name not in dimensions or abs(dimensions[name]-value) > 1e-8:
        print(f"Dimension mismatch: {name}")
        raise SystemExit(1)
print("HOUSE CHECK PASSED")
print(f"Commands: {result['count']} | unique names: {len(set(names))} | dimensions: {len(dimensions)}")
print("Four floor footprints: 12.00 m × 10.00 m each")
print("Front elevation: 12.00 m wide | 12.80 m to roof slab | 13.80 m parapet")
print("Note: geometric/syntax validation only; not structural certification.")
