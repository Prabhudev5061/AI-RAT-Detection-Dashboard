"""
Standalone Floating Desktop Privacy Indicator (Phone-Style Green/Orange/Red Dot)
Runs directly on the Windows Desktop.
Shows a glowing phone-style privacy indicator in the top-right corner of your screen
whenever any application accesses your Camera (Green), Microphone (Orange), or Remote Desktop (Red).
"""
import sys
import os
import tkinter as tk

# Add project root to sys.path
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

from core import privacy_monitor

class DesktopPrivacyOverlay:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Privacy Dot")
        
        # Borderless, Always On Top, Tool Window
        self.root.overrideredirect(True)
        self.root.wm_attributes("-topmost", True)
        self.root.wm_attributes("-alpha", 0.92)

        # Dark cyber styling
        self.bg_color = "#090a16"
        self.root.configure(bg=self.bg_color)

        # Position at top-right of primary screen
        screen_w = self.root.winfo_screenwidth()
        pill_w = 210
        pill_h = 36
        pos_x = screen_w - pill_w - 20
        pos_y = 15
        self.root.geometry(f"{pill_w}x{pill_h}+{pos_x}+{pos_y}")

        # Frame for pill aesthetic
        self.frame = tk.Frame(self.root, bg=self.bg_color, highlightbackground="#10b981", highlightthickness=1)
        self.frame.pack(fill=tk.BOTH, expand=True)

        # Label inside pill
        self.label = tk.Label(
            self.frame,
            text="🛡️ Privacy Secure",
            font=("Segoe UI", 9, "bold"),
            fg="#a7f3d0",
            bg=self.bg_color,
            padx=8,
            pady=4
        )
        self.label.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        # Make window draggable
        self.label.bind("<ButtonPress-1>", self.start_move)
        self.label.bind("<B1-Motion>", self.do_move)
        
        # Right click to close
        self.label.bind("<Button-3>", lambda e: self.root.destroy())

        # Start monitoring loop
        self.poll_privacy()

    def start_move(self, event):
        self.x = event.x
        self.y = event.y

    def do_move(self, event):
        deltax = event.x - self.x
        deltay = event.y - self.y
        x = self.root.winfo_x() + deltax
        y = self.root.winfo_y() + deltay
        self.root.geometry(f"+{x}+{y}")

    def poll_privacy(self):
        try:
            snapshot = privacy_monitor.get_complete_privacy_snapshot()
            cam_active = snapshot.get("camera_active", False)
            mic_active = snapshot.get("mic_active", False)
            remote_active = snapshot.get("remote_active", False)

            if cam_active and mic_active:
                cam_app = (snapshot.get("camera_apps", []) or ["App"])[0]
                self.label.config(text=f"🟢 📹 CAM + 🎙️ MIC ({cam_app[:8]})", fg="#ffffff")
                self.frame.config(highlightbackground="#10b981")
            elif cam_active:
                cam_app = (snapshot.get("camera_apps", []) or ["App"])[0]
                self.label.config(text=f"🟢 📹 Camera: {cam_app[:14]}", fg="#ffffff")
                self.frame.config(highlightbackground="#10b981")
            elif mic_active:
                mic_app = (snapshot.get("mic_apps", []) or ["App"])[0]
                self.label.config(text=f"🟠 🎙️ Mic: {mic_app[:14]}", fg="#ffffff")
                self.frame.config(highlightbackground="#f59e0b")
            elif remote_active:
                self.label.config(text="🔴 ⚠️ Remote Access Active", fg="#ffffff")
                self.frame.config(highlightbackground="#ef4444")
            else:
                self.label.config(text="🛡️ Privacy Secure", fg="#6ee7b7")
                self.frame.config(highlightbackground="#065f46")

        except Exception:
            self.label.config(text="🛡️ Privacy Monitor", fg="#94a3b8")

        # Poll every 1000ms (1 second)
        self.root.after(1000, self.poll_privacy)

    def run(self):
        self.root.mainloop()

if __name__ == "__main__":
    app = DesktopPrivacyOverlay()
    app.run()
