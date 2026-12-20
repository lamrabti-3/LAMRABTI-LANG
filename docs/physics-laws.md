# Physics formula notes — LAM-E 0.8.1

This file records the formulas currently exposed by the prototype and their limits. It is not a complete physics reference.

| LAM function | Formula | Current assumptions / scope |
|---|---|---|
| `قانون_نيوتن_الثاني(m, a)` | `F = m a` | Scalar magnitude calculation for constant mass. Vector direction and multi-force systems are not modelled yet. |
| `طاقة_حركية(m, v)` | `K = ½ m v²` | Classical mechanics; use when speeds are much smaller than the speed of light. |
| `طاقة_وضع_جاذبية(m, g, h)` | `U = m g h` | Uniform gravitational field, typically near Earth's surface; height is measured from a chosen reference level. |
| `ضغط(F, A)` | `p = F / A` | Average normal pressure based on force divided by area. A full stress tensor is not modelled. |
| `قانون_أوم(V, R)` | `I = V / R` | Ohmic element under conditions where resistance is approximately constant. |
| `قدرة_كهربائية(V, I)` | `P = V I` | Instantaneous or DC power for the supplied voltage/current values; AC phase and power factor are not included. |
| `طاقة_كهربائية(V, I, t)` | `E = V I t` | Constant voltage and current over the supplied time interval. |
| `كثافة_كتلية(m, V)` | `ρ = m / V` | Uniform average mass density. |

## Dimensional validation

LAM stores values in SI base units. Before an operation, it checks dimensional compatibility. For example, the dimensions of force are `M·L·T⁻²`, equivalent to the newton. A sum such as length + time is rejected.

## Numerical accuracy

The current engine uses Python floating-point (`binary64`) arithmetic. Printed values are rounded for readability; calculations retain the underlying floating-point value. This is not arbitrary-precision arithmetic, and the prototype does not yet propagate measurement uncertainty or numerical error bounds.

## Not implemented yet

Relativistic mechanics, quantum models, vector and tensor fields, differential-equation solvers, fluid/thermal field simulation, AC phasors, finite-element analysis, structural code checks, and material failure models require dedicated implementations and tests. Do not treat this prototype as a safety certification tool.
