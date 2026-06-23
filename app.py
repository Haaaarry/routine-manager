from __future__ import annotations

import ctypes
from datetime import datetime
from pathlib import Path
import tkinter as tk
from tkinter import messagebox

from routine_core import (
    DEFAULT_SCHEDULE_TEXT,
    ScheduleItem,
    ScheduleParseError,
    WEEKDAY_LABELS,
    format_duration,
    get_active_state,
    parse_schedule,
    today_items,
)


APP_DIR = Path(__file__).resolve().parent
SCHEDULE_PATH = APP_DIR / "schedule.txt"


def enable_windows_dpi_awareness() -> None:
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


class RoutineManagerApp(tk.Tk):
    def __init__(self) -> None:
        enable_windows_dpi_awareness()
        super().__init__()
        self.tk.call("tk", "scaling", 1.35)
        self.title("Routine Orbit")
        self.geometry("440x240+80+80")
        self.minsize(420, 226)
        self.configure(bg="#05090d")
        self.overrideredirect(True)
        self.attributes("-topmost", True)

        self.edit_window: tk.Toplevel | None = None
        self.editor: tk.Text | None = None
        self.editor_today_box: tk.Frame | None = None
        self.drag_start_x = 0
        self.drag_start_y = 0
        self.schedule_text = self._load_schedule_text()
        self.schedule = parse_schedule(self.schedule_text)

        self._build_styles()
        self._build_float()
        self._refresh_ui()
        self.after(1000, self._tick)

    def _build_styles(self) -> None:
        self.colors = {
            "bg": "#05090d",
            "panel": "#07131a",
            "panel_2": "#0b1e26",
            "line": "#26717c",
            "text": "#e7fbff",
            "muted": "#88aeb6",
            "accent": "#2fffd2",
            "accent_2": "#58a9ff",
        }
        self.font_micro = ("Consolas", 10, "bold")
        self.font_timer = ("Cascadia Mono", 42, "bold")
        self.font_title = ("Microsoft YaHei UI", 22, "bold")
        self.font_body = ("Microsoft YaHei UI", 11)
        self.font_button = ("Microsoft YaHei UI", 9, "bold")
        self.font_mono = ("Consolas", 11)

    def _build_float(self) -> None:
        self.canvas = tk.Canvas(self, bg=self.colors["bg"], highlightthickness=0, bd=0)
        self.canvas.place(x=0, y=0, relwidth=1, relheight=1)
        self.canvas.bind("<ButtonPress-1>", self._start_drag)
        self.canvas.bind("<B1-Motion>", self._drag_window)

        self.status_label = tk.Label(
            self,
            text="ROUTINE ORBIT",
            bg=self.colors["bg"],
            fg=self.colors["accent"],
            font=self.font_micro,
            anchor="w",
        )
        self.status_label.place(x=24, y=20, width=240, height=20)

        self.edit_button = self._chrome_button("\u7f16\u8f91", self._open_editor)
        self.edit_button.place(relx=1.0, x=-106, y=16, width=56, height=24)

        self.close_button = self._chrome_button("x", self.destroy)
        self.close_button.place(relx=1.0, x=-40, y=16, width=26, height=24)

        self.task_label = tk.Label(
            self,
            text="",
            bg=self.colors["bg"],
            fg=self.colors["text"],
            font=self.font_title,
            anchor="w",
            justify="left",
        )
        self.task_label.place(x=24, y=54, relwidth=0.72, height=38)
        self.task_label.bind("<ButtonPress-1>", self._start_drag)
        self.task_label.bind("<B1-Motion>", self._drag_window)

        self.timer_label = tk.Label(
            self,
            text="00:00:00",
            bg=self.colors["bg"],
            fg=self.colors["accent"],
            font=self.font_timer,
            anchor="w",
        )
        self.timer_label.place(x=22, y=92, width=284, height=64)
        self.timer_label.bind("<ButtonPress-1>", self._start_drag)
        self.timer_label.bind("<B1-Motion>", self._drag_window)

        self.next_label = tk.Label(
            self,
            text="",
            bg=self.colors["bg"],
            fg=self.colors["muted"],
            font=self.font_body,
            anchor="w",
            justify="left",
        )
        self.next_label.place(x=26, y=172, relwidth=0.86, height=24)

        self.today_strip = tk.Label(
            self,
            text="",
            bg=self.colors["bg"],
            fg=self.colors["accent_2"],
            font=self.font_micro,
            anchor="w",
        )
        self.today_strip.place(x=26, y=204, relwidth=0.82, height=20)

    def _chrome_button(self, text: str, command) -> tk.Button:
        return tk.Button(
            self,
            text=text,
            command=command,
            bg="#0d242b",
            fg=self.colors["text"],
            activebackground="#16424a",
            activeforeground=self.colors["accent"],
            relief="flat",
            bd=0,
            font=self.font_button,
            cursor="hand2",
            takefocus=False,
        )

    def _panel_button(self, parent: tk.Widget, text: str, command) -> tk.Button:
        return tk.Button(
            parent,
            text=text,
            command=command,
            bg="#12343d",
            fg=self.colors["text"],
            activebackground="#1a5660",
            activeforeground=self.colors["accent"],
            relief="flat",
            bd=0,
            padx=14,
            pady=10,
            font=self.font_button,
            cursor="hand2",
        )

    def _load_schedule_text(self) -> str:
        if not SCHEDULE_PATH.exists():
            SCHEDULE_PATH.write_text(DEFAULT_SCHEDULE_TEXT, encoding="utf-8")
            return DEFAULT_SCHEDULE_TEXT
        return SCHEDULE_PATH.read_text(encoding="utf-8")

    def _start_drag(self, event: tk.Event) -> None:
        self.drag_start_x = event.x
        self.drag_start_y = event.y

    def _drag_window(self, event: tk.Event) -> None:
        x = self.winfo_pointerx() - self.drag_start_x
        y = self.winfo_pointery() - self.drag_start_y
        self.geometry(f"+{x}+{y}")

    def _open_editor(self) -> None:
        if self.edit_window and self.edit_window.winfo_exists():
            self.edit_window.lift()
            self.edit_window.focus_force()
            return

        panel = tk.Toplevel(self)
        self.edit_window = panel
        panel.title("Routine Orbit Console")
        panel.geometry("960x640+160+120")
        panel.minsize(780, 520)
        panel.configure(bg=self.colors["panel"])
        panel.columnconfigure(0, weight=1)
        panel.columnconfigure(1, weight=1)
        panel.rowconfigure(2, weight=1)

        tk.Label(
            panel,
            text="Routine Orbit Console",
            bg=self.colors["panel"],
            fg=self.colors["text"],
            font=("Consolas", 22, "bold"),
            anchor="w",
        ).grid(row=0, column=0, columnspan=2, sticky="ew", padx=24, pady=(22, 4))

        tk.Label(
            panel,
            text="\u7f16\u8f91\u65e5\u7a0b\u540e\u4fdd\u5b58\uff0c\u6d6e\u7a97\u4f1a\u7acb\u5373\u540c\u6b65\u3002\u683c\u5f0f\uff1a\u5468\u4e00\uff1a / 07:30-08:30 \u4e8b\u9879",
            bg=self.colors["panel"],
            fg=self.colors["muted"],
            font=self.font_body,
            anchor="w",
        ).grid(row=1, column=0, columnspan=2, sticky="ew", padx=24, pady=(0, 16))

        editor_frame = tk.Frame(panel, bg=self.colors["panel_2"], padx=1, pady=1)
        editor_frame.grid(row=2, column=0, sticky="nsew", padx=(24, 12), pady=(0, 20))
        editor_frame.rowconfigure(0, weight=1)
        editor_frame.columnconfigure(0, weight=1)

        self.editor = tk.Text(
            editor_frame,
            bg=self.colors["panel_2"],
            fg=self.colors["text"],
            insertbackground=self.colors["accent"],
            selectbackground="#1d5961",
            relief="flat",
            padx=16,
            pady=14,
            font=self.font_mono,
            undo=True,
            wrap="word",
        )
        self.editor.grid(row=0, column=0, sticky="nsew")
        self.editor.insert("1.0", self.schedule_text)

        overview = tk.Frame(panel, bg=self.colors["panel"])
        overview.grid(row=2, column=1, sticky="nsew", padx=(12, 24), pady=(0, 20))
        overview.columnconfigure(0, weight=1)
        overview.rowconfigure(1, weight=1)

        tk.Label(
            overview,
            text="TODAY STREAM",
            bg=self.colors["panel"],
            fg=self.colors["accent"],
            font=self.font_micro,
            anchor="w",
        ).grid(row=0, column=0, sticky="ew", pady=(0, 10))

        self.editor_today_box = tk.Frame(overview, bg=self.colors["panel_2"], padx=16, pady=14)
        self.editor_today_box.grid(row=1, column=0, sticky="nsew")

        action_row = tk.Frame(overview, bg=self.colors["panel"])
        action_row.grid(row=2, column=0, sticky="ew", pady=(14, 0))
        for col in range(3):
            action_row.columnconfigure(col, weight=1)

        self._panel_button(action_row, "\u4fdd\u5b58\u5e76\u540c\u6b65", self._handle_save).grid(
            row=0, column=0, sticky="ew", padx=(0, 8)
        )
        self._panel_button(action_row, "\u6062\u590d\u9ed8\u8ba4", self._handle_reset).grid(
            row=0, column=1, sticky="ew", padx=4
        )
        self._panel_button(action_row, "\u5173\u95ed\u9762\u677f", panel.destroy).grid(
            row=0, column=2, sticky="ew", padx=(8, 0)
        )

        self._render_editor_today()

    def _handle_save(self) -> None:
        if self.editor is None:
            return

        text = self.editor.get("1.0", "end").strip() + "\n"
        try:
            schedule = parse_schedule(text)
        except ScheduleParseError as exc:
            messagebox.showerror("\u65e5\u7a0b\u683c\u5f0f\u9519\u8bef", str(exc), parent=self.edit_window)
            return

        SCHEDULE_PATH.write_text(text, encoding="utf-8")
        self.schedule_text = text
        self.schedule = schedule
        self._refresh_ui()
        self._render_editor_today()

    def _handle_reset(self) -> None:
        if self.editor is None:
            return
        self.editor.delete("1.0", "end")
        self.editor.insert("1.0", DEFAULT_SCHEDULE_TEXT)
        self._handle_save()

    def _tick(self) -> None:
        self._refresh_ui()
        self.after(1000, self._tick)

    def _refresh_ui(self) -> None:
        state = get_active_state(self.schedule)
        self._draw_float_background(state.item, state.remaining)

        if state.kind == "active" and state.item:
            self.status_label.config(text=f"{WEEKDAY_LABELS[state.item.weekday]} / IN PROGRESS")
            self.task_label.config(text=state.item.title)
            self.timer_label.config(text=format_duration(state.remaining), fg=self.colors["accent"])
            if state.next_item:
                self.next_label.config(
                    text=f"NEXT {state.next_item.start.strftime('%H:%M')}  {state.next_item.title}"
                )
            else:
                self.next_label.config(text="TODAY CLEAR AFTER THIS")
        elif state.kind == "idle" and state.next_item:
            self.status_label.config(text=f"{WEEKDAY_LABELS[state.next_item.weekday]} / STANDBY")
            self.task_label.config(text="\u5f53\u524d\u7a7a\u6863")
            self.timer_label.config(text=format_duration(state.until_next), fg=self.colors["accent_2"])
            self.next_label.config(
                text=f"NEXT {state.next_item.start.strftime('%H:%M')}  {state.next_item.title}"
            )
        else:
            self.status_label.config(text="NO SIGNAL")
            self.task_label.config(text="\u6682\u65e0\u65e5\u7a0b")
            self.timer_label.config(text="--:--:--", fg=self.colors["muted"])
            self.next_label.config(text="OPEN EDITOR TO ADD SCHEDULE")

        self.today_strip.config(text=self._today_strip_text())

    def _draw_float_background(self, active_item: ScheduleItem | None, remaining) -> None:
        width = max(self.winfo_width(), 420)
        height = max(self.winfo_height(), 226)
        self.canvas.delete("all")

        self.canvas.create_rectangle(2, 2, width - 2, height - 2, fill=self.colors["bg"], outline="#26717c", width=1)
        self.canvas.create_rectangle(8, 8, width - 8, height - 8, outline="#123f48", width=1)
        self.canvas.create_rectangle(13, 13, width - 13, height - 13, outline="#0b252d", width=1)

        for x in range(18, width, 24):
            color = "#08232a" if x % 48 else "#0b3038"
            self.canvas.create_line(x, 14, x, height - 14, fill=color)
        for y in range(22, height, 22):
            color = "#08232a" if y % 44 else "#0b3038"
            self.canvas.create_line(14, y, width - 14, y, fill=color)

        self.canvas.create_line(22, 48, width - 26, 48, fill="#1f6570", width=1)
        self.canvas.create_line(22, 164, width - 26, 164, fill="#123944", width=1)
        self.canvas.create_rectangle(22, 48, 112, 51, fill=self.colors["accent"], outline="")
        self.canvas.create_rectangle(width - 142, height - 37, width - 26, height - 34, fill=self.colors["accent_2"], outline="")

        self.canvas.create_oval(width - 122, 70, width - 26, 166, outline="#164d58", width=2)
        self.canvas.create_oval(width - 105, 87, width - 43, 149, outline="#123842", width=1)
        self.canvas.create_oval(width - 86, 106, width - 62, 130, outline="#1e6873", width=1)

        extent = 52
        arc_color = self.colors["accent_2"]
        if active_item and remaining is not None:
            total = datetime.combine(datetime.today(), active_item.end) - datetime.combine(datetime.today(), active_item.start)
            total_seconds = max(1, total.total_seconds())
            left_ratio = max(0.0, min(1.0, remaining.total_seconds() / total_seconds))
            extent = int(360 * left_ratio)
            arc_color = self.colors["accent"]
        self.canvas.create_arc(width - 122, 70, width - 26, 166, start=90, extent=-extent, style="arc", outline=arc_color, width=5)
        self.canvas.create_text(width - 74, 118, text="SYNC", fill="#69a4ad", font=("Consolas", 9, "bold"))

    def _today_strip_text(self) -> str:
        items = today_items(self.schedule)
        if not items:
            return "TODAY: EMPTY"
        titles = "  /  ".join(item.title for item in items[:4])
        if len(items) > 4:
            titles += f"  /  +{len(items) - 4}"
        return f"TODAY: {titles}"

    def _render_editor_today(self) -> None:
        if self.editor_today_box is None or not self.editor_today_box.winfo_exists():
            return
        for child in self.editor_today_box.winfo_children():
            child.destroy()

        items = today_items(self.schedule)
        if not items:
            tk.Label(
                self.editor_today_box,
                text="\u4eca\u5929\u6ca1\u6709\u5b89\u6392",
                bg=self.colors["panel_2"],
                fg=self.colors["muted"],
                font=self.font_body,
                anchor="w",
            ).pack(fill="x")
            return

        for item in items:
            row = tk.Frame(self.editor_today_box, bg=self.colors["panel_2"])
            row.pack(fill="x", pady=7)
            tk.Label(
                row,
                text=f"{item.start.strftime('%H:%M')}-{item.end.strftime('%H:%M')}",
                bg=self.colors["panel_2"],
                fg=self.colors["accent"],
                font=("Consolas", 11, "bold"),
                width=14,
                anchor="w",
            ).pack(side="left")
            tk.Label(
                row,
                text=item.title,
                bg=self.colors["panel_2"],
                fg=self.colors["text"],
                font=("Microsoft YaHei UI", 12, "bold"),
                anchor="w",
            ).pack(side="left", fill="x", expand=True)


def main() -> None:
    try:
        app = RoutineManagerApp()
    except ScheduleParseError as exc:
        SCHEDULE_PATH.write_text(DEFAULT_SCHEDULE_TEXT, encoding="utf-8")
        messagebox.showwarning("\u65e5\u7a0b\u5df2\u91cd\u7f6e", f"\u539f\u65e5\u7a0b\u683c\u5f0f\u6709\u8bef\uff0c\u5df2\u6062\u590d\u9ed8\u8ba4\u3002\n\n{exc}")
        app = RoutineManagerApp()
    app.mainloop()


if __name__ == "__main__":
    main()
