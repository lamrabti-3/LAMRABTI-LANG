import contextlib
import io
import math
import unittest

from lam import LAMError, LAMInterpreter, SafeExpression, _convert


class ScientificCoreTests(unittest.TestCase):
    def setUp(self):
        self.env = LAMInterpreter().environment

    def test_force_is_newton(self):
        value = SafeExpression(self.env).evaluate(
            "10 * كيلوغرام * (9.81 * متر_لكل_ثانية_مربعة)"
        )
        self.assertEqual(value.dims, self.env["نيوتن"].dims)
        self.assertAlmostEqual(value.value, 98.1)

    def test_incompatible_addition_fails(self):
        with self.assertRaises(LAMError):
            SafeExpression(self.env).evaluate("5 * متر + 2 * ثانية")

    def test_compatible_addition_converts_in_si(self):
        value = SafeExpression(self.env).evaluate("1 * متر + 100 * سنتيمتر")
        self.assertAlmostEqual(value.value, 2.0)

    def test_unit_conversion(self):
        area = SafeExpression(self.env).evaluate("مساحة_مستطيل(6 * متر, 5 * متر)")
        cm2 = _convert(area, "cm²")
        self.assertAlmostEqual(cm2.value / 0.0001, 300000.0)

    def test_geometry_rejects_time_as_length(self):
        with self.assertRaises(LAMError):
            SafeExpression(self.env).evaluate("مساحة_مستطيل(6 * ثانية, 5 * ثانية)")

    def test_geometry_rejects_nonpositive_length(self):
        with self.assertRaises(LAMError):
            SafeExpression(self.env).evaluate("مساحة_مستطيل(-6 * متر, 5 * متر)")

    def test_circle_area(self):
        area = SafeExpression(self.env).evaluate("مساحة_دائرة(2 * متر)")
        self.assertAlmostEqual(area.value, 4 * math.pi)

    def test_sine_degrees(self):
        value = SafeExpression(self.env).evaluate("جيب(90 * درجة)")
        self.assertAlmostEqual(value, 1.0)

    def test_quadratic_roots(self):
        roots = SafeExpression(self.env).evaluate("حل_معادلة_تربيعية(1, -5, 6)")
        self.assertAlmostEqual(roots[0], 2.0)
        self.assertAlmostEqual(roots[1], 3.0)

    def test_newton_law_and_electrical_power(self):
        force = SafeExpression(self.env).evaluate(
            "قانون_نيوتن_الثاني(10 * كيلوغرام, 9.81 * متر_لكل_ثانية_مربعة)"
        )
        self.assertEqual(force.dims, self.env["نيوتن"].dims)
        power = SafeExpression(self.env).evaluate(
            "قدرة_كهربائية(12 * فولت, 2 * أمبير)"
        )
        self.assertEqual(power.dims, self.env["واط"].dims)
        self.assertAlmostEqual(power.value, 24.0)

    def test_density_and_electrical_energy(self):
        density = SafeExpression(self.env).evaluate(
            "كثافة_كتلية(1000 * كيلوغرام, 1 * متر_مكعب)"
        )
        self.assertEqual(density.dims, self.env["كيلوغرام_لكل_متر_مكعب"].dims)
        energy = SafeExpression(self.env).evaluate(
            "طاقة_كهربائية(12 * فولت, 2 * أمبير, 10 * ثانية)"
        )
        self.assertEqual(energy.dims, self.env["جول"].dims)
        self.assertAlmostEqual(energy.value, 240.0)

    def test_legacy_functions_and_while_loop(self):
        interpreter = LAMInterpreter()
        output = io.StringIO()
        program = '''
دع x = 1
دع total = 0
طالما x <= 5 {
    total = total + x
    x = x + 1
}
دالة جمع(a, b) {
    أرجع a + b
}
اطبع(جمع(total, 15))
'''
        with contextlib.redirect_stdout(output):
            interpreter.run(program)
        self.assertEqual(output.getvalue().strip(), "30")

    def test_safety_rejects_attribute_access(self):
        with self.assertRaises(LAMError):
            SafeExpression(self.env).evaluate("pi.__class__")


    def test_arabic_boolean_words_and_string_preservation(self):
        self.assertTrue(SafeExpression(self.env).evaluate("صح و ليس خطأ"))
        self.assertEqual(SafeExpression(self.env).evaluate('"صح × ^ و أو"'), "صح × ^ و أو")

    def test_khufu_pyramid_study_runs_in_lam_e(self):
        from pathlib import Path
        interpreter = LAMInterpreter()
        output = io.StringIO()
        file = Path(__file__).resolve().parents[1] / "experiments" / "calculations" / "khufu-pyramid-study.lam"
        with contextlib.redirect_stdout(output):
            interpreter.run(file.read_text(encoding="utf-8"), str(file))
        self.assertIn("53038.09 m²", output.getvalue())
        self.assertIn("2590026.72833 m³", output.getvalue())

    def test_khufu_ideal_solid_model_runs_with_explicit_assumptions(self):
        from pathlib import Path
        interpreter = LAMInterpreter()
        output = io.StringIO()
        file = Path(__file__).resolve().parents[1] / "experiments" / "calculations" / "khufu-ideal-solid-physics.lam"
        with contextlib.redirect_stdout(output):
            interpreter.run(file.read_text(encoding="utf-8"), str(file))
        self.assertIn("2600 kg/m³", output.getvalue())
        self.assertIn("ليس قياساً أثرياً", output.getvalue())


if __name__ == "__main__":
    unittest.main()
