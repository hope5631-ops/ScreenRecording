import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import time
import datetime
import threading
import os
import subprocess
from selector import AreaSelector
from recorder import ScreenRecorder

class ToolTip:
    """Simple tooltip class for hover hints."""
    def __init__(self, widget, text):
        self.widget = widget
        self.text = text
        self.tooltip = None
        self.widget.bind("<Enter>", self.show_tooltip)
        self.widget.bind("<Leave>", self.hide_tooltip)
    
    def show_tooltip(self, event=None):
        # Get widget position
        x = self.widget.winfo_rootx() + 25
        y = self.widget.winfo_rooty() + self.widget.winfo_height() + 5
        
        self.tooltip = tk.Toplevel(self.widget)
        self.tooltip.wm_overrideredirect(True)
        self.tooltip.wm_geometry(f"+{x}+{y}")
        
        label = tk.Label(self.tooltip, text=self.text, 
                        background="#2c3e50", foreground="white",
                        relief="solid", borderwidth=1,
                        font=("맑은 고딕", 9), padx=8, pady=4)
        label.pack()
    
    def hide_tooltip(self, event=None):
        if self.tooltip:
            self.tooltip.destroy()
            self.tooltip = None

class BorderWindow:
    """Interactive border window with drag and resize capabilities."""
    def __init__(self, parent, area, cancel_callback=None):
        self.parent = parent
        self.area = area
        self.cancel_callback = cancel_callback
        self.window = tk.Toplevel(parent)
        self.window.overrideredirect(True)
        self.window.attributes('-topmost', True)
        self.window.attributes('-transparentcolor', 'white')
        
        # Drag state
        self.drag_data = {"x": 0, "y": 0, "dragging": False}
        self.resize_data = {"resizing": False, "edge": None}
        
        self.update_geometry()
        
        self.canvas = tk.Canvas(self.window, bg='white', highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        
        self.draw_border()
        
        # Bind mouse events for dragging and resizing
        self.canvas.bind("<Button-1>", self.on_press)
        self.canvas.bind("<B1-Motion>", self.on_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_release)
        self.canvas.bind("<Motion>", self.on_motion)
        
        # Bind ESC key to cancel
        self.window.bind("<Escape>", self.on_escape)
        self.window.focus_force()
    
    def update_geometry(self):
        x = self.area['left'] - 5
        y = self.area['top'] - 5
        w = self.area['width'] + 10
        h = self.area['height'] + 10
        self.window.geometry(f"{w}x{h}+{x}+{y}")
        self.width = w
        self.height = h
    
    def draw_border(self):
        self.canvas.delete("all")
        w, h = self.width, self.height
        
        # Main border
        self.canvas.create_rectangle(2, 2, w-2, h-2, outline='#e74c3c', width=5, tags="border")
        self.canvas.create_rectangle(4, 4, w-4, h-4, outline='#c0392b', width=2, tags="border")
        
        # Resize handles (8 points)
        handle_size = 10
        handles = [
            (0, 0, "nw"),  # top-left
            (w//2, 0, "n"),  # top
            (w, 0, "ne"),  # top-right
            (w, h//2, "e"),  # right
            (w, h, "se"),  # bottom-right
            (w//2, h, "s"),  # bottom
            (0, h, "sw"),  # bottom-left
            (0, h//2, "w"),  # left
        ]
        
        for x, y, edge in handles:
            self.canvas.create_rectangle(
                x - handle_size//2, y - handle_size//2,
                x + handle_size//2, y + handle_size//2,
                fill='#3498db', outline='white', width=2, tags=f"handle_{edge}"
            )
    
    def get_edge_at_pos(self, x, y):
        """Determine which edge/handle is at the given position."""
        w, h = self.width, self.height
        threshold = 15
        
        # Check corners first
        if x < threshold and y < threshold:
            return "nw"
        elif x > w - threshold and y < threshold:
            return "ne"
        elif x > w - threshold and y > h - threshold:
            return "se"
        elif x < threshold and y > h - threshold:
            return "sw"
        # Check edges
        elif y < threshold:
            return "n"
        elif y > h - threshold:
            return "s"
        elif x < threshold:
            return "w"
        elif x > w - threshold:
            return "e"
        
        return None
    
    def on_motion(self, event):
        """Update cursor based on position."""
        edge = self.get_edge_at_pos(event.x, event.y)
        
        if edge in ["nw", "se"]:
            self.canvas.config(cursor="size_nw_se")
        elif edge in ["ne", "sw"]:
            self.canvas.config(cursor="size_ne_sw")
        elif edge in ["n", "s"]:
            self.canvas.config(cursor="size_ns")
        elif edge in ["e", "w"]:
            self.canvas.config(cursor="size_we")
        else:
            self.canvas.config(cursor="fleur")  # Move cursor
    
    def on_press(self, event):
        """Start drag or resize."""
        self.drag_data["x"] = event.x
        self.drag_data["y"] = event.y
        
        edge = self.get_edge_at_pos(event.x, event.y)
        
        if edge:
            self.resize_data["resizing"] = True
            self.resize_data["edge"] = edge
        else:
            self.drag_data["dragging"] = True
    
    def on_drag(self, event):
        """Handle dragging or resizing."""
        if self.resize_data["resizing"]:
            self.handle_resize(event)
        elif self.drag_data["dragging"]:
            self.handle_move(event)
    
    def handle_move(self, event):
        """Move the entire window."""
        dx = event.x - self.drag_data["x"]
        dy = event.y - self.drag_data["y"]
        
        self.area['left'] += dx
        self.area['top'] += dy
        
        self.update_geometry()
        self.draw_border()
    
    def handle_resize(self, event):
        """Resize the window based on edge."""
        edge = self.resize_data["edge"]
        dx = event.x - self.drag_data["x"]
        dy = event.y - self.drag_data["y"]
        
        if "w" in edge:  # Left edge
            self.area['left'] += dx
            self.area['width'] -= dx
        if "e" in edge:  # Right edge
            self.area['width'] += dx
            self.drag_data["x"] = event.x
        if "n" in edge:  # Top edge
            self.area['top'] += dy
            self.area['height'] -= dy
        if "s" in edge:  # Bottom edge
            self.area['height'] += dy
            self.drag_data["y"] = event.y
        
        # Minimum size
        if self.area['width'] < 50:
            self.area['width'] = 50
        if self.area['height'] < 50:
            self.area['height'] = 50
        
        self.update_geometry()
        self.draw_border()
    
    def on_release(self, event):
        """End drag or resize."""
        self.drag_data["dragging"] = False
        self.resize_data["resizing"] = False
        self.resize_data["edge"] = None
    
    def on_escape(self, event):
        """Handle ESC key press to cancel selection."""
        if self.cancel_callback:
            self.cancel_callback()

    def destroy(self):
        if self.window.winfo_exists():
            self.window.destroy()

class RoundedButton(tk.Canvas):
    """Rounded/Oval button using Canvas"""
    def __init__(self, parent, text, command, bg_color, fg_color="white", width=150, height=45, **kwargs):
        super().__init__(parent, width=width, height=height, highlightthickness=0, bg=parent['bg'])
        
        self.command = command
        self.bg_color = bg_color
        self.fg_color = fg_color
        self.text = text
        self.width = width
        self.height = height
        self.is_hovered = False
        
        self.draw_button()
        
        self.bind("<Button-1>", self.on_click)
        self.bind("<Enter>", self.on_enter)
        self.bind("<Leave>", self.on_leave)
    
    def draw_button(self):
        self.delete("all")
        
        # Determine color based on hover state
        if self.is_hovered:
            color = self.lighten_color(self.bg_color)
        else:
            color = self.bg_color
        
        # Draw rounded rectangle
        radius = 15
        padding = 2
        x1, y1 = padding, padding
        x2, y2 = self.width - padding, self.height - padding
        
        # Create rounded rectangle using polygons
        points = [
            x1 + radius, y1,
            x2 - radius, y1,
            x2, y1,
            x2, y1 + radius,
            x2, y2 - radius,
            x2, y2,
            x2 - radius, y2,
            x1 + radius, y2,
            x1, y2,
            x1, y2 - radius,
            x1, y1 + radius,
            x1, y1
        ]
        
        self.create_polygon(points, fill=color, outline="", smooth=True)
        
        # Text with better font
        self.create_text(self.width//2, self.height//2, 
                        text=self.text, fill=self.fg_color, 
                        font=("맑은 고딕", 11, "bold"))
    
    def lighten_color(self, color):
        """Lighten a hex color"""
        color = color.lstrip('#')
        r, g, b = int(color[0:2], 16), int(color[2:4], 16), int(color[4:6], 16)
        r = min(255, r + 30)
        g = min(255, g + 30)
        b = min(255, b + 30)
        return f"#{r:02x}{g:02x}{b:02x}"
    
    def on_click(self, event):
        if self.command:
            self.command()
    
    def on_enter(self, event):
        self.is_hovered = True
        self.draw_button()
        self.config(cursor="hand2")
    
    def on_leave(self, event):
        self.is_hovered = False
        self.draw_button()
        self.config(cursor="")

class ModernButton(tk.Canvas):
    """Custom modern button with gradient and hover effects"""
    def __init__(self, parent, text, command, bg_color, fg_color="white", width=120, height=50, **kwargs):
        super().__init__(parent, width=width, height=height, highlightthickness=0, bg=parent['bg'])
        
        self.command = command
        self.bg_color = bg_color
        self.fg_color = fg_color
        self.text = text
        self.width = width
        self.height = height
        self.is_hovered = False
        
        self.draw_button()
        
        self.bind("<Button-1>", self.on_click)
        self.bind("<Enter>", self.on_enter)
        self.bind("<Leave>", self.on_leave)
    
    def draw_button(self):
        self.delete("all")
        
        # Shadow effect
        shadow_offset = 3
        self.create_rectangle(shadow_offset, shadow_offset, 
                            self.width + shadow_offset, self.height + shadow_offset,
                            fill="#000000", outline="", stipple="gray50")
        
        # Button background color
        if self.is_hovered:
            color = self.lighten_color(self.bg_color)
        else:
            color = self.bg_color
        
        # Draw rounded rectangle
        radius = 12
        padding = 0
        x1, y1 = padding, padding
        x2, y2 = self.width - padding, self.height - padding
        
        # Create rounded rectangle using polygons
        points = [
            x1 + radius, y1,
            x2 - radius, y1,
            x2, y1,
            x2, y1 + radius,
            x2, y2 - radius,
            x2, y2,
            x2 - radius, y2,
            x1 + radius, y2,
            x1, y2,
            x1, y2 - radius,
            x1, y1 + radius,
            x1, y1
        ]
        
        self.create_polygon(points, fill=color, outline="", smooth=True)
        
        # Border highlight
        self.create_rectangle(2, 2, self.width-2, self.height-2,
                            outline=self.lighten_color(self.bg_color), width=1)
        
        # Text with better font
        self.create_text(self.width//2, self.height//2, 
                        text=self.text, fill=self.fg_color, 
                        font=("맑은 고딕", 12, "bold"))
    
    def lighten_color(self, color):
        """Lighten a hex color"""
        color = color.lstrip('#')
        r, g, b = int(color[0:2], 16), int(color[2:4], 16), int(color[4:6], 16)
        r = min(255, r + 30)
        g = min(255, g + 30)
        b = min(255, b + 30)
        return f"#{r:02x}{g:02x}{b:02x}"
    
    def on_click(self, event):
        if self.command:
            self.command()
    
    def on_enter(self, event):
        self.is_hovered = True
        self.draw_button()
        self.config(cursor="hand2")
    
    def on_leave(self, event):
        self.is_hovered = False
        self.draw_button()
        self.config(cursor="")

class RecorderUI:
    def __init__(self, root):
        self.root = root
        self.root.title("🎬 Screen Recorder Pro")
        self.root.geometry("750x400")  # Initial size
        
        # Allow resizing with minimum size
        self.root.minsize(650, 350)
        self.root.resizable(True, True)
        
        # Modern color palette with darker tones
        self.colors = {
            "bg": "#0f0f1e",
            "sidebar": "#1a1a2e",
            "card": "#16213e",
            "header": "#0f3460",
            "accent": "#2c3e50",  # Darker blue-gray
            "accent_hover": "#34495e",
            "rec": "#c0392b",  # Darker red
            "rec_hover": "#e74c3c",
            "success": "#27ae60",  # Darker green
            "text": "#ecf0f1",
            "text_dim": "#95a5a6",
            "border": "#34495e",
            "gradient_start": "#667eea",
            "gradient_end": "#764ba2"
        }
        
        self.root.configure(bg=self.colors["bg"])
        
        # Try to set window background (Windows-specific)
        try:
            self.root.wm_attributes('-alpha', 1.0)
        except:
            pass
        
        self.selected_area = None
        self.recorder = None
        self.border_win = None
        self.is_recording = False
        self.start_time = None
        self.scheduled_duration = tk.StringVar(value="00:00:00")
        self.output_dir = os.path.abspath(os.getcwd())
        self.record_audio = tk.BooleanVar(value=True)
        self.reduce_noise = tk.BooleanVar(value=True)
        self.audio_device_index = self.detect_system_audio_device()
        
        self.setup_ui()
        self.update_loop()

    def setup_ui(self):
        # Top Header with darker gradient
        header = tk.Canvas(self.root, height=70, bg=self.colors["bg"], highlightthickness=0)
        header.pack(side="top", fill="x")
        
        # Bind to window resize to update gradient
        self.root.bind("<Configure>", lambda e: self.update_header_gradient(header))
        
        # Initial gradient
        self.update_header_gradient(header)
        
        # Logo and title
        header.create_text(30, 35, text="🎬", font=("Segoe UI", 24), fill=self.colors["text"], anchor="w")
        header.create_text(70, 35, text="Screen Recorder Pro", 
                          font=("Segoe UI", 18, "bold"), fill=self.colors["text"], anchor="w")
        
        
        # Header icons (positioned relative to right edge)
        self.folder_btn = tk.Label(self.root, text="📁", fg=self.colors["text"], bg=self.colors["header"], 
                              font=("Segoe UI", 16), cursor="hand2")
        # Place relative to right edge (relx=1.0) with offset
        self.folder_btn.place(relx=1.0, x=-30, y=25, anchor="ne")
        self.folder_btn.bind("<Button-1>", lambda e: self.open_output_folder())

        # Main container
        main_container = tk.Frame(self.root, bg=self.colors["bg"])
        main_container.pack(fill="both", expand=True, padx=20, pady=20)

        # Mode cards - Compact
        cards_frame = tk.Frame(main_container, bg=self.colors["bg"])
        cards_frame.pack(fill="x", pady=(0, 20))

        tk.Label(cards_frame, text="녹화 모드:", fg=self.colors["text_dim"], 
                 bg=self.colors["bg"], font=("Segoe UI", 10)).pack(side="left", padx=(0, 10))

        area_btn = RoundedButton(cards_frame, "📐 사각형 영역", self.select_area, 
                     self.colors["accent"], width=150, height=45)
        area_btn.pack(side="left", padx=5)
        ToolTip(area_btn, "영역 선택 후 드래그로 이동/크기 조절\nESC 키로 취소")
        
        fullscreen_btn = RoundedButton(cards_frame, "🖥️ 전체 화면", lambda: self.on_area_selected(None),
                     self.colors["accent"], width=150, height=45)
        fullscreen_btn.pack(side="left", padx=5)
        ToolTip(fullscreen_btn, "모니터 전체 화면을 녹화합니다")


        # Status section
        status_frame = tk.Frame(main_container, bg=self.colors["card"])
        status_frame.pack(fill="x", pady=(0, 20))
        
        status_inner = tk.Frame(status_frame, bg=self.colors["card"])
        status_inner.pack(padx=20, pady=15)
        
        
        tk.Label(status_inner, text="📊 상태:", fg=self.colors["text_dim"], 
                 bg=self.colors["card"], font=("Segoe UI", 10)).pack(side="left")
        self.status_label = tk.Label(status_inner, text="준비 완료", fg=self.colors["success"], 
                                     bg=self.colors["card"], font=("Segoe UI", 10, "bold"))
        self.status_label.pack(side="left", padx=10)

        # Control panel
        control_frame = tk.Frame(main_container, bg=self.colors["bg"])
        control_frame.pack(fill="x")

        # Timer display
        timer_container = tk.Frame(control_frame, bg=self.colors["card"])
        timer_container.pack(side="left", padx=10)
        
        tk.Label(timer_container, text="⏱️", fg=self.colors["text"], 
                 bg=self.colors["card"], font=("Segoe UI", 20)).pack(side="left", padx=10, pady=10)
        self.timer_label = tk.Label(timer_container, text="00:00:00", fg=self.colors["rec"], 
                                    bg=self.colors["card"], font=("Segoe UI", 24, "bold"))
        self.timer_label.pack(side="left", padx=10, pady=10)

        # Buttons
        button_frame = tk.Frame(control_frame, bg=self.colors["bg"])
        button_frame.pack(side="right")

        self.rec_btn = ModernButton(button_frame, "● REC", self.toggle_recording, 
                                    self.colors["rec"], width=140, height=60)
        self.rec_btn.pack(side="left", padx=5)
        ToolTip(self.rec_btn, "녹화 시작/중지")

        self.save_btn = ModernButton(button_frame, "💾 SAVE", self.save_recording, 
                                     self.colors["success"], width=120, height=60)
        self.save_btn.pack(side="left", padx=5)
        self.save_btn.config(state="disabled")
        ToolTip(self.save_btn, "녹화본을 저장합니다")

        self.cancel_btn = ModernButton(button_frame, "✖ CANCEL", self.cancel_current_recording, 
                                       self.colors["border"], width=120, height=60)
        self.cancel_btn.pack(side="left", padx=5)
        self.cancel_btn.config(state="disabled")
        ToolTip(self.cancel_btn, "녹화를 취소하고 삭제합니다")


        # Footer with settings
        footer_frame = tk.Frame(main_container, bg=self.colors["bg"])
        footer_frame.pack(fill="x", pady=(10, 0))
        
        # Left: Audio toggle
        tk.Checkbutton(footer_frame, text="🔊 시스템 소리", variable=self.record_audio,
                       bg=self.colors["bg"], fg=self.colors["text"], 
                       activebackground=self.colors["bg"],
                       selectcolor=self.colors["sidebar"], font=("Segoe UI", 10)).pack(side="left")
        
        # Right: Auto-stop timer
        tk.Label(footer_frame, text="⏱️ 자동종료:", fg=self.colors["text_dim"], 
                 bg=self.colors["bg"], font=("Segoe UI", 10)).pack(side="right", padx=(0, 5))
        tk.Entry(footer_frame, textvariable=self.scheduled_duration, width=12,
                bg=self.colors["sidebar"], fg=self.colors["text"], 
                font=("Segoe UI", 10), borderwidth=1, relief="solid",
                insertbackground=self.colors["accent"]).pack(side="right")

    def blend_colors(self, color1, color2, alpha):
        """Blend two hex colors"""
        c1 = color1.lstrip('#')
        c2 = color2.lstrip('#')
        r1, g1, b1 = int(c1[0:2], 16), int(c1[2:4], 16), int(c1[4:6], 16)
        r2, g2, b2 = int(c2[0:2], 16), int(c2[2:4], 16), int(c2[4:6], 16)
        r = int(r1 + (r2 - r1) * alpha)
        g = int(g1 + (g2 - g1) * alpha)
        b = int(b1 + (b2 - b1) * alpha)
        return f"#{r:02x}{g:02x}{b:02x}"
    
    def update_header_gradient(self, header):
        """Update header gradient based on current window width."""
        width = self.root.winfo_width()
        header.delete("all")
        for i in range(70):
            alpha = i / 70
            header.create_line(0, i, width, i, fill=self.blend_colors(self.colors["bg"], 
                                                                       self.colors["header"], alpha))
        # Redraw title
        header.create_text(30, 35, text="🎬", font=("Segoe UI", 24), fill=self.colors["text"], anchor="w")
        header.create_text(70, 35, text="Screen Recorder Pro", 
                          font=("Segoe UI", 18, "bold"), fill=self.colors["text"], anchor="w")
    

    def create_modern_card(self, parent, icon, title, description, command):
        card = tk.Frame(parent, bg=self.colors["card"], width=200, height=140, 
                       highlightbackground=self.colors["border"], highlightthickness=2)
        card.pack_propagate(False)
        
        # Icon
        tk.Label(card, text=icon, fg=self.colors["accent"], bg=self.colors["card"], 
                 font=("Segoe UI", 32)).pack(pady=(15, 5))
        
        # Title
        tk.Label(card, text=title, fg=self.colors["text"], bg=self.colors["card"], 
                 font=("Segoe UI", 12, "bold")).pack()
        
        # Description
        tk.Label(card, text=description, fg=self.colors["text_dim"], bg=self.colors["card"], 
                 font=("Segoe UI", 8), wraplength=180).pack(pady=5)
        
        # Make card clickable
        def on_enter(e):
            card.config(bg=self.colors["header"], highlightbackground=self.colors["accent"])
            for widget in card.winfo_children():
                widget.config(bg=self.colors["header"])
        
        def on_leave(e):
            card.config(bg=self.colors["card"], highlightbackground=self.colors["border"])
            for widget in card.winfo_children():
                widget.config(bg=self.colors["card"])
        
        card.bind("<Enter>", on_enter)
        card.bind("<Leave>", on_leave)
        card.bind("<Button-1>", lambda e: command())
        for widget in card.winfo_children():
            widget.bind("<Button-1>", lambda e: command())
        
        card.config(cursor="hand2")
        
        return card

    def select_area(self):
        AreaSelector(self.root, self.on_area_selected)
    
    def cancel_area_selection(self):
        """Cancel the current area selection and reset to ready state."""
        if self.border_win:
            self.border_win.destroy()
            self.border_win = None
        
        self.selected_area = None
        self.status_label.config(text="준비 완료", fg=self.colors["success"])
        self.cancel_area_btn.pack_forget()

    def on_area_selected(self, area):
        self.root.deiconify()
        if self.border_win:
            self.border_win.destroy()
            self.border_win = None
            
        if area:
            self.selected_area = area
            self.border_win = BorderWindow(self.root, self.selected_area, self.cancel_area_selection)
            self.status_label.config(text=f"영역 선택됨 ({area['width']}x{area['height']}) - ESC로 취소", 
                                    fg=self.colors["success"])
        else:
            self.selected_area = None
            self.status_label.config(text="전체 화면 모드", fg=self.colors["success"])

    def toggle_recording(self):
        if not self.is_recording:
            self.start_recording()
        else:
            self.stop_recording()

    def save_recording(self):
        """Triggered when user clicks SAVE button after stopping."""
        save_path = filedialog.asksaveasfilename(
            initialdir=self.output_dir,
            title="녹화본 저장",
            defaultextension=".mp4",
            filetypes=[("MP4 files", "*.mp4"), ("All files", "*.*")],
            initialfile=f"녹화_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.mp4"
        )
        
        if not save_path:
            return

        self.status_label.config(text="병합 중...", fg=self.colors["accent"])
        self.root.update()
        
        threading.Thread(target=self._finalize_task, args=(save_path,), daemon=True).start()

    def cancel_current_recording(self):
        """Deletes temp files and resets UI."""
        if self.recorder:
            self.recorder.cancel()
        self.reset_ui()

    def start_recording(self):
        device_idx = self.audio_device_index if self.record_audio.get() else None
        
        self.recorder = ScreenRecorder(area=self.selected_area, output_file="temp_output.mp4", 
                                       record_audio=self.record_audio.get(),
                                       audio_device_index=device_idx)
        
        try:
            time_str = self.scheduled_duration.get().strip()
            self.max_duration = self.parse_time_string(time_str)
            if self.max_duration == 0: self.max_duration = None
        except:
            self.max_duration = None

        if self.selected_area and not self.border_win:
            self.border_win = BorderWindow(self.root, self.selected_area)
        elif self.border_win:
            self.border_win.window.attributes('-topmost', True)

        self.recorder.start()
        self.is_recording = True
        self.start_time = time.time()
        
        self.rec_btn.text = "■ STOP"
        self.rec_btn.bg_color = "#34495e"
        self.rec_btn.draw_button()
        self.save_btn.config(state="disabled")
        self.cancel_btn.config(state="disabled")
        self.status_label.config(text="녹화 중...", fg=self.colors["rec"])

    def stop_recording(self):
        """Stops recording and enables Save/Cancel buttons."""
        if self.recorder:
            self.status_label.config(text="중지 중...", fg=self.colors["text_dim"])
            self.root.update()
            threading.Thread(target=self._stop_recorder_task, daemon=True).start()
        else:
            self.reset_ui()

    def _stop_recorder_task(self):
        """Background task to stop recording threads."""
        if self.recorder:
            self.recorder.stop()
            self.root.after(0, self._enable_save_cancel)

    def _enable_save_cancel(self):
        """Enable Save/Cancel buttons after stopping."""
        self.is_recording = False
        self.rec_btn.text = "● REC"
        self.rec_btn.bg_color = self.colors["rec"]
        self.rec_btn.draw_button()
        self.rec_btn.config(state="disabled")
        self.save_btn.config(state="normal")
        self.cancel_btn.config(state="normal")
        self.status_label.config(text="중지됨. SAVE를 눌러 저장하세요.", fg=self.colors["text_dim"])

    def _finalize_task(self, save_path):
        """Background task to merge and save final file."""
        if self.recorder:
            self.recorder.finalize(save_path)
            self.root.after(0, lambda: messagebox.showinfo("완료", f"녹화가 저장되었습니다:\n{save_path}"))
        self.root.after(0, self.reset_ui)

    def reset_ui(self):
        self.is_recording = False
        self.start_time = None
        self.recorder = None
        self.rec_btn.text = "● REC"
        self.rec_btn.bg_color = self.colors["rec"]
        self.rec_btn.draw_button()
        self.rec_btn.config(state="normal")
        self.save_btn.config(state="disabled")
        self.cancel_btn.config(state="disabled")
        self.timer_label.config(text="00:00:00")
        self.status_label.config(text="준비 완료", fg=self.colors["success"])

    def open_output_folder(self):
        try:
            if os.path.exists(self.output_dir):
                os.startfile(self.output_dir) if os.name == 'nt' else subprocess.call(['open', self.output_dir])
        except: pass

    def select_output_dir(self):
        selected = filedialog.askdirectory(initialdir=self.output_dir, title="저장 폴더 선택")
        if selected:
            self.output_dir = os.path.abspath(selected)
            self.path_label.config(text=self.output_dir)

    def parse_time_string(self, time_str):
        parts = time_str.split(':')
        seconds = 0
        try:
            if len(parts) == 3: seconds += int(parts[0]) * 3600 + int(parts[1]) * 60 + int(parts[2])
            elif len(parts) == 2: seconds += int(parts[0]) * 60 + int(parts[1])
            elif len(parts) == 1: seconds += int(parts[0])
            return seconds
        except: return 0

    def detect_system_audio_device(self):
        """Tries to find Stereo Mix or WASAPI loopback for system audio."""
        import sounddevice as sd
        devices = sd.query_devices()
        
        for i, d in enumerate(devices):
            if d['max_input_channels'] > 0:
                name = d['name'].lower()
                if "stereo mix" in name or "스테레오 믹스" in name:
                    print(f"Detected System Audio Device: {d['name']} at index {i}")
                    return i
        
        return None

    def update_loop(self):
        if self.is_recording:
            elapsed = time.time() - self.start_time
            self.timer_label.config(text=str(datetime.timedelta(seconds=int(elapsed))))
            if self.max_duration and elapsed >= self.max_duration:
                self.stop_recording()
        self.root.after(100, self.update_loop)

if __name__ == "__main__":
    root = tk.Tk()
    app = RecorderUI(root)
    root.mainloop()
