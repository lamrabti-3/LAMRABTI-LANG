import unittest

from studio.geometry import DrawingError, compile_drawing


class DrawingStudioTests(unittest.TestCase):
    def test_compile_line_and_rect(self):
        result = compile_drawing('''
وحدات = متر
خط "الجدار" من (0, 0) إلى (4, 0) سماكة 0.2 لون "أسود"
مستطيل "الغرفة" عند (1, 1) طول 3 عرض 2
''')
        self.assertEqual(result["count"], 2)
        self.assertEqual(result["unit"], "m")
        self.assertEqual(result["commands"][0]["kind"], "line")
        self.assertEqual(result["commands"][1]["kind"], "rect")

    def test_polar_line_uses_length_and_angle(self):
        result = compile_drawing('خط "عمودي" من (2, 3) طول 4 زاوية 90')
        line = result["commands"][0]
        self.assertEqual(line["kind"], "line")
        self.assertAlmostEqual(line["x2"], 2.0, places=8)
        self.assertAlmostEqual(line["y2"], 7.0, places=8)

    def test_door_and_window_commands(self):
        result = compile_drawing('''
باب "مدخل" من (0, 0) إلى (1, 0) اتجاه "داخل"
نافذة "شباك" من (2, 3) إلى (4, 3)
''')
        self.assertEqual([item["kind"] for item in result["commands"]], ["door", "window"])
        self.assertEqual(result["commands"][0]["direction"], "داخل")

    def test_dimensions_calculate_length(self):
        result = compile_drawing('قياس "واجهة" من (0, 0) إلى (3, 4)')
        self.assertAlmostEqual(result["commands"][0]["distance"], 5.0)

    def test_dimension_explicit_offset_is_preserved_and_included_in_bounds(self):
        result = compile_drawing('''
قياس "الطول" من (0, 0) إلى (10, 0) إزاحة -3
قياس "العرض" من (10, 0) إلى (10, 4) إزاحة 2
''')
        dimensions = result["commands"]
        self.assertEqual(dimensions[0]["offset"], -3)
        self.assertEqual(dimensions[1]["offset"], 2)
        self.assertAlmostEqual(result["bounds"]["min_y"], -3)
        self.assertAlmostEqual(result["bounds"]["max_x"], 10)
        self.assertAlmostEqual(result["bounds"]["max_y"], 4)

    def test_overlapping_parallel_dimensions_get_separate_lanes(self):
        result = compile_drawing('''
قياس "البعد الأول" من (0, 0) إلى (10, 0)
قياس "البعد الثاني" من (0, 0) إلى (8, 0)
''')
        first, second = result["commands"]
        self.assertEqual(first["offset"], 0.8)
        self.assertAlmostEqual(second["offset"], 1.45)

    def test_bridge_training_drawing_compiles(self):
        from pathlib import Path
        bridge_file = Path(__file__).resolve().parents[1] / "examples" / "bridge-viaduct-concept-2d.lam"
        result = compile_drawing(bridge_file.read_text(encoding="utf-8"))
        self.assertGreater(result["count"], 150)
        self.assertEqual(result["unit"], "m")
        self.assertTrue(any(item["name"] == "حافة السطح الشمالية" for item in result["commands"]))
        self.assertTrue(any(item["name"] == "ركيزة الواجهة 29" for item in result["commands"]))

    def test_bridge_cross_section_compiles(self):
        from pathlib import Path
        bridge_file = Path(__file__).resolve().parents[1] / "examples" / "bridge-cross-section-2d.lam"
        result = compile_drawing(bridge_file.read_text(encoding="utf-8"))
        self.assertGreater(result["count"], 25)
        self.assertEqual(result["unit"], "m")
        self.assertTrue(any(item["name"] == "بلاطة سطح الجسر" for item in result["commands"]))
        self.assertTrue(any(item["name"] == "عمود الركيزة" for item in result["commands"]))
        self.assertAlmostEqual(next(item["distance"] for item in result["commands"] if item["name"] == "العرض الكلي 28 m"), 28.0)


    def test_four_floor_house_example_compiles_and_has_unique_names(self):
        from collections import Counter
        from pathlib import Path
        house_file = Path(__file__).resolve().parents[1] / "examples" / "house-4-floors.lam"
        result = compile_drawing(house_file.read_text(encoding="utf-8"))
        self.assertGreater(result["count"], 400)
        names = [item["name"] for item in result["commands"]]
        self.assertEqual(len(names), len(set(names)))
        self.assertTrue(any(item["name"] == "الواجهة الأمامية حد أيسر" for item in result["commands"]))
        self.assertEqual(sum(item["kind"] == "dimension" for item in result["commands"]), 10)

        expected = {
            "الأرضي": (0.0, 12.0, 16.0, 26.0),
            "الطابق 1": (16.0, 28.0, 16.0, 26.0),
            "الطابق 2": (0.0, 12.0, 1.0, 11.0),
            "الطابق 3": (16.0, 28.0, 1.0, 11.0),
        }
        for prefix, (min_x, max_x, min_y, max_y) in expected.items():
            walls = [item for item in result["commands"]
                     if item["kind"] == "line" and item["name"].startswith(prefix)
                     and "جدار خارجي" in item["name"]]
            self.assertGreaterEqual(len(walls), 8, prefix)
            xs = [value for item in walls for value in (item["x1"], item["x2"])]
            ys = [value for item in walls for value in (item["y1"], item["y2"])]
            self.assertAlmostEqual(min(xs), min_x)
            self.assertAlmostEqual(max(xs), max_x)
            self.assertAlmostEqual(min(ys), min_y)
            self.assertAlmostEqual(max(ys), max_y)

    def test_unit_alias_and_grid(self):
        result = compile_drawing('''
وحدات = سنتيمتر
شبكة = 10
خط "قطعة" من (0, 0) إلى (100, 0)
''')
        self.assertEqual(result["unit"], "cm")
        self.assertEqual(result["grid"], 10)

    def test_rejects_zero_length_line(self):
        with self.assertRaises(DrawingError):
            compile_drawing('خط "صفر" من (1, 1) إلى (1, 1)')

    def test_rejects_negative_rectangle_size(self):
        with self.assertRaises(DrawingError):
            compile_drawing('مستطيل "خاطئ" عند (0, 0) طول -2 عرض 3')

    def test_rejects_duplicate_names(self):
        with self.assertRaises(DrawingError):
            compile_drawing('''
خط "نفس الاسم" من (0, 0) إلى (1, 0)
دائرة "نفس الاسم" مركز (2, 2) نصف_قطر 1
''')

    def test_rejects_unknown_color(self):
        with self.assertRaises(DrawingError):
            compile_drawing('خط "ملون" من (0, 0) إلى (1, 0) لون "لون غير معروف"')

    def test_rejects_unknown_command_with_line_number(self):
        with self.assertRaises(DrawingError) as context:
            compile_drawing('// comment\nارسم_بيت()')
        self.assertEqual(context.exception.line, 2)

    def test_ancient_wonders_first_draft_compiles(self):
        from pathlib import Path
        file = Path(__file__).resolve().parents[1] / "experiments" / "drawings" / "ancient-wonders-first-draft.lam"
        result = compile_drawing(file.read_text(encoding="utf-8"))
        self.assertEqual(result["count"], 50)
        self.assertEqual(result["version"], "0.8.1")

    def test_large_engineering_atlas_compiles(self):
        from pathlib import Path
        file = Path(__file__).resolve().parents[1] / "experiments" / "drawings" / "engineering-atlas.lam"
        result = compile_drawing(file.read_text(encoding="utf-8"))
        self.assertEqual(result["count"], 1432)
        names = [item["name"] for item in result["commands"]]
        self.assertEqual(len(names), len(set(names)))
        self.assertEqual(result["unit"], "m")


if __name__ == "__main__":
    unittest.main()
