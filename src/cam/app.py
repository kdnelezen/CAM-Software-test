from __future__ import annotations

from pathlib import Path
from typing import Any

from .api import CAMSoftware
from .models import CAMJobConfig, MachineType, ToolConfig
from .preview import Segment, generated_gcode_segments, project_segments
from .version import __version__

APP_NAME = "CAM Software Test"


def machine_choices() -> list[str]:
    return [machine.value for machine in MachineType]


def default_output_path(input_path: str) -> str:
    source = Path(input_path)
    return str(source.with_suffix(".nc")) if source.suffix else f"{source}.nc"


def build_configs(
    machine: str,
    tool_number: int,
    tool_diameter: float,
    feed_rate: float,
    spindle_rpm: int,
    safe_z: float,
    cut_depth: float,
) -> tuple[CAMJobConfig, ToolConfig]:
    job = CAMJobConfig(
        machine_type=MachineType(machine),
        safe_z=safe_z,
        cut_depth=cut_depth,
    )
    tool = ToolConfig(
        tool_number=tool_number,
        diameter=tool_diameter,
        spindle_rpm=spindle_rpm,
        feed_rate=feed_rate,
    )
    return job, tool


def _load_tk() -> tuple[Any, Any, Any, Any]:
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk

    return tk, filedialog, messagebox, ttk


