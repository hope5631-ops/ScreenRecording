import logging
import os
import sys
import traceback
import tkinter as tk
from tkinter import messagebox
import tempfile

# Setup logging IMMEDIATELY
log_file = os.path.join(tempfile.gettempdir(), "ScreenRecorderPro_Debug.log")
logging.basicConfig(
    filename=log_file,
    level=logging.DEBUG,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logging.info("--------------------------------------------------")
logging.info(f"Application started. Log file: {log_file}")

# Wrap imports in try-except to catch import errors
try:
    from ui import RecorderUI
except Exception as e:
    logging.critical("Failed to import UI:", exc_info=True)
    # Since UI failed, try to show simple error box
    root = tk.Tk()
    root.withdraw()
    messagebox.showerror("Startup Error", f"Failed to load application:\n{e}\n\nSee log: {log_file}")
    sys.exit(1)

def main():
    try:
        logging.info("Initializing Root Window...")
        root = tk.Tk()
        
        # Optional: Show startup message for debugging
        # messagebox.showinfo("Debug Info", f"App Started.\nLog file: {log_file}")
        
        app = RecorderUI(root)
        logging.info("UI initialized. Starting mainloop.")
        root.mainloop()
        logging.info("Application finished normally.")
    except Exception as e:
        logging.critical("Unhandled exception in main application loop:")
        logging.critical(traceback.format_exc())
        messagebox.showerror("Runtime Error", f"An error occurred:\n{e}\n\nSee log: {log_file}")
        sys.exit(1)

if __name__ == "__main__":
    main()
