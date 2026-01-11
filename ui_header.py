import tkinter as tk
from tkinter import filedialog, messagebox
import os
import datetime
import time
import threading
from selector import AreaSelector
from recorder import ScreenRecorder
import sounddevice as sd

class BorderWindow:
    def __init__(self, x, y, width, height):
        self.window = tk.Toplevel()
        self.window.attributes('-topmost', True)
        self.window.overrideredirect(True)
        self.window.attributes('-transparentcolor', 'white')
        self.window.geometry(f'{width}x{height}+{x}+{y}')
        
        self.canvas = tk.Canvas(self.window, width=width, height=height, 
                               bg='white', highlightthickness=0)
        self.canvas.pack()
        
        w, h = width, height
        self.canvas.create_rectangle(0, 0, w, h, outline='#ff0000', width=5)
        self.canvas.create_rectangle(2, 2, w-2, h-2, outline='#e74c3c', width=5)
        self.canvas.create_rectangle(4, 4, w-4, h-4, outline='#c0392b', width=2)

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
        
        # Draw rounded rectangle (oval-ish)
        padding = 5
        self.create_oval(padding, padding, self.width - padding, self.height - padding,
                        fill=color, outline="", width=0)
        
        # Text
        self.create_text(self.width//2, self.height//2, 
                        text=self.text, fill=self.fg_color, 
                        font=("Segoe UI", 10, "bold"))
    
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
        
        # Button background with gradient simulation
        if self.is_hovered:
            color = self.lighten_color(self.bg_color)
        else:
            color = self.bg_color
            
        # Rounded rectangle (simulated)
        self.create_rectangle(0, 0, self.width, self.height, 
                            fill=color, outline="", width=0)
        
        # Border highlight
        self.create_rectangle(1, 1, self.width-1, self.height-1,
                            outline=self.lighten_color(self.bg_color), width=2)
        
        # Text
        self.create_text(self.width//2, self.height//2, 
                        text=self.text, fill=self.fg_color, 
                        font=("Segoe UI", 12, "bold"))
    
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
        self.root.geometry("750x400")  # Compact size
        
        # Modern color palette with gradients
        self.colors = {
            "bg": "#0f0f1e",
            "sidebar": "#1a1a2e",
            "card": "#16213e",
            "header": "#0f3460",
            "accent": "#3498db",
            "accent_hover": "#5dade2",
            "rec": "#e74c3c",
            "rec_hover": "#ec7063",
            "success": "#2ecc71",
            "text": "#ecf0f1",
            "text_dim": "#95a5a6",
            "border": "#34495e",
            "gradient_start": "#667eea",
            "gradient_end": "#764ba2"
        }
        
        self.root.configure(bg=self.colors["bg"])
        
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
