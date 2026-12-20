#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""LAM-E scientific interpreter, part of the LAMRABTI-LANG project.

A small, safe expression evaluator with dimensional quantities and Arabic names.
It intentionally does not use eval() or exec().
"""

from __future__ import annotations

import ast
import math
import operator
import re
import sys
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path
from typing import Any, Callable

VERSION = "0.8.1"


class LAMError(Exception):
    """A user-facing language or scientific validation error."""


# Dimensions are ordered as: length, mass, time, current, temperature, amount, luminosity.
ZERO_DIMS = (Fraction(0),) * 7
DIM_NAMES = ("L", "M", "T", "I", "Θ", "N", "J")
BASE_SYMBOLS = ("m", "kg", "s", "A", "K", "mol", "cd")


def _dims(*values: int) -> tuple[Fraction, ...]:
    return tuple(Fraction(v) for v in values)


def _is_zero_dims(dims: tuple[Fraction, ...]) -> bool:
    return all(value == 0 for value in dims)


def _format_number(value: float | int) -> str:
    if isinstance(value, int):
        return str(value)
    if math.isfinite(value):
        if abs(value) < 1e-12:
            value = 0.0
        return f"{value:.12g}"
    return str(value)


@dataclass(frozen=True)
class UnitDef:
    name: str
    symbol: str
    factor: float
    dims: tuple[Fraction, ...]


class Quantity:
    """A value stored in SI base units, with physical dimensions."""

    __slots__ = ("value", "dims", "display_unit")

    def __init__(
        self,
        value: float,
        dims: tuple[Fraction, ...] = ZERO_DIMS,
        display_unit: str | None = None,
    ) -> None:
        self.value = float(value)
        self.dims = tuple(Fraction(x) for x in dims)
        self.display_unit = display_unit

    @property
    def dimensionless(self) -> bool:
        return _is_zero_dims(self.dims)

    def _coerce_add(self, other: Any) -> "Quantity":
        if isinstance(other, Quantity):
            if self.dims != other.dims:
                raise LAMError(
                    "عدم توافق الوحدات: لا يمكن جمع أو طرح "
                    f"({dimension_text(self.dims)}) مع ({dimension_text(other.dims)})."
                )
            return other
        if isinstance(other, (int, float)) and self.dimensionless:
            return Quantity(float(other))
        raise LAMError("لا يمكن جمع كمية فيزيائية مع عدد بلا وحدة.")

    def __add__(self, other: Any) -> "Quantity":
        other_q = self._coerce_add(other)
        return Quantity(self.value + other_q.value, self.dims, self.display_unit)

    def __radd__(self, other: Any) -> "Quantity":
        return self.__add__(other)

    def __sub__(self, other: Any) -> "Quantity":
        other_q = self._coerce_add(other)
        return Quantity(self.value - other_q.value, self.dims, self.display_unit)

    def __rsub__(self, other: Any) -> "Quantity":
        return (-self).__add__(other)

    def __mul__(self, other: Any) -> "Quantity":
        if isinstance(other, Quantity):
            dims = tuple(a + b for a, b in zip(self.dims, other.dims))
            if self.dimensionless and not other.dimensionless:
                hint = other.display_unit
            elif other.dimensionless and not self.dimensionless:
                hint = self.display_unit
            else:
                hint = canonical_unit(dims)
            return Quantity(self.value * other.value, dims, hint)
        if isinstance(other, (int, float)):
            return Quantity(self.value * float(other), self.dims, self.display_unit)
        return NotImplemented

    def __rmul__(self, other: Any) -> "Quantity":
        return self.__mul__(other)

    def __truediv__(self, other: Any) -> "Quantity":
        if isinstance(other, Quantity):
            if other.value == 0:
                raise LAMError("القسمة على صفر غير مسموحة.")
            dims = tuple(a - b for a, b in zip(self.dims, other.dims))
            hint = canonical_unit(dims)
            return Quantity(self.value / other.value, dims, hint)
        if isinstance(other, (int, float)):
            if float(other) == 0:
                raise LAMError("القسمة على صفر غير مسموحة.")
            return Quantity(self.value / float(other), self.dims, self.display_unit)
        return NotImplemented

    def __rtruediv__(self, other: Any) -> "Quantity":
        if self.value == 0:
            raise LAMError("القسمة على صفر غير مسموحة.")
        if isinstance(other, (int, float)):
            dims = tuple(-x for x in self.dims)
            return Quantity(float(other) / self.value, dims, canonical_unit(dims))
        return NotImplemented

    def __pow__(self, exponent: Any) -> "Quantity":
        if isinstance(exponent, Quantity):
            if not exponent.dimensionless:
                raise LAMError("الأس يجب أن يكون عدداً بلا وحدة.")
            exponent = exponent.value
        if not isinstance(exponent, (int, float)):
            raise LAMError("الأس يجب أن يكون عدداً.")
        if self.value < 0 and not float(exponent).is_integer():
            raise LAMError("هذا الأس ينتج قيمة مركبة، والأعداد المركبة غير مفعّلة حالياً.")
        try:
            value = self.value ** float(exponent)
        except (ValueError, OverflowError) as exc:
            raise LAMError(f"تعذر حساب القوة: {exc}") from exc
        fraction = Fraction(float(exponent)).limit_denominator(1000)
        dims = tuple(x * fraction for x in self.dims)
        return Quantity(value, dims, canonical_unit(dims))

    def __neg__(self) -> "Quantity":
        return Quantity(-self.value, self.dims, self.display_unit)

    def __pos__(self) -> "Quantity":
        return self

    def __abs__(self) -> "Quantity":
        return Quantity(abs(self.value), self.dims, self.display_unit)

    def __bool__(self) -> bool:
        return self.value != 0

    def _compare(self, other: Any) -> float:
        other_q = self._coerce_add(other)
        return other_q.value

    def __lt__(self, other: Any) -> bool:
        return self.value < self._compare(other)

    def __le__(self, other: Any) -> bool:
        return self.value <= self._compare(other)

    def __gt__(self, other: Any) -> bool:
        return self.value > self._compare(other)

    def __ge__(self, other: Any) -> bool:
        return self.value >= self._compare(other)

    def __eq__(self, other: Any) -> bool:
        try:
            return self.dims == self._coerce_add(other).dims and math.isclose(
                self.value, self._compare(other), rel_tol=1e-12, abs_tol=1e-12
            )
        except (LAMError, TypeError):
            return False

    def __repr__(self) -> str:
        return format_value(self)


# Unit registry. Every factor converts the unit to SI base units.
UNIT_DEFS: dict[str, UnitDef] = {}


def _add_unit(names: tuple[str, ...], symbol: str, factor: float, dims: tuple[Fraction, ...]) -> None:
    first = names[0]
    definition = UnitDef(first, symbol, factor, dims)
    for name in names:
        UNIT_DEFS[name] = definition


_add_unit(("متر", "م", "meter", "metre", "m"), "m", 1.0, _dims(1, 0, 0, 0, 0, 0, 0))
_add_unit(("سنتيمتر", "سم", "cm"), "cm", 0.01, _dims(1, 0, 0, 0, 0, 0, 0))
_add_unit(("ملليمتر", "مليمتر", "مم", "mm"), "mm", 0.001, _dims(1, 0, 0, 0, 0, 0, 0))
_add_unit(("كيلومتر", "كم", "km"), "km", 1000.0, _dims(1, 0, 0, 0, 0, 0, 0))
_add_unit(("كيلوغرام", "كيلوجرام", "كغ", "kg"), "kg", 1.0, _dims(0, 1, 0, 0, 0, 0, 0))
_add_unit(("غرام", "جرام", "غ", "g"), "g", 0.001, _dims(0, 1, 0, 0, 0, 0, 0))
_add_unit(("طن", "tonne", "t"), "t", 1000.0, _dims(0, 1, 0, 0, 0, 0, 0))
_add_unit(("ثانية", "ث", "s", "sec"), "s", 1.0, _dims(0, 0, 1, 0, 0, 0, 0))
_add_unit(("مللي_ثانية", "ms"), "ms", 0.001, _dims(0, 0, 1, 0, 0, 0, 0))
_add_unit(("دقيقة", "min"), "min", 60.0, _dims(0, 0, 1, 0, 0, 0, 0))
_add_unit(("ساعة", "ساعه", "h", "hr"), "h", 3600.0, _dims(0, 0, 1, 0, 0, 0, 0))
_add_unit(("أمبير", "امبير", "A"), "A", 1.0, _dims(0, 0, 0, 1, 0, 0, 0))
_add_unit(("كلفن", "K"), "K", 1.0, _dims(0, 0, 0, 0, 1, 0, 0))
_add_unit(("مول", "mol"), "mol", 1.0, _dims(0, 0, 0, 0, 0, 1, 0))
_add_unit(("كانديلا", "شمعة", "cd"), "cd", 1.0, _dims(0, 0, 0, 0, 0, 0, 1))
_add_unit(("راديان", "rad"), "rad", 1.0, ZERO_DIMS)
_add_unit(("درجة", "درجات", "deg"), "deg", math.pi / 180.0, ZERO_DIMS)
_add_unit(("هرتز", "Hz"), "Hz", 1.0, _dims(0, 0, -1, 0, 0, 0, 0))
_add_unit(("نيوتن", "N"), "N", 1.0, _dims(1, 1, -2, 0, 0, 0, 0))
_add_unit(("جول", "J"), "J", 1.0, _dims(2, 1, -2, 0, 0, 0, 0))
_add_unit(("واط", "W"), "W", 1.0, _dims(2, 1, -3, 0, 0, 0, 0))
_add_unit(("باسكال", "Pa"), "Pa", 1.0, _dims(-1, 1, -2, 0, 0, 0, 0))
_add_unit(("كولوم", "C"), "C", 1.0, _dims(0, 0, 1, 1, 0, 0, 0))
_add_unit(("فولت", "V"), "V", 1.0, _dims(2, 1, -3, -1, 0, 0, 0))
_add_unit(("أوم", "اوم", "Ω", "ohm"), "Ω", 1.0, _dims(2, 1, -3, -2, 0, 0, 0))
_add_unit(("متر_لكل_ثانية", "m/s"), "m/s", 1.0, _dims(1, 0, -1, 0, 0, 0, 0))
_add_unit(("متر_لكل_ثانية_مربعة", "m/s²"), "m/s²", 1.0, _dims(1, 0, -2, 0, 0, 0, 0))
_add_unit(("متر_مربع", "m²"), "m²", 1.0, _dims(2, 0, 0, 0, 0, 0, 0))
_add_unit(("سنتيمتر_مربع", "cm²"), "cm²", 0.0001, _dims(2, 0, 0, 0, 0, 0, 0))
_add_unit(("متر_مكعب", "m³"), "m³", 1.0, _dims(3, 0, 0, 0, 0, 0, 0))
_add_unit(("لتر", "L"), "L", 0.001, _dims(3, 0, 0, 0, 0, 0, 0))
_add_unit(("ملليلتر", "mL"), "mL", 0.000001, _dims(3, 0, 0, 0, 0, 0, 0))
_add_unit(("كيلومتر_لكل_ساعة", "km/h"), "km/h", 1000.0 / 3600.0, _dims(1, 0, -1, 0, 0, 0, 0))
_add_unit(("كيلوغرام_لكل_متر_مكعب", "kg/m³"), "kg/m³", 1.0, _dims(-3, 1, 0, 0, 0, 0, 0))


CANONICAL_UNITS: dict[tuple[Fraction, ...], str] = {}
for _name in ("متر", "كيلوغرام", "ثانية", "أمبير", "كلفن", "مول", "كانديلا", "هرتز", "نيوتن", "جول", "واط", "باسكال", "كولوم", "فولت", "أوم", "متر_لكل_ثانية", "متر_لكل_ثانية_مربعة", "متر_مربع", "متر_مكعب", "كيلوغرام_لكل_متر_مكعب"):
    _unit = UNIT_DEFS[_name]
    CANONICAL_UNITS[_unit.dims] = _unit.symbol


def canonical_unit(dims: tuple[Fraction, ...]) -> str | None:
    if _is_zero_dims(dims):
        return None
    return CANONICAL_UNITS.get(tuple(dims))


def dimension_text(dims: tuple[Fraction, ...]) -> str:
    if _is_zero_dims(dims):
        return "بلا أبعاد"
    parts = []
    for symbol, power in zip(BASE_SYMBOLS, dims):
        if power == 0:
            continue
        power_text = "" if power == 1 else f"^{power}"
        parts.append(f"{symbol}{power_text}")
    return " · ".join(parts)


def format_value(value: Any) -> str:
    if not isinstance(value, Quantity):
        if isinstance(value, float):
            return _format_number(value)
        return str(value)
    if value.dimensionless:
        if value.display_unit == "deg":
            numeric = value.value / UNIT_DEFS["درجة"].factor
            return f"{_format_number(numeric)} deg"
        return _format_number(value.value)

    unit_name = value.display_unit or canonical_unit(value.dims)
    if unit_name:
        definition = UNIT_DEFS.get(unit_name)
        if definition and definition.dims == value.dims:
            numeric = value.value / definition.factor
            return f"{_format_number(numeric)} {definition.symbol}"
        if unit_name in ("m²", "m³"):
            return f"{_format_number(value.value)} {unit_name}"
    return f"{_format_number(value.value)} [{dimension_text(value.dims)}]"


def make_unit(name: str) -> Quantity:
    definition = UNIT_DEFS.get(name)
    if definition is None:
        raise LAMError(f"وحدة غير معروفة: {name}")
    return Quantity(definition.factor, definition.dims, definition.symbol)


def require_quantity(value: Any, label: str) -> Quantity:
    if not isinstance(value, Quantity):
        raise LAMError(f"{label} يجب أن يتضمن وحدة قياس؛ مثال: 5 * متر.")
    return value


def require_same_dimension(a: Any, b: Any, label: str = "المدخلات") -> tuple[Quantity, Quantity]:
    qa = require_quantity(a, label)
    qb = require_quantity(b, label)
    if qa.dims != qb.dims:
        raise LAMError(f"يجب أن تكون وحدات {label} متوافقة.")
    return qa, qb


def _require_length(value: Any, label: str) -> Quantity:
    q = require_quantity(value, label)
    if q.dims != UNIT_DEFS["متر"].dims:
        raise LAMError(f"{label} يجب أن تكون كمية طول، مثل المتر أو السنتيمتر.")
    if q.value <= 0:
        raise LAMError(f"{label} يجب أن تكون أكبر من صفر.")
    return q


def _geometry_rectangle(length: Any, width: Any) -> Quantity:
    a = _require_length(length, "الطول")
    b = _require_length(width, "العرض")
    return a * b


def _geometry_cuboid(length: Any, width: Any, height: Any) -> Quantity:
    a = _require_length(length, "الطول")
    b = _require_length(width, "العرض")
    c = _require_length(height, "الارتفاع")
    return a * b * c


def _circle_area(radius: Any) -> Quantity:
    r = _require_length(radius, "نصف القطر")
    return (r ** 2) * math.pi


def _circle_circumference(radius: Any) -> Quantity:
    r = _require_length(radius, "نصف القطر")
    return r * (2 * math.pi)


def _kinetic_energy(mass: Any, velocity: Any) -> Quantity:
    m = require_quantity(mass, "الكتلة")
    v = require_quantity(velocity, "السرعة")
    if m.dims != UNIT_DEFS["كيلوغرام"].dims:
        raise LAMError("الكتلة يجب أن تكون بوحدة كتلة مثل kg.")
    if v.dims != UNIT_DEFS["متر_لكل_ثانية"].dims:
        raise LAMError("السرعة يجب أن تكون بوحدة سرعة مثل m/s.")
    return 0.5 * m * (v ** 2)


def _gravitational_energy(mass: Any, gravity: Any, height: Any) -> Quantity:
    m = require_quantity(mass, "الكتلة")
    g = require_quantity(gravity, "تسارع الجاذبية")
    h = require_quantity(height, "الارتفاع")
    if m.dims != UNIT_DEFS["كيلوغرام"].dims:
        raise LAMError("الكتلة يجب أن تكون بوحدة كتلة.")
    if m.value <= 0:
        raise LAMError("الكتلة يجب أن تكون أكبر من صفر.")
    if g.dims != UNIT_DEFS["متر_لكل_ثانية_مربعة"].dims:
        raise LAMError("تسارع الجاذبية يجب أن تكون وحدته m/s².")
    if h.dims != UNIT_DEFS["متر"].dims:
        raise LAMError("الارتفاع يجب أن يكون بوحدة طول.")
    return m * g * h


def _pressure(force: Any, area: Any) -> Quantity:
    f = require_quantity(force, "القوة")
    a = require_quantity(area, "المساحة")
    if f.dims != UNIT_DEFS["نيوتن"].dims:
        raise LAMError("القوة يجب أن تكون بوحدة نيوتن.")
    if a.dims != UNIT_DEFS["متر_مربع"].dims:
        raise LAMError("المساحة يجب أن تكون بوحدة مساحة.")
    if a.value <= 0:
        raise LAMError("المساحة يجب أن تكون أكبر من صفر.")
    return f / a


def _ohms_law(voltage: Any, resistance: Any) -> Quantity:
    v = require_quantity(voltage, "الجهد الكهربائي")
    r = require_quantity(resistance, "المقاومة")
    if v.dims != UNIT_DEFS["فولت"].dims:
        raise LAMError("الجهد يجب أن يكون بوحدة فولت.")
    if r.dims != UNIT_DEFS["أوم"].dims:
        raise LAMError("المقاومة يجب أن تكون بوحدة أوم.")
    if r.value <= 0:
        raise LAMError("المقاومة يجب أن تكون أكبر من صفر.")
    return v / r


def _newton_second_law(mass: Any, acceleration: Any) -> Quantity:
    m = require_quantity(mass, "الكتلة")
    a = require_quantity(acceleration, "التسارع")
    if m.dims != UNIT_DEFS["كيلوغرام"].dims:
        raise LAMError("الكتلة يجب أن تكون بوحدة كتلة.")
    if m.value <= 0:
        raise LAMError("الكتلة يجب أن تكون أكبر من صفر.")
    if a.dims != UNIT_DEFS["متر_لكل_ثانية_مربعة"].dims:
        raise LAMError("التسارع يجب أن تكون وحدته m/s².")
    return m * a


def _mass_density(mass: Any, volume: Any) -> Quantity:
    m = require_quantity(mass, "الكتلة")
    v = require_quantity(volume, "الحجم")
    if m.dims != UNIT_DEFS["كيلوغرام"].dims:
        raise LAMError("الكتلة يجب أن تكون بوحدة كتلة.")
    if v.dims != UNIT_DEFS["متر_مكعب"].dims:
        raise LAMError("الحجم يجب أن يكون بوحدة m³ أو ما يكافئها.")
    if m.value <= 0 or v.value <= 0:
        raise LAMError("الكتلة والحجم يجب أن يكونا أكبر من صفر.")
    return m / v


def _electrical_power(voltage: Any, current: Any) -> Quantity:
    v = require_quantity(voltage, "الجهد الكهربائي")
    i = require_quantity(current, "التيار الكهربائي")
    if v.dims != UNIT_DEFS["فولت"].dims:
        raise LAMError("الجهد يجب أن يكون بوحدة فولت.")
    if i.dims != UNIT_DEFS["أمبير"].dims:
        raise LAMError("التيار يجب أن يكون بوحدة أمبير.")
    return v * i


def _electrical_energy(voltage: Any, current: Any, duration: Any) -> Quantity:
    power = _electrical_power(voltage, current)
    time = require_quantity(duration, "المدة الزمنية")
    if time.dims != UNIT_DEFS["ثانية"].dims:
        raise LAMError("المدة الزمنية يجب أن تكون بوحدة ثانية.")
    if time.value <= 0:
        raise LAMError("المدة الزمنية يجب أن تكون أكبر من صفر.")
    return power * time


def _sqrt(value: Any) -> Any:
    if isinstance(value, Quantity):
        if value.value < 0:
            raise LAMError("الجذر التربيعي لعدد سالب يحتاج إلى الأعداد المركبة.")
        return value ** 0.5
    if value < 0:
        raise LAMError("الجذر التربيعي لعدد سالب غير متاح في المجال الحقيقي.")
    return math.sqrt(value)


def _trig(function: Callable[[float], float], value: Any, name: str) -> float:
    if isinstance(value, Quantity):
        if not value.dimensionless:
            raise LAMError(f"الدالة {name} تحتاج زاوية أو قيمة بلا وحدة.")
        return function(value.value)
    return function(float(value))


def _convert(value: Any, target_name: str) -> Quantity:
    q = require_quantity(value, "القيمة")
    definition = UNIT_DEFS.get(target_name)
    if definition is None:
        raise LAMError(f"وحدة التحويل غير معروفة: {target_name}")
    if q.dims != definition.dims:
        raise LAMError(
            f"لا يمكن التحويل من ({dimension_text(q.dims)}) إلى ({definition.symbol})."
        )
    return Quantity(q.value, q.dims, definition.symbol)


def _value_in_unit(value: Any, target_name: str) -> float:
    converted = _convert(value, target_name)
    definition = UNIT_DEFS[target_name]
    return converted.value / definition.factor


def _print(*values: Any) -> None:
    print(" ".join(format_value(value) for value in values))


def _print_dimensions(value: Any) -> None:
    q = require_quantity(value, "القيمة")
    print(dimension_text(q.dims))


def _check_dimensions(value: Any, expected_unit: str) -> bool:
    q = require_quantity(value, "القيمة")
    definition = UNIT_DEFS.get(expected_unit)
    if definition is None:
        raise LAMError(f"وحدة غير معروفة: {expected_unit}")
    if q.dims != definition.dims:
        raise LAMError(
            f"فشل التحقق: أبعاد القيمة ({dimension_text(q.dims)}) "
            f"لا تطابق الوحدة ({definition.symbol})."
        )
    print(f"صحيح: الأبعاد متوافقة مع {definition.symbol}.")
    return True


def _dimensionless_math(function: Callable[[float], float], value: Any, name: str) -> float:
    if isinstance(value, Quantity):
        if not value.dimensionless:
            raise LAMError(f"الدالة {name} تقبل قيمة بلا وحدة فقط.")
        value = value.value
    return function(float(value))


def _quadratic_roots(a: Any, b: Any, c: Any) -> tuple[float, ...]:
    """Solve a*x^2 + b*x + c = 0 for real numeric coefficients."""
    values = (a, b, c)
    if any(isinstance(value, Quantity) and not value.dimensionless for value in values):
        raise LAMError("معاملات المعادلة التربيعية يجب أن تكون بلا وحدات في هذا الإصدار.")
    numbers = [value.value if isinstance(value, Quantity) else float(value) for value in values]
    a_num, b_num, c_num = numbers
    if math.isclose(a_num, 0.0, abs_tol=1e-15):
        if math.isclose(b_num, 0.0, abs_tol=1e-15):
            raise LAMError("المعادلة ليست تربيعية ولا خطية قابلة للحل.")
        return (-c_num / b_num,)
    discriminant = b_num * b_num - 4 * a_num * c_num
    if discriminant < 0:
        raise LAMError("لا توجد جذور حقيقية؛ المميز سالب. الأعداد المركبة ستضاف لاحقاً.")
    root = math.sqrt(discriminant)
    return ((-b_num - root) / (2 * a_num), (-b_num + root) / (2 * a_num))


# Mathematical and engineering names available to LAM programs.
BUILTINS: dict[str, Any] = {
    "اطبع": _print,
    "طباعة": _print,
    "print": _print,
    "اطبع_الأبعاد": _print_dimensions,
    "اطبع_الابعاد": _print_dimensions,
    "الأبعاد": lambda x: dimension_text(require_quantity(x, "القيمة").dims),
    "الابعاد": lambda x: dimension_text(require_quantity(x, "القيمة").dims),
    "حوّل": _convert,
    "حول": _convert,
    "قيمة_بوحدة": _value_in_unit,
    "تحقق_الوحدة": _check_dimensions,
    "مساحة_مستطيل": _geometry_rectangle,
    "مساحة_دائرة": _circle_area,
    "محيط_دائرة": _circle_circumference,
    "طاقة_حركية": _kinetic_energy,
    "طاقة_وضع_جاذبية": _gravitational_energy,
    "ضغط": _pressure,
    "قانون_أوم": _ohms_law,
    "قانون_نيوتن_الثاني": _newton_second_law,
    "كثافة_كتلية": _mass_density,
    "قدرة_كهربائية": _electrical_power,
    "طاقة_كهربائية": _electrical_energy,
    "حجم_متوازي_المستطيلات": _geometry_cuboid,
    "جذر": _sqrt,
    "sqrt": _sqrt,
    "جيب": lambda x: _trig(math.sin, x, "جيب"),
    "sin": lambda x: _trig(math.sin, x, "sin"),
    "جيب_تمام": lambda x: _trig(math.cos, x, "جيب تمام"),
    "cos": lambda x: _trig(math.cos, x, "cos"),
    "ظل": lambda x: _trig(math.tan, x, "ظل"),
    "tan": lambda x: _trig(math.tan, x, "tan"),
    "لوغاريتم": lambda x: _dimensionless_math(math.log, x, "اللوغاريتم"),
    "log": lambda x: _dimensionless_math(math.log, x, "log"),
    "لوغاريتم_عشري": lambda x: _dimensionless_math(math.log10, x, "اللوغاريتم العشري"),
    "exp": lambda x: _dimensionless_math(math.exp, x, "exp"),
    "اس": lambda x: _dimensionless_math(math.exp, x, "الأس الأسي"),
    "حل_معادلة_تربيعية": _quadratic_roots,
    "جذور_تربيعية": _quadratic_roots,
    "قيمة_مطلقة": abs,
    "abs": abs,
    "تقريب": round,
    "round": round,
    "أدنى": min,
    "أعلى": max,
    "pi": math.pi,
    "π": math.pi,
    "باي": math.pi,
    "ط": math.pi,
    "e": math.e,
    "ثابت_الجاذبية_الأرضية": Quantity(9.80665, _dims(1, 0, -2, 0, 0, 0, 0), "m/s²"),
    "g_قياسي": Quantity(9.80665, _dims(1, 0, -2, 0, 0, 0, 0), "m/s²"),
}

for _unit_name in UNIT_DEFS:
    BUILTINS[_unit_name] = make_unit(_unit_name)



def normalize_expression(expression: str) -> str:
    """Translate mathematical glyphs and Arabic logical keywords outside strings."""
    keyword_map = {"صح": "True", "خطأ": "False", "و": "and", "أو": "or", "ليس": "not"}
    output: list[str] = []
    index = 0
    quote: str | None = None
    escaped = False
    while index < len(expression):
        char = expression[index]
        if quote is not None:
            output.append(char)
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == quote:
                quote = None
            index += 1
            continue
        if char in ("\"", "'"):
            quote = char
            output.append(char)
            index += 1
            continue
        if char == "×":
            output.append("*")
            index += 1
            continue
        if char == "÷":
            output.append("/")
            index += 1
            continue
        if char == "^":
            output.append("**")
            index += 1
            continue
        if char.isalpha() or char == "_":
            end = index + 1
            while end < len(expression) and (expression[end].isalnum() or expression[end] == "_"):
                end += 1
            word = expression[index:end]
            output.append(keyword_map.get(word, word))
            index = end
            continue
        output.append(char)
        index += 1
    return "".join(output)

class SafeExpression:
    """Evaluate a deliberately small Python-like expression AST safely."""

    BINOPS: dict[type, Callable[[Any, Any], Any]] = {
        ast.Add: operator.add,
        ast.Sub: operator.sub,
        ast.Mult: operator.mul,
        ast.Div: operator.truediv,
        ast.Pow: operator.pow,
        ast.Mod: operator.mod,
    }
    UNARYOPS: dict[type, Callable[[Any], Any]] = {
        ast.UAdd: operator.pos,
        ast.USub: operator.neg,
        ast.Not: operator.not_,
    }
    CMPOPS: dict[type, Callable[[Any, Any], bool]] = {
        ast.Eq: operator.eq,
        ast.NotEq: operator.ne,
        ast.Lt: operator.lt,
        ast.LtE: operator.le,
        ast.Gt: operator.gt,
        ast.GtE: operator.ge,
    }

    def __init__(self, environment: dict[str, Any]):
        self.environment = environment

    def evaluate(self, expression: str) -> Any:
        expression = normalize_expression(expression.strip())
        try:
            tree = ast.parse(expression, mode="eval")
        except SyntaxError as exc:
            raise LAMError(f"صياغة التعبير غير صحيحة: {exc.msg}") from exc
        return self._node(tree.body)

    def _node(self, node: ast.AST) -> Any:
        if isinstance(node, ast.Constant):
            if isinstance(node.value, (int, float, str, bool)) or node.value is None:
                return node.value
            raise LAMError("نوع قيمة غير مدعوم.")

        if isinstance(node, ast.Name):
            if node.id in self.environment:
                return self.environment[node.id]
            raise LAMError(f"اسم أو وحدة غير معروفة: {node.id}")

        if isinstance(node, ast.BinOp):
            operation = self.BINOPS.get(type(node.op))
            if operation is None:
                raise LAMError("عامل حسابي غير مدعوم.")
            left = self._node(node.left)
            right = self._node(node.right)
            try:
                return operation(left, right)
            except LAMError:
                raise
            except ZeroDivisionError as exc:
                raise LAMError("القسمة على صفر غير مسموحة.") from exc
            except (TypeError, ValueError, OverflowError) as exc:
                raise LAMError(f"تعذر تنفيذ العملية: {exc}") from exc

        if isinstance(node, ast.UnaryOp):
            operation = self.UNARYOPS.get(type(node.op))
            if operation is None:
                raise LAMError("عملية أحادية غير مدعومة.")
            return operation(self._node(node.operand))

        if isinstance(node, ast.Call):
            if not isinstance(node.func, ast.Name):
                raise LAMError("يسمح باستدعاء الدوال المعروفة فقط.")
            function = self.environment.get(node.func.id)
            if not callable(function):
                raise LAMError(f"هذه ليست دالة معروفة: {node.func.id}")
            if node.keywords:
                raise LAMError("المعاملات المسماة غير مدعومة في هذا الإصدار.")
            args = [self._node(arg) for arg in node.args]
            try:
                return function(*args)
            except LAMError:
                raise
            except (TypeError, ValueError, ZeroDivisionError, OverflowError) as exc:
                raise LAMError(f"خطأ داخل الدالة {node.func.id}: {exc}") from exc

        if isinstance(node, ast.Compare):
            left = self._node(node.left)
            for operation_node, comparator in zip(node.ops, node.comparators):
                operation = self.CMPOPS.get(type(operation_node))
                if operation is None:
                    raise LAMError("نوع مقارنة غير مدعوم.")
                right = self._node(comparator)
                try:
                    if not operation(left, right):
                        return False
                except LAMError:
                    raise
                except TypeError as exc:
                    raise LAMError(f"تعذر إجراء المقارنة: {exc}") from exc
                left = right
            return True

        if isinstance(node, ast.BoolOp):
            if isinstance(node.op, ast.And):
                for item in node.values:
                    if not bool(self._node(item)):
                        return False
                return True
            if isinstance(node.op, ast.Or):
                for item in node.values:
                    if bool(self._node(item)):
                        return True
                return False

        if isinstance(node, ast.IfExp):
            condition = self._node(node.test)
            return self._node(node.body if condition else node.orelse)

        if isinstance(node, (ast.List, ast.Tuple)):
            values = [self._node(item) for item in node.elts]
            return values if isinstance(node, ast.List) else tuple(values)

        raise LAMError(f"هذا التركيب غير مسموح في التعبيرات: {type(node).__name__}")


DECLARATION_RE = re.compile(r"^(?:دع|let|متغير|ثابت|احسب)\s+([\w\u0600-\u06FF]+)\s*=\s*(.+)$", re.UNICODE)
ASSIGNMENT_RE = re.compile(r"^([\w\u0600-\u06FF]+)\s*=(?!=)\s*(.+)$", re.UNICODE)
IDENTIFIER_RE = re.compile(r"^[\w\u0600-\u06FF]+$", re.UNICODE)


def strip_comment(line: str) -> str:
    quote: str | None = None
    escaped = False
    index = 0
    while index < len(line):
        char = line[index]
        if escaped:
            escaped = False
        elif char == "\\" and quote:
            escaped = True
        elif quote:
            if char == quote:
                quote = None
        elif char in ("\"", "'"):
            quote = char
        elif line.startswith("//", index) or char == "#":
            return line[:index]
        index += 1
    return line


class LAMParser:
    """Line-oriented parser with nested if/while/function blocks."""

    def __init__(self, source: str):
        normalized = re.sub(r"}\s*(?:وإلا|else)\s*{", "}\nelse {\n", source)
        self.lines: list[tuple[int, str]] = []
        for number, raw in enumerate(normalized.splitlines(), start=1):
            clean = strip_comment(raw).strip()
            if clean:
                self.lines.append((number, clean.rstrip(";").strip()))
        self.pos = 0

    def current(self) -> tuple[int, str] | None:
        return self.lines[self.pos] if self.pos < len(self.lines) else None

    def parse(self) -> list[tuple[Any, ...]]:
        body = self._block(expect_close=False)
        if self.pos < len(self.lines):
            number, line = self.lines[self.pos]
            raise LAMError(f"السطر {number}: قوس إغلاق غير متوقع أو صياغة غير مفهومة: {line}")
        return body

    def _block(self, expect_close: bool) -> list[tuple[Any, ...]]:
        statements: list[tuple[Any, ...]] = []
        while self.pos < len(self.lines):
            number, line = self.lines[self.pos]
            if line == "}":
                if not expect_close:
                    raise LAMError(f"السطر {number}: قوس إغلاق غير متوقع.")
                self.pos += 1
                return statements
            statements.append(self._statement())
        if expect_close:
            raise LAMError("نهاية الملف قبل إغلاق كتلة { ... }.")
        return statements

    def _statement(self) -> tuple[Any, ...]:
        number, line = self.lines[self.pos]

        if line.startswith(("إذا ", "if ")) and line.endswith("{"):
            condition = re.sub(r"^(?:إذا|if)\s+", "", line)[:-1].strip()
            self.pos += 1
            yes = self._block(expect_close=True)
            no = None
            if self.current() and self.current()[1] in ("else {", "وإلا {"):
                self.pos += 1
                no = self._block(expect_close=True)
            return ("if", condition, yes, no, number)

        if line.startswith(("طالما ", "while ")) and line.endswith("{"):
            condition = re.sub(r"^(?:طالما|while)\s+", "", line)[:-1].strip()
            self.pos += 1
            body = self._block(expect_close=True)
            return ("while", condition, body, number)

        fn_match = re.match(r"^(?:دالة|fn|function)\s+([\w\u0600-\u06FF]+)\s*\((.*?)\)\s*\{$", line, re.UNICODE)
        if fn_match:
            name, raw_params = fn_match.groups()
            params = [part.strip() for part in raw_params.split(",") if part.strip()]
            if any(not IDENTIFIER_RE.match(param) for param in params):
                raise LAMError(f"السطر {number}: اسم معامل غير صالح في الدالة {name}.")
            if len(set(params)) != len(params):
                raise LAMError(f"السطر {number}: يوجد معامل مكرر في الدالة {name}.")
            self.pos += 1
            body = self._block(expect_close=True)
            return ("function", name, params, body, number)

        if line in ("else {", "وإلا {"):
            raise LAMError(f"السطر {number}: وإلا لا تأتي إلا بعد إذا.")

        if line in ("break", "اكسر"):
            self.pos += 1
            return ("break", number)
        if line in ("continue", "تابع"):
            self.pos += 1
            return ("continue", number)

        if line.startswith(("أرجع", "return")):
            raw = re.sub(r"^(?:أرجع|return)\s*", "", line).strip()
            self.pos += 1
            return ("return", raw or "None", number)

        declaration = DECLARATION_RE.match(line)
        if declaration:
            name, expression = declaration.groups()
            is_constant = line.startswith("ثابت")
            self.pos += 1
            return ("declare", name, expression, is_constant, number)

        assignment = ASSIGNMENT_RE.match(line)
        if assignment:
            name, expression = assignment.groups()
            self.pos += 1
            return ("assign", name, expression, number)

        if line.endswith("{"):
            raise LAMError(f"السطر {number}: نوع كتلة غير معروف: {line}")

        self.pos += 1
        return ("expression", line, number)


class ReturnSignal(Exception):
    def __init__(self, value: Any):
        self.value = value


class BreakSignal(Exception):
    pass


class ContinueSignal(Exception):
    pass


class LAMFunction:
    def __init__(self, interpreter: "LAMInterpreter", params: list[str], body: list[tuple[Any, ...]], closure: dict[str, Any]):
        self.interpreter = interpreter
        self.params = params
        self.body = body
        self.closure = closure

    def __call__(self, *args: Any) -> Any:
        if len(args) != len(self.params):
            raise LAMError(f"الدالة تتطلب {len(self.params)} معاملات، لكن وصل {len(args)}.")
        local_env = self.closure.copy()
        local_constants = set(self.interpreter.constants)
        for name, value in zip(self.params, args):
            local_env[name] = value
        try:
            self.interpreter._execute_block(self.body, local_env, local_constants, in_function=True)
        except ReturnSignal as result:
            return result.value
        return None


class LAMInterpreter:
    def __init__(self) -> None:
        self.environment = dict(BUILTINS)
        self.constants: set[str] = set()

    def _eval(self, expression: str, environment: dict[str, Any]) -> Any:
        return SafeExpression(environment).evaluate(expression)

    def _execute_block(
        self,
        body: list[tuple[Any, ...]],
        environment: dict[str, Any],
        constants: set[str],
        in_function: bool = False,
        in_loop: bool = False,
    ) -> None:
        for statement in body:
            kind = statement[0]
            try:
                if kind == "declare":
                    _, name, expression, is_constant, number = statement
                    if name in constants or name in BUILTINS:
                        raise LAMError(f"لا يمكن إعادة تعريف الاسم المحجوز أو الثابت: {name}")
                    environment[name] = self._eval(expression, environment)
                    if is_constant:
                        constants.add(name)

                elif kind == "assign":
                    _, name, expression, number = statement
                    if name not in environment:
                        raise LAMError(f"المتغير غير معرّف: {name}. استخدم دع {name} = ... أولاً.")
                    if name in constants or name in BUILTINS:
                        raise LAMError(f"لا يمكن تعديل الثابت أو الاسم المحجوز: {name}")
                    environment[name] = self._eval(expression, environment)

                elif kind == "expression":
                    _, expression, number = statement
                    self._eval(expression, environment)

                elif kind == "if":
                    _, condition, yes, no, number = statement
                    if bool(self._eval(condition, environment)):
                        self._execute_block(yes, environment, constants, in_function, in_loop)
                    elif no is not None:
                        self._execute_block(no, environment, constants, in_function, in_loop)

                elif kind == "while":
                    _, condition, block, number = statement
                    iterations = 0
                    while bool(self._eval(condition, environment)):
                        try:
                            self._execute_block(block, environment, constants, in_function, in_loop=True)
                        except ContinueSignal:
                            pass
                        except BreakSignal:
                            break
                        iterations += 1
                        if iterations > 100000:
                            raise LAMError("تجاوزت الحلقة الحد الآمن البالغ 100000 دورة.")

                elif kind == "function":
                    _, name, params, block, number = statement
                    if name in BUILTINS or name in constants:
                        raise LAMError(f"لا يمكن إعادة تعريف الاسم المحجوز: {name}")
                    environment[name] = LAMFunction(self, params, block, environment)

                elif kind == "return":
                    _, expression, number = statement
                    if not in_function:
                        raise LAMError("أرجع لا تستخدم إلا داخل دالة.")
                    raise ReturnSignal(self._eval(expression, environment))

                elif kind == "break":
                    if not in_loop:
                        raise LAMError("اكسر لا تستخدم إلا داخل حلقة طالما.")
                    raise BreakSignal

                elif kind == "continue":
                    if not in_loop:
                        raise LAMError("تابع لا تستخدم إلا داخل حلقة طالما.")
                    raise ContinueSignal

            except LAMError as exc:
                raise LAMError(f"السطر {statement[-1]}: {exc}") from exc
            except (ReturnSignal, BreakSignal, ContinueSignal):
                raise
            except Exception as exc:
                raise LAMError(f"السطر {statement[-1]}: {exc}") from exc

    def execute_line(self, line: str) -> None:
        parser = LAMParser(line)
        body = parser.parse()
        self._execute_block(body, self.environment, self.constants)

    def run(self, source: str, filename: str = "<memory>") -> None:
        try:
            body = LAMParser(source).parse()
            self._execute_block(body, self.environment, self.constants)
        except LAMError as exc:
            message = str(exc)
            if filename not in message:
                raise LAMError(f"{filename}: {message}") from exc
            raise


def run_file(filename: str) -> int:
    path = Path(filename)
    if path.suffix != ".lam":
        print("LAM Error: يجب أن ينتهي اسم الملف بالامتداد .lam", file=sys.stderr)
        return 2
    try:
        source = path.read_text(encoding="utf-8")
    except OSError as exc:
        print(f"LAM Error: لا يمكن قراءة الملف: {exc}", file=sys.stderr)
        return 2
    try:
        LAMInterpreter().run(source, str(path))
    except LAMError as exc:
        print(f"LAM Error: {exc}", file=sys.stderr)
        return 1
    return 0


def repl() -> int:
    print(f"LAM-E — LAMRABTI-LANG v{VERSION}")
    print("اكتب تعبيراً أو أمراً. للخروج اكتب: خروج")
    interpreter = LAMInterpreter()
    while True:
        try:
            line = input("لام> ")
        except (EOFError, KeyboardInterrupt):
            print()
            return 0
        if line.strip() in ("خروج", "exit", "quit"):
            return 0
        try:
            interpreter.execute_line(line)
        except LAMError as exc:
            print(f"خطأ: {exc}")


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if not args:
        return repl()
    if args[0] in ("-V", "--version"):
        print(f"LAM-E — LAMRABTI-LANG {VERSION}")
        return 0
    if args[0] in ("-h", "--help"):
        print(f"LAM-E — LAMRABTI-LANG {VERSION}")
        print("الاستخدام: lam <ملف_حسابات.lam> | lam")
        print("مثال: lam examples/physics_force.lam")
        print("لوحة الرسم الهندسي 2D: lam-studio")
        return 0
    return run_file(args[0])


if __name__ == "__main__":
    raise SystemExit(main())
