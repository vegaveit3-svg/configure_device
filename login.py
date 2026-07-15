import tkinter as tk
from tkinter import ttk, messagebox
import requests
import sys
import os
import threading
import json
import time

# --- Configuration ---
SESSION_EXPIRY_HOURS = 2  # Set how many hours the user stays logged in (e.g. 2, 4)
SESSION_FILE = "session.json"
# ---------------------

class Theme:
    BG_ROOT = "#F4F7F6"
    BG_CARD = "#FFFFFF"
    BG_INPUT = "#F0F2F5"
    TEXT_PRIMARY = "#1E2022"
    TEXT_SECONDARY = "#67727E"
    BORDER = "#E2E8F0"
    BTN_BASE = "#6e2ab7"
    BTN_HOVER = "#53208c"
    ACCENT_DANGER = "#ef4444"
    ACCENT_SUCCESS = "#10b981"
    ACCENT_INFO = "#0ea5e9"
    ACCENT_WARNING = "#f59e0b"

class ToastNotification:
    def __init__(self, parent):
        self.parent = parent

    def show(self, message, type_="success", duration=2000):
        toast = tk.Toplevel(self.parent)
        toast.overrideredirect(True)
        toast.attributes('-topmost', True)

        colors = {
            "info": (Theme.BG_CARD, Theme.ACCENT_INFO),
            "success": (Theme.BG_CARD, Theme.ACCENT_SUCCESS),
            "warning": (Theme.BG_CARD, Theme.ACCENT_WARNING),
            "error": (Theme.BG_CARD, Theme.ACCENT_DANGER)
        }

        bg, border = colors.get(type_, colors["success"])

        frame = tk.Frame(toast, bg=bg, highlightbackground=border,
                         highlightthickness=2, padx=20, pady=12)
        frame.pack()

        label = tk.Label(frame, text=message, bg=bg, fg=Theme.TEXT_PRIMARY,
                         font=("Segoe UI", 10, "bold"), wraplength=300)
        label.pack()

        toast.update_idletasks()
        # Center the toast in the parent window
        x = self.parent.winfo_x() + (self.parent.winfo_width() // 2) - (toast.winfo_width() // 2)
        y = self.parent.winfo_y() + self.parent.winfo_height() - toast.winfo_height() - 20
        toast.geometry(f"+{x}+{y}")

        toast.after(duration, toast.destroy)

class LoginWindow:
    def __init__(self, root):
        self.root = root
        self.root.title("System Login")
        self.root.geometry("400x450")
        self.root.configure(bg=Theme.BG_ROOT)
        self.root.resizable(False, False)
        
        self.toast = ToastNotification(self.root)
        
        # Center window
        self.center_window(400, 450)
        
        # Main Card
        self.card = tk.Frame(self.root, bg=Theme.BG_CARD, highlightbackground=Theme.BORDER, highlightthickness=1)
        self.card.place(relx=0.5, rely=0.5, anchor="center", width=340, height=380)
        
        # Title
        tk.Label(self.card, text="Welcome Back", font=("Segoe UI", 18, "bold"), bg=Theme.BG_CARD, fg=Theme.TEXT_PRIMARY).pack(pady=(30, 5))
        tk.Label(self.card, text="Please login to continue", font=("Segoe UI", 10), bg=Theme.BG_CARD, fg=Theme.TEXT_SECONDARY).pack(pady=(0, 20))
        
        # Username Frame
        usr_frame = tk.Frame(self.card, bg=Theme.BG_CARD)
        usr_frame.pack(fill=tk.X, padx=30, pady=10)
        tk.Label(usr_frame, text="Username", font=("Segoe UI", 9, "bold"), bg=Theme.BG_CARD, fg=Theme.TEXT_PRIMARY).pack(anchor="w")
        
        self.username_var = tk.StringVar()
        self.username_entry = tk.Entry(usr_frame, textvariable=self.username_var, font=("Segoe UI", 11), bg=Theme.BG_INPUT, fg=Theme.TEXT_PRIMARY, relief=tk.FLAT, insertbackground=Theme.TEXT_PRIMARY)
        self.username_entry.pack(fill=tk.X, pady=(5, 0), ipady=8)
        
        # Password Frame
        pwd_frame = tk.Frame(self.card, bg=Theme.BG_CARD)
        pwd_frame.pack(fill=tk.X, padx=30, pady=10)
        tk.Label(pwd_frame, text="Password", font=("Segoe UI", 9, "bold"), bg=Theme.BG_CARD, fg=Theme.TEXT_PRIMARY).pack(anchor="w")
        
        self.password_var = tk.StringVar()
        self.password_entry = tk.Entry(pwd_frame, textvariable=self.password_var, font=("Segoe UI", 11), show="*", bg=Theme.BG_INPUT, fg=Theme.TEXT_PRIMARY, relief=tk.FLAT, insertbackground=Theme.TEXT_PRIMARY)
        self.password_entry.pack(fill=tk.X, pady=(5, 0), ipady=8)
        
        # Status Label
        self.status_label = tk.Label(self.card, text="", font=("Segoe UI", 9), bg=Theme.BG_CARD, fg=Theme.ACCENT_DANGER)
        self.status_label.pack(pady=5)
        
        # Login Button
        self.login_btn = tk.Button(
            self.card, text="L O G I N", font=("Segoe UI", 10, "bold"), 
            bg=Theme.BTN_BASE, fg="white", activebackground=Theme.BTN_HOVER, activeforeground="white",
            relief=tk.FLAT, command=self.do_login, cursor="hand2"
        )
        self.login_btn.pack(fill=tk.X, padx=30, pady=15, ipady=10)
        
        # Bind hover events for button
        self.login_btn.bind("<Enter>", lambda e: self.login_btn.configure(bg=Theme.BTN_HOVER))
        self.login_btn.bind("<Leave>", lambda e: self.login_btn.configure(bg=Theme.BTN_BASE))

        # Bind enter key
        self.root.bind('<Return>', lambda e: self.do_login())
        
    def center_window(self, width, height):
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        x = (screen_width // 2) - (width // 2)
        y = (screen_height // 2) - (height // 2)
        self.root.geometry(f"{width}x{height}+{x}+{y}")

    def set_status(self, text, color):
        self.status_label.configure(text=text, fg=color)
        self.root.update()

    def save_session(self, email):
        try:
            with open(SESSION_FILE, 'w') as f:
                json.dump({"timestamp": time.time(), "email": email}, f)
        except Exception as e:
            print(f"Error saving session: {e}")

    def do_login(self):
        username = self.username_var.get().strip()
        password = self.password_var.get().strip()
        
        if not username or not password:
            self.set_status("Please enter both username and password.", Theme.ACCENT_DANGER)
            return
            
        self.set_status("Authenticating...", Theme.TEXT_SECONDARY)
        self.login_btn.configure(state=tk.DISABLED, text="A U T H E N T I C A T I N G . . .")
        
        def authenticate():
            try:
                url = "https://crm.vegacalibrations.com/api/login_user/login"
                payload = {
                    "username": username,
                    "password": password
                }
                
                response = requests.post(url, json=payload, timeout=10)
                
                # Assume status code 200 means success
                if response.status_code == 200:
                    try:
                        data = response.json()
                        # If the API returns a specific status in the JSON, you could check it here.
                    except ValueError:
                        pass
                    
                    self.set_status("", Theme.ACCENT_SUCCESS)
                    self.save_session(username)
                    
                    # Show toast on the main thread
                    self.root.after(0, lambda: self.toast.show("Successfully Login", "success", 1500))
                    
                    # Delay launching main app slightly so the user can read the toast
                    self.root.after(1500, self.launch_main_app)
                else:
                    self.set_status(f"Login failed. Check credentials.", Theme.ACCENT_DANGER)
                    self.login_btn.configure(state=tk.NORMAL, text="L O G I N")
                    
            except requests.exceptions.RequestException as e:
                self.set_status("Connection error. Check your internet.", Theme.ACCENT_DANGER)
                self.login_btn.configure(state=tk.NORMAL, text="L O G I N")

        threading.Thread(target=authenticate, daemon=True).start()

    def launch_main_app(self):
        for widget in self.root.winfo_children():
            widget.destroy()
        launch_config_tool(self.root)

def launch_config_tool(existing_root=None):
    try:
        import config_tool
        if existing_root:
            app = config_tool.TempU03ConfigTool(existing_root)
        else:
            main_root = tk.Tk()
            app = config_tool.TempU03ConfigTool(main_root)
            main_root.mainloop()
    except Exception as e:
        err_root = existing_root if existing_root else tk.Tk()
        err_root.withdraw()
        messagebox.showerror("Error", f"Failed to launch main application:\n{e}")
        sys.exit(1)

def is_session_valid():
    if not os.path.exists(SESSION_FILE):
        return False
    try:
        with open(SESSION_FILE, 'r') as f:
            data = json.load(f)
        last_login = data.get('timestamp', 0)
        hours_elapsed = (time.time() - last_login) / 3600
        if hours_elapsed < SESSION_EXPIRY_HOURS:
            return True
    except Exception:
        pass
    return False

def get_logged_in_email():
    try:
        with open(SESSION_FILE, 'r') as f:
            data = json.load(f)
        return data.get('email', '')
    except Exception:
        return ''

if __name__ == "__main__":
    try:
        from ctypes import windll
        windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass

    try:
        import requests
    except ImportError:
        root = tk.Tk()
        root.withdraw()
        messagebox.showerror("Dependency Error", "The 'requests' library is not installed.\nPlease run 'pip install requests'.")
        sys.exit(1)
        
    if is_session_valid():
        # Session is valid, jump straight to the software
        launch_config_tool()
    else:
        root = tk.Tk()
        app = LoginWindow(root)
        root.mainloop()
