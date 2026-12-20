# Four-storey house example

File: `examples/house-4-floors.lam`

- Four plan views: ground, first, second, and third floors.
- Front elevation.
- External footprint: 12.00 m × 10.00 m on every floor.
- Floor-to-floor height: 3.20 m.
- Roof slab elevation: +12.80 m.
- Indicative parapet top: +13.80 m.
- 411 drawing operations, all with unique names.

## Studio layer mapping

The example is arranged as five distinct regions on the drawing sheet. The layer selector isolates the correct region by coordinates, including free-standing room labels whose visible text is not prefixed with the floor name:

| Layer | Operations |
|---|---:|
| Ground floor | 77 |
| Floor 1 | 92 |
| Floor 2 | 92 |
| Floor 3 | 92 |
| Front elevation | 58 |
| Total | 411 |

## Validate

```bash
python tools/check_house.py
python -m unittest discover -s tests -v
```

## Limitations

This is a conceptual 2D drawing, not a 3D BIM model or a construction/permit set. The drawing's dimensions and syntax are checked, but the model does not establish structural adequacy, fire safety, accessibility, legal compliance, or buildability. It contains no site survey, soil investigation, wind/seismic design, foundation design, reinforcement schedule, or verified structural load analysis. Do not use it for construction without review and redesign by locally licensed architecture and structural professionals.
