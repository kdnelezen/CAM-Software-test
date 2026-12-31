import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from src.cam.app import CAMDesktopApp, build_configs, default_output_path, machine_choices
from src.cam.models import MachineType


class DesktopAppHelperTests(unittest.TestCase):
    def test_default_output_path_replaces_existing_suffix(self) -> None:
        self.assertEqual(default_output_path("part.stl"), "part.nc")

    def test_default_output_path_adds_suffix_when_missing(self) -> None:
        self.assertEqual(default_output_path("part"), "part.nc")

    def test_build_configs_uses_existing_model_types(self) -> None:
        job, tool = build_configs("3_axis_mill", 2, 8.0, 650.0, 9000, 7.5, 2.5)
        self.assertEqual(job.machine_type, MachineType.MILL_3_AXIS)
        self.assertEqual(job.safe_z, 7.5)
        self.assertEqual(job.cut_depth, 2.5)
        self.assertEqual(tool.tool_number, 2)
        self.assertEqual(tool.diameter, 8.0)
        self.assertEqual(tool.feed_rate, 650.0)
        self.assertEqual(tool.spindle_rpm, 9000)

    def test_machine_choices_reflect_machine_enum(self) -> None:
        self.assertEqual(machine_choices(), [machine.value for machine in MachineType])


class DesktopAppInputTests(unittest.TestCase):
    def setUp(self) -> None:
        try:
            import tkinter
        except ModuleNotFoundError as exc:
            self.skipTest(f"Tk desktop unavailable: {exc}")
        try:
            self.app = CAMDesktopApp()
        except tkinter.TclError as exc:
            self.skipTest(f"Tk desktop unavailable: {exc}")
        self.addCleanup(self.app.root.destroy)
        self.app.root.geometry("800x400")
        self.app.root.update()

    def test_numeric_fields_are_accessible_and_used_for_preview_and_export(self) -> None:
        app = self.app
        layout = app.root.winfo_children()[0]
        controls = layout.winfo_children()[0]
        canvas = controls.winfo_children()[0]
        form = canvas.winfo_children()[0]
        entries = {
            entry.cget("textvariable"): entry
            for entry in form.winfo_children()
            if entry.winfo_class() == "TEntry"
        }
        values = [
            (app.tool_number, "3"),
            (app.tool_diameter, "8.5"),
            (app.feed_rate, "650.5"),
            (app.spindle_rpm, "9000"),
            (app.safe_z, "7.5"),
            (app.cut_depth, "2.5"),
        ]
        for variable, value in values:
            entry = entries[str(variable)]
            entry.focus_force()
            app.root.update()
            self.assertGreaterEqual(entry.winfo_rooty(), canvas.winfo_rooty())
            self.assertLessEqual(
                entry.winfo_rooty() + entry.winfo_height(),
                canvas.winfo_rooty() + canvas.winfo_height(),
            )
            entry.delete(0, "end")
            entry.insert(0, value)
        job, tool = app._configs()
        self.assertEqual((tool.tool_number, tool.diameter, tool.feed_rate, tool.spindle_rpm), (3, 8.5, 650.5, 9000))
        self.assertEqual((job.safe_z, job.cut_depth), (7.5, 2.5))

        with tempfile.TemporaryDirectory() as directory:
            cad = Path(directory) / "part.obj"
            output = Path(directory) / "part.nc"
            cad.write_text("v 0 0 0\nv 10 0 0\nv 0 10 0\nf 1 2 3\n", encoding="utf-8")
            app.input_file.set(str(cad))
            app.output_file.set(str(output))
            app._messagebox = Mock()
            app._preview()
            self.assertTrue(app._segments)
            app._export()
            gcode = output.read_text(encoding="utf-8")
            self.assertIn("T3 M6", gcode)
            self.assertIn("S9000", gcode)
            self.assertIn("F650.5", gcode)
            app._messagebox.showerror.assert_not_called()
            app._messagebox.showwarning.assert_not_called()


if __name__ == "__main__":
    unittest.main()
