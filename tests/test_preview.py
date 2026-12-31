import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from src.cam.app import CAMDesktopApp
from src.cam.gcode import GCodeGenerator
from src.cam.models import CAMJobConfig, MachineType, ToolConfig
from src.cam.preview import Segment, generated_gcode_segments, project_segments
from src.cam.toolpath import ToolPath


class ToolpathPreviewTests(unittest.TestCase):
    def test_generated_gcode_includes_transitions_and_final_retract(self) -> None:
        paths = [
            ToolPath("first", [(0, 0, 5), (0, 0, -1), (10, 0, -1)]),
            ToolPath("second", [(0, 10, 5), (0, 10, -1)]),
        ]
        gcode = GCodeGenerator().generate(paths, CAMJobConfig(MachineType.MILL_3_AXIS), ToolConfig())
        self.assertEqual(
            generated_gcode_segments(gcode),
            [
                Segment("G1", (0, 0, 5), (0, 0, -1)),
                Segment("G1", (0, 0, -1), (10, 0, -1)),
                Segment("G0", (10, 0, -1), (0, 10, 5)),
                Segment("G1", (0, 10, 5), (0, 10, -1)),
                Segment("G0", (0, 10, -1), (0, 10, 10)),
            ],
        )

    def test_unknown_start_and_missing_axes_are_not_invented(self) -> None:
        gcode = "G0 Z10\nG0 X2 Y3\nG1 X4\n"
        self.assertEqual(
            generated_gcode_segments(gcode),
            [Segment("G1", (2, 3, 10), (4, 3, 10))],
        )
        self.assertEqual(generated_gcode_segments("G0 X1\nG1 Y2"), [])

    def test_projection_preserves_aspect_ratio_and_flips_vertical_axis(self) -> None:
        segments = [Segment("G1", (0, 0, -2), (10, 5, 2))]
        self.assertEqual(project_segments(segments, 248, 148, (0, 1)), [("G1", 24, 124, 224, 24)])
        self.assertEqual(project_segments(segments, 248, 148, (0, 2)), [("G1", 24, 114, 224, 34)])

    def test_projection_handles_empty_and_zero_span(self) -> None:
        self.assertEqual(project_segments([], 100, 100, (0, 1)), [])
        segment = Segment("G0", (1, 2, 0), (1, 2, 5))
        self.assertEqual(project_segments([segment], 100, 100, (0, 1)), [("G0", 50, 50, 50, 50)])

    def test_preview_uses_generated_gcode_without_output_file(self) -> None:
        app = CAMDesktopApp.__new__(CAMDesktopApp)
        app.input_file = Mock()
        app.input_file.get.return_value = "part.stl"
        app.cam = Mock()
        app.cam.convert_to_gcode.return_value = "G0 X0 Y0 Z5\nG1 X1 Y2 Z-1"
        app._configs = Mock(return_value=(CAMJobConfig(MachineType.LATHE_2_AXIS), ToolConfig()))
        app._show_preview = Mock()
        app._messagebox = Mock()
        app._preview()
        app._show_preview.assert_called_once_with(
            "G0 X0 Y0 Z5\nG1 X1 Y2 Z-1", MachineType.LATHE_2_AXIS, "Generated preview"
        )
        app._messagebox.showerror.assert_not_called()

    def test_export_displays_written_gcode(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "job.nc"
            app = CAMDesktopApp.__new__(CAMDesktopApp)
            app.input_file = Mock()
            app.input_file.get.return_value = "part.stl"
            app.output_file = Mock()
            app.output_file.get.return_value = str(output)
            app.cam = Mock()
            app.cam.export_gcode.side_effect = lambda **kwargs: output.write_text("G0 X1 Y2 Z3", encoding="utf-8")
            app._configs = Mock(return_value=(CAMJobConfig(MachineType.MILL_3_AXIS), ToolConfig()))
            app._show_preview = Mock()
            app._messagebox = Mock()
            app._export()
            app._show_preview.assert_called_once_with("G0 X1 Y2 Z3", MachineType.MILL_3_AXIS, "Exported G-code")
            app._messagebox.showerror.assert_not_called()


if __name__ == "__main__":
    unittest.main()
