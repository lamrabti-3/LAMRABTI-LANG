# LAM-E 2D Drawing Language — 0.8.1

This document specifies the initial drawing commands implemented by the local LAM-E Studio.

## Coordinate system

- The drawing is a Cartesian plane.
- The origin is `(0, 0)`.
- Positive X points to the right; positive Y points upward.
- All coordinates and dimensions use the unit selected by `وحدات`.
- The initial unit is metres. Supported units are `متر`, `سنتيمتر` and `ملليمتر`.
- `شبكة = 0.5` sets the paper grid interval in the selected unit.

## Commands

### Line / wall

```lam
خط "الجدار الشرقي" من (8, 0) إلى (8, 6) سماكة 0.20 لون "أسود"
جدار "فاصل داخلي" من (4, 0) إلى (4, 6)
خط "خط مائل" من (0, 0) طول 5 زاوية 30 سماكة 0.05 لون "ذهبي"
```

The polar form calculates the endpoint from its start coordinate, length and angle in degrees measured counterclockwise from positive X. A line must have positive length. Thickness must be positive. If thickness is omitted, the default is `0.04` drawing units.

### Rectangle

```lam
مستطيل "غرفة النوم" عند (0, 0) طول 4 عرض 3 سماكة 0.08 لون "أزرق"
```

The given point is the lower-left corner. Length and width must both be positive.

### Circle

```lam
دائرة "عمود" مركز (2, 2) نصف_قطر 0.25 لون "ذهبي"
```

The radius and optional stroke thickness must be positive.

### Door symbol

```lam
باب "الباب الرئيسي" من (3, 0) إلى (4, 0) اتجاه "داخل"
```

The first coordinate is the hinge. The endpoint pair defines the opening width. The current implementation draws a leaf and a quarter-circle swing indicator. `اتجاه` accepts `داخل` or `خارج`. This is a plan symbol only; it does not cut a physical opening into a wall solid.

### Window symbol

```lam
نافذة "نافذة الواجهة" من (5, 6) إلى (6.5, 6)
```

The endpoint pair defines the window span. The studio draws the two frame lines. This is a 2D plan symbol, not a parametric window assembly.

### Dimension

```lam
قياس "واجهة المنزل" من (0, 0) إلى (8, 0)
قياس "الواجهة الثانية" من (0, 0) إلى (8, 0) إزاحة 1.5
```

The displayed distance is calculated using the Euclidean distance:

`d = sqrt((x2 - x1)^2 + (y2 - y1)^2)`

The result is shown in the selected drawing unit. Optional `إزاحة` moves the dimension line perpendicular to the measured line, in the selected drawing unit. Positive and negative values select opposite sides. If omitted, nearby parallel dimensions are automatically placed in separate lanes. Dimension text remains horizontal for readability, even for sloping or vertical measurements.

### Text and point

```lam
اكتب "الصالون" عند (5.5, 2)
نقطة "مرجع" عند (0, 0) لون "أحمر"
```

## Colors

Built-in names include `أسود`, `أبيض`, `أزرق`, `أحمر`, `أخضر`, `ذهبي`, `رمادي` and `بنفسجي`. Hex colors such as `#b58a32` are also accepted.

## Validation in 0.4.0

The compiler rejects unknown commands, malformed coordinates, duplicate element names, non-finite numbers, zero-length lines, zero-length dimensions, non-positive rectangle dimensions, non-positive circle radii, invalid stroke widths and unknown colors. Errors include a source line number when available.

The current version includes zoom, pan, fit-to-drawing, grid visibility and SVG export. The bridge example is an educational 2D schematic, not a verified bridge design.

The current version does not yet perform topological validation (intersections, closed contours, wall connectivity), architectural code checks, structural calculations, 3D solid generation or manufacturing validation. Those require later dedicated geometry and engineering modules.
