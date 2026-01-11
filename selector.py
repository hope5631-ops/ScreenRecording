import tkinter as tk

class AreaSelector:
    """
    Shows a transparent full-screen overlay to allow the user to drag and select an area of the screen.
    Now uses Toplevel to avoid crashing the main Tk instance.
    """
    def __init__(self, parent, callback):
        self.parent = parent
        self.callback = callback
        
        self.window = tk.Toplevel(parent)
        self.window.attributes('-alpha', 0.3)
        self.window.attributes('-fullscreen', True)
        self.window.attributes('-topmost', True)
        self.window.config(cursor="cross")
        
        self.canvas = tk.Canvas(self.window, cursor="cross", bg="grey")
        self.canvas.pack(fill="both", expand=True)
        
        self.start_x = None
        self.start_y = None
        self.rect = None
        self.area = None

        self.canvas.bind("<ButtonPress-1>", self.on_button_press)
        self.canvas.bind("<B1-Motion>", self.on_move_press)
        self.canvas.bind("<ButtonRelease-1>", self.on_button_release)
        self.window.bind("<Escape>", lambda e: self.close())

    def on_button_press(self, event):
        self.start_x = event.x
        self.start_y = event.y
        self.rect = self.canvas.create_rectangle(self.start_x, self.start_y, 1, 1, outline='red', width=3)

    def on_move_press(self, event):
        cur_x, cur_y = (event.x, event.y)
        self.canvas.coords(self.rect, self.start_x, self.start_y, cur_x, cur_y)

    def on_button_release(self, event):
        end_x, end_y = (event.x, event.y)
        x1 = min(self.start_x, end_x)
        y1 = min(self.start_y, end_y)
        x2 = max(self.start_x, end_x)
        y2 = max(self.start_y, end_y)
        
        width = x2 - x1
        height = y2 - y1
        
        if width > 0 and height > 0:
            self.area = {"top": y1, "left": x1, "width": width, "height": height}
        
        self.close()

    def close(self):
        self.callback(self.area)
        if hasattr(self, 'window') and self.window.winfo_exists():
            self.window.destroy()

if __name__ == "__main__":
    # For standalone testing
    root = tk.Tk()
    def test_callback(area):
        print(f"Selected area: {area}")
        root.destroy()
    
    btn = tk.Button(root, text="Select", command=lambda: AreaSelector(root, test_callback))
    btn.pack()
    root.mainloop()