class CAMDesktopApp:
    def __init__(self) -> None:
        tk, filedialog, messagebox, ttk = _load_tk()
        self._tk = tk
        self._filedialog = filedialog
        self._messagebox = messagebox
        self._ttk = ttk
        self.root = tk.Tk()
        self.root.title(f"{APP_NAME} {__version__}")
        self.root.minsize(640, 360)
        self.cam = CAMSoftware()
        self.input_file = tk.StringVar()
        self.output_file = tk.StringVar()
        self.machine = tk.StringVar(value=MachineType.MILL_3_AXIS.value)
        self.tool_number = tk.IntVar(value=1)
        self.tool_diameter = tk.DoubleVar(value=6.0)
        self.feed_rate = tk.DoubleVar(value=500.0)
        self.spindle_rpm = tk.IntVar(value=6000)
        self.safe_z = tk.DoubleVar(value=5.0)
        self.cut_depth = tk.DoubleVar(value=1.0)
        self._segments: list[Segment] = []
        self._preview_axes = (0, 1)
        self.preview_status = tk.StringVar(value="No toolpath preview. Select a CAD file and choose Preview.")
        self._build_ui()

    def _build_ui(self) -> None:
        layout = self._ttk.Frame(self.root, padding=12)
        layout.grid(column=0, row=0, sticky="nsew")
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        layout.columnconfigure(0, weight=1)
        layout.columnconfigure(1, weight=1)
        layout.rowconfigure(0, weight=1)

        controls = self._ttk.Frame(layout)
        controls.grid(column=0, row=0, sticky="nsew")
        controls.columnconfigure(0, weight=1)
        controls.rowconfigure(0, weight=1)
        controls_canvas = self._tk.Canvas(controls, width=350, height=400, highlightthickness=0)
        controls_canvas.grid(column=0, row=0, sticky="nsew")
        scrollbar = self._ttk.Scrollbar(controls, orient="vertical", command=controls_canvas.yview)
        scrollbar.grid(column=1, row=0, sticky="ns")
        controls_canvas.configure(yscrollcommand=scrollbar.set)
        frame = self._ttk.Frame(controls_canvas)
        frame.columnconfigure(0, weight=1)
        frame_window = controls_canvas.create_window(0, 0, window=frame, anchor="nw")
        frame.bind("<Configure>", lambda event: controls_canvas.configure(scrollregion=controls_canvas.bbox("all")))
        controls_canvas.bind("<Configure>", lambda event: controls_canvas.itemconfigure(frame_window, width=event.width))

        def show_focused_control(event: Any) -> None:
            if not str(event.widget).startswith(f"{frame}."):
                return
            top = event.widget.winfo_rooty() - frame.winfo_rooty()
            bottom = top + event.widget.winfo_height()
            visible_top = controls_canvas.canvasy(0)
            visible_bottom = visible_top + controls_canvas.winfo_height()
            if top < visible_top:
                controls_canvas.yview_moveto(top / frame.winfo_height())
            elif bottom > visible_bottom:
                controls_canvas.yview_moveto((bottom - controls_canvas.winfo_height()) / frame.winfo_height())

        self.root.bind("<FocusIn>", show_focused_control, add="+")

        self._ttk.Label(frame, text="Input CAD file").grid(column=0, row=0, sticky="w")
        self._ttk.Entry(frame, textvariable=self.input_file, width=1).grid(column=0, row=1, sticky="ew")
        self._ttk.Button(frame, text="Browse…", command=self._select_input).grid(column=1, row=1, padx=(8, 0))

        self._ttk.Label(frame, text="Output G-code file").grid(column=0, row=2, sticky="w", pady=(10, 0))
        self._ttk.Entry(frame, textvariable=self.output_file, width=1).grid(column=0, row=3, sticky="ew")
        self._ttk.Button(frame, text="Browse…", command=self._select_output).grid(column=1, row=3, padx=(8, 0))

        self._ttk.Label(frame, text="Machine").grid(column=0, row=4, sticky="w", pady=(10, 0))
        self._ttk.Combobox(frame, textvariable=self.machine, values=machine_choices(), state="readonly", width=20).grid(
            column=0,
            row=5,
            sticky="w",
        )

        numeric_fields = [
            ("Tool number", self.tool_number),
            ("Tool diameter", self.tool_diameter),
            ("Feed rate", self.feed_rate),
            ("Spindle RPM", self.spindle_rpm),
            ("Safe Z", self.safe_z),
            ("Cut depth", self.cut_depth),
        ]
        for index, (label, variable) in enumerate(numeric_fields):
            row_offset = 6 + 2 * index
            self._ttk.Label(frame, text=label).grid(
                column=0,
                row=row_offset,
                sticky="w",
                pady=(10 if row_offset == 6 else 4, 0),
            )
            self._ttk.Entry(frame, textvariable=variable, width=1).grid(column=0, row=row_offset + 1, sticky="ew")

        buttons = self._ttk.Frame(frame)
        buttons.grid(column=0, row=18, pady=(14, 0), sticky="nw")
        self._ttk.Button(buttons, text="Preview", command=self._preview).grid(column=0, row=0)
        self._ttk.Button(buttons, text="Export G-code", command=self._export).grid(column=1, row=0, padx=(8, 0))

        preview = self._ttk.LabelFrame(layout, text="G-code toolpath", padding=8)
        preview.grid(column=1, row=0, sticky="nsew", padx=(16, 0))
        preview.columnconfigure(0, weight=1)
        preview.rowconfigure(2, weight=1)
        self._ttk.Label(preview, textvariable=self.preview_status, wraplength=450).grid(column=0, row=0, sticky="w")
        self._ttk.Label(preview, text="Blue: G1 feed   |   Orange dashed: G0 rapid").grid(
            column=0, row=1, sticky="w", pady=(4, 4)
        )
        self.canvas = self._tk.Canvas(preview, background="white", width=300, height=300, highlightthickness=1)
        self.canvas.grid(column=0, row=2, sticky="nsew")
        self.canvas.bind("<Configure>", self._draw_preview)

    def _select_input(self) -> None:
        selected = self._filedialog.askopenfilename(
            title="Select CAD file",
            filetypes=(("CAD files", "*.stl *.obj"), ("All files", "*.*")),
        )
        if selected:
            self.input_file.set(selected)
            if not self.output_file.get():
                self.output_file.set(default_output_path(selected))

    def _select_output(self) -> None:
        initial_name = Path(self.output_file.get()).name if self.output_file.get() else "output.nc"
        selected = self._filedialog.asksaveasfilename(
            title="Select G-code output",
            defaultextension=".nc",
            initialfile=initial_name,
            filetypes=(("G-code", "*.nc *.gcode"), ("All files", "*.*")),
        )
        if selected:
            self.output_file.set(selected)

    def _configs(self) -> tuple[CAMJobConfig, ToolConfig]:
        return build_configs(
            machine=self.machine.get(),
            tool_number=self.tool_number.get(),
            tool_diameter=self.tool_diameter.get(),
            feed_rate=self.feed_rate.get(),
            spindle_rpm=self.spindle_rpm.get(),
            safe_z=self.safe_z.get(),
            cut_depth=self.cut_depth.get(),
        )

    def _show_preview(self, gcode: str, machine: MachineType, source: str) -> None:
        self._segments = generated_gcode_segments(gcode)
        self._preview_axes = (0, 2) if machine == MachineType.LATHE_2_AXIS else (0, 1)
        plane = "X/Z" if self._preview_axes == (0, 2) else "X/Y"
        self.preview_status.set(f"{source} — {plane} view (mm). Snapshot; preview again after changing settings.")
        self._draw_preview()

    def _draw_preview(self, event: Any = None) -> None:
        self.canvas.delete("all")
        width, height = self.canvas.winfo_width(), self.canvas.winfo_height()
        for motion, x1, y1, x2, y2 in project_segments(self._segments, width, height, self._preview_axes):
            color = "#d97706" if motion == "G0" else "#2563eb"
            if abs(x2 - x1) < 0.1 and abs(y2 - y1) < 0.1:
                self.canvas.create_oval(x1 - 2, y1 - 2, x1 + 2, y1 + 2, outline=color)
            else:
                self.canvas.create_line(x1, y1, x2, y2, fill=color, dash=(4, 3) if motion == "G0" else ())

    def _preview(self) -> None:
        if not self.input_file.get():
            self._messagebox.showerror(APP_NAME, "Select an input CAD file.")
            return
        try:
            job, tool = self._configs()
            gcode = self.cam.convert_to_gcode(self.input_file.get(), job, tool)
            self._show_preview(gcode, job.machine_type, "Generated preview")
        except Exception as exc:
            self._messagebox.showerror(APP_NAME, str(exc))

    def _export(self) -> None:
        if not self.input_file.get() or not self.output_file.get():
            self._messagebox.showerror(APP_NAME, "Select both an input CAD file and an output G-code file.")
            return
        try:
            job, tool = self._configs()
            self.cam.export_gcode(
                file_path=self.input_file.get(),
                job=job,
                tool=tool,
                output_path=self.output_file.get(),
            )
        except Exception as exc:  # pragma: no cover - surfaced in UI only
            self._messagebox.showerror(APP_NAME, str(exc))
            return
        try:
            self._show_preview(Path(self.output_file.get()).read_text(encoding="utf-8"), job.machine_type, "Exported G-code")
        except Exception as exc:
            self._messagebox.showwarning(APP_NAME, f"G-code was exported, but the preview could not be updated: {exc}")
        self._messagebox.showinfo(APP_NAME, f"Exported G-code to {self.output_file.get()}")

    def run(self) -> None:
        self.root.mainloop()


def main() -> None:
    try:
        CAMDesktopApp().run()
    except ModuleNotFoundError as exc:
        if exc.name == "tkinter":
            raise SystemExit("Desktop UI requires tkinter support. Use cam-cli in headless environments.") from exc
        raise
    except Exception as exc:
        if exc.__class__.__name__ == "TclError":
            raise SystemExit("Desktop UI requires a graphical session and tkinter support. Use cam-cli in headless environments.") from exc
        raise
