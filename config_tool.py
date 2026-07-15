#!/usr/bin/env python3
"""
PRITHVI Configuration Tool (SAW.P.FL.26.0.1)- Premium UI Edition
A professional serial-based configuration and data retrieval tool.

Features:
- Completely Redesigned Sidebar Navigation UI
- Modern light/dark theme with elegant spacing
- Custom purple buttons preserved as requested
- Real-time connection monitoring with animated status
- Responsive Card-based layout
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog, scrolledtext
import struct
import json
import time
import threading
import os
import sys
import io
import math
# import subprocess
from datetime import datetime, timezone, timedelta

# Try to import serial, handle gracefully if not available
try:
    import serial
    import serial.tools.list_ports
    SERIAL_AVAILABLE = True
except ImportError:
    SERIAL_AVAILABLE = False
    print("WARNING: pyserial not installed. Serial functionality will be simulated.")

# Import our dedicated PDF engine
try:
    from pdf_engine import PDFReportGenerator, REPORT_AVAILABLE, IST
except ImportError:
    REPORT_AVAILABLE = False
    IST = timezone(timedelta(hours=5, minutes=30))
    PDFReportGenerator = None

# ============================================================
# Modern Premium Theme Constants
# ============================================================
class Theme:
    """Modern premium theme color palette"""
    is_dark = False

    # Default (Light) — soft indigo-tinted neutrals for a more premium feel
    BG_ROOT = "#EEF1F7"
    BG_SIDEBAR = "#FFFFFF"
    BG_CARD = "#FFFFFF"
    BG_INPUT = "#FFFFFF"
    BG_HOVER = "#F3F4FA"

    TEXT_PRIMARY = "#191B24"
    TEXT_SECONDARY = "#5B6172"
    TEXT_MUTED = "#9AA0B4"

    BORDER = "#E4E7F1"

    # Shadow tones used for the fake drop-shadow effect on cards
    SHADOW = "#D7DAE8"
    SHADOW_DARK = "#000000"

    # Custom Button Colors (Kept as requested)
    BTN_BASE = "#6e2ab7"
    BTN_HOVER = "#8b3ce0"

    ACCENT_SUCCESS = "#6e2ab7"
    ACCENT_WARNING = "#6e2ab7"
    ACCENT_DANGER = "#6e2ab7"
    ACCENT_INFO = "#6e2ab7"

    DARK_PALETTE = {
        "BG_ROOT": "#0F1117", "BG_SIDEBAR": "#000000", "BG_CARD": "#171922",
        "BG_INPUT": "#171922", "BG_HOVER": "#1B1E29",
        "TEXT_PRIMARY": "#FFFFFF", "TEXT_SECONDARY": "#A6ACC1", "TEXT_MUTED": "#6C7288",
        "BORDER": "#2C3142",
        "SHADOW": "#000000", "SHADOW_DARK": "#000000",
        "BTN_BASE": "#a35ceb", "BTN_HOVER": "#8b3ce0",
        "ACCENT_SUCCESS": "#a35ceb", "ACCENT_WARNING": "#a35ceb", "ACCENT_DANGER": "#a35ceb", "ACCENT_INFO": "#a35ceb"
    }

    LIGHT_PALETTE = {
        "BG_ROOT": "#EEF1F7", "BG_SIDEBAR": "#FFFFFF", "BG_CARD": "#FFFFFF",
        "BG_INPUT": "#FFFFFF", "BG_HOVER": "#F3F4FA",
        "TEXT_PRIMARY": "#191B24", "TEXT_SECONDARY": "#5B6172", "TEXT_MUTED": "#9AA0B4",
        "BORDER": "#E4E7F1",
        "SHADOW": "#D7DAE8", "SHADOW_DARK": "#000000",
        "BTN_BASE": "#6e2ab7", "BTN_HOVER": "#8b3ce0",
        "ACCENT_SUCCESS": "#6e2ab7", "ACCENT_WARNING": "#6e2ab7", "ACCENT_DANGER": "#6e2ab7", "ACCENT_INFO": "#6e2ab7"
    }

    @classmethod
    def get_color_mapping(cls):
        old_palette = cls.DARK_PALETTE if cls.is_dark else cls.LIGHT_PALETTE
        new_palette = cls.LIGHT_PALETTE if cls.is_dark else cls.DARK_PALETTE
        mapping = {}
        for key, val in old_palette.items():
            mapping[val] = new_palette[key]
            mapping[val.lower()] = new_palette[key]
        return mapping

    @classmethod
    def toggle(cls):
        cls.is_dark = not cls.is_dark
        palette = cls.DARK_PALETTE if cls.is_dark else cls.LIGHT_PALETTE
        for key, value in palette.items():
            setattr(cls, key, value)

# ============================================================
# Protocol Constants
# ============================================================
CONFIG_MAGIC    = 0x5445
CONFIG_VER      = 3
CONFIG_SIZE     = 48     
CONFIG_DATA_SIZE = 40    
RECORD_SIZE     = 12
MARKER_END      = 0xFFFFFFFF
BAUD_RATE       = 115200
READ_TIMEOUT    = 5.0
CONFIG_FMT = "<HHIIffffBBBBI4s"

# ============================================================
# Custom Widgets
# ============================================================
class CardFrame(tk.Frame):
    """A card with a soft drop-shadow for a sense of elevation.

    Implementation note: tkinter has no native shadow/alpha support, so the
    shadow is faked with a shell frame (tinted with a soft shadow color)
    that the real card frame sits inside, offset slightly toward the
    bottom-right via padding. This is done with plain pack geometry so it
    never fights with the parent's grid/pack sizing like place() can.
    """
    def __init__(self, parent, title=None, elevate=True, **kwargs):
        bg = kwargs.pop('bg', Theme.BG_CARD)
        try:
            parent_bg = parent.cget("bg")
        except Exception:
            parent_bg = Theme.BG_ROOT

        # Outer shell: tinted with the shadow color, real card packed on top
        # offset toward the top-left, leaving a visible shadow sliver at the
        # bottom and right edges.
        self._shell = tk.Frame(parent, bg=parent_bg)
        self._shadow_frame = None
        if elevate:
            self._shadow_frame = tk.Frame(self._shell, bg=Theme.SHADOW)
            self._shadow_frame.pack(fill=tk.BOTH, expand=True)

        super().__init__(self._shadow_frame if elevate else self._shell, bg=bg, **kwargs)
        if elevate:
            self.pack(fill=tk.BOTH, expand=True, padx=(0, 3), pady=(0, 3))
        else:
            self.pack(fill=tk.BOTH, expand=True)
        self.configure(highlightbackground=Theme.BORDER, highlightthickness=1)

        # Proxy geometry management calls (pack/grid) to the outer shell so
        # callers can treat CardFrame exactly like a normal widget.
        self.pack_shell = self._shell.pack
        self.grid_shell = self._shell.grid
        self._orig_pack = self.pack
        self._orig_grid = self.grid
        self.pack = self._shell.pack
        self.grid = self._shell.grid

        if title:
            self.title_label = tk.Label(
                self, text=title,
                bg=bg, fg=Theme.TEXT_PRIMARY,
                font=("Segoe UI", 12, "bold"),
                anchor="w", padx=20, pady=12
            )
            self.title_label.pack(fill=tk.X)
            sep = tk.Frame(self, bg=Theme.BORDER, height=1)
            sep.pack(fill=tk.X)

    def update_shadow_theme(self):
        """Refresh shell/shadow colors after a light/dark theme toggle."""
        try:
            self._shell.configure(bg=self._shell.master.cget("bg"))
        except Exception:
            pass
        if self._shadow_frame is not None:
            self._shadow_frame.configure(bg=Theme.SHADOW)

def _hex_to_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def _rgb_to_hex(rgb):
    return "#%02x%02x%02x" % tuple(max(0, min(255, int(round(c)))) for c in rgb)


def _lerp_color(c1, c2, t):
    r1, g1, b1 = _hex_to_rgb(c1)
    r2, g2, b2 = _hex_to_rgb(c2)
    return _rgb_to_hex((r1 + (r2 - r1) * t, g1 + (g2 - g1) * t, b1 + (b2 - b1) * t))


class ModernButton(tk.Button):
    """Button keeping exactly the colors requested, with a smooth animated
    color transition on hover instead of an instant snap."""

    ANIM_STEPS = 8
    ANIM_MS = 12

    def __init__(self, parent, text, command=None, variant="primary", **kwargs):
        self.variant = variant
        padx = kwargs.pop('padx', 20)
        pady = kwargs.pop('pady', 10)
        super().__init__(
            parent, text=text, command=command,
            font=("Segoe UI", 10, "bold"),
            relief=tk.FLAT, borderwidth=0,
            padx=padx, pady=pady, cursor="hand2",
            **kwargs
        )
        self._anim_job = None
        self.update_theme()
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)

    def update_theme(self):
        # As requested, strictly keep the button colors
        base_color = Theme.BTN_BASE
        hover_color = Theme.BTN_HOVER

        self.bg_colors = {
            "primary": (base_color, hover_color),
            "success": (base_color, hover_color),
            "danger": (base_color, hover_color),
            "warning": (base_color, hover_color),
            "secondary": (Theme.BG_INPUT, Theme.BORDER),
            "nav_active": (base_color, hover_color),
            "nav_inactive": (Theme.BG_SIDEBAR, Theme.BG_HOVER)
        }
        
        bg, hover_bg = self.bg_colors.get(self.variant, (base_color, hover_color))
        fg = "white" if self.variant not in ["secondary", "nav_inactive"] else Theme.TEXT_PRIMARY

        self.config(bg=bg, fg=fg, activebackground=hover_bg, activeforeground=fg)

    def _animate_to(self, target_hex):
        if self._anim_job is not None:
            try:
                self.after_cancel(self._anim_job)
            except Exception:
                pass
            self._anim_job = None
        try:
            start_hex = self.cget("bg")
            # cget may return a non-hex system color name on some platforms;
            # fall back to an instant switch if that happens.
            _hex_to_rgb(start_hex)
        except Exception:
            self.config(bg=target_hex)
            return

        steps = self.ANIM_STEPS

        def step(i=0):
            if i > steps:
                self.config(bg=target_hex)
                self._anim_job = None
                return
            t = i / steps
            try:
                self.config(bg=_lerp_color(start_hex, target_hex, t))
            except tk.TclError:
                return
            self._anim_job = self.after(self.ANIM_MS, lambda: step(i + 1))

        step(0)

    def _on_enter(self, e):
        _, hover_bg = self.bg_colors.get(self.variant, (Theme.BTN_BASE, Theme.BTN_HOVER))
        self._animate_to(hover_bg)

    def _on_leave(self, e):
        bg, _ = self.bg_colors.get(self.variant, (Theme.BTN_BASE, Theme.BTN_HOVER))
        self._animate_to(bg)

class StatusIndicator(tk.Canvas):
    """A status dot with a soft pulsing glow — steady when disconnected,
    animated (breathing) while connecting or connected, for a more alive,
    "live monitoring" feel."""

    def __init__(self, parent, size=14, **kwargs):
        size = max(size, 22)  # extra room for the glow halo
        super().__init__(parent, width=size, height=size,
                         bg=Theme.BG_ROOT, highlightthickness=0, **kwargs)
        self.size = size
        self.status = "disconnected"
        self._pulse_phase = 0.0
        self._pulse_job = None
        self._draw()
        self._animate_pulse()

    def set_status(self, status):
        self.status = status
        self._draw()

    def update_theme(self):
        self.config(bg=Theme.BG_ROOT)
        self._draw()

    def _get_color(self):
        colors = {
            "disconnected": Theme.TEXT_MUTED,
            "connecting": Theme.ACCENT_WARNING,
            "connected": Theme.ACCENT_SUCCESS,
            "error": Theme.ACCENT_DANGER
        }
        return colors.get(self.status, Theme.TEXT_MUTED)

    def _animate_pulse(self):
        if self.status in ("connecting", "connected"):
            self._pulse_phase = (self._pulse_phase + 0.12) % (2 * math.pi)
        try:
            self._draw()
        except tk.TclError:
            return
        self._pulse_job = self.after(60, self._animate_pulse)

    def _draw(self):
        self.delete("all")
        color = self._get_color()
        cx, cy = self.size / 2, self.size / 2
        core_r = self.size / 2 - 6

        if self.status in ("connecting", "connected"):
            pulse = (math.sin(self._pulse_phase) + 1) / 2  # 0..1
            glow_r = core_r + 3 + pulse * 4
            try:
                self.create_oval(cx - glow_r, cy - glow_r, cx + glow_r, cy + glow_r,
                                  fill="", outline=color, width=1)
            except tk.TclError:
                pass

        self.create_oval(cx - core_r, cy - core_r, cx + core_r, cy + core_r,
                          fill=color, outline="")

class ToastNotification:
    def __init__(self, parent):
        self.parent = parent

    def show(self, message, type_="info", duration=3000):
        toast = tk.Toplevel(self.parent)
        toast.overrideredirect(True)
        toast.attributes('-topmost', True)
        try:
            toast.attributes('-alpha', 0.0)
        except tk.TclError:
            pass

        colors = {
            "info": (Theme.BG_CARD, Theme.ACCENT_INFO, "ℹ"),
            "success": (Theme.BG_CARD, Theme.ACCENT_SUCCESS, "✓"),
            "warning": (Theme.BG_CARD, Theme.ACCENT_WARNING, "⚠"),
            "error": (Theme.BG_CARD, Theme.ACCENT_DANGER, "✕")
        }

        bg, accent, icon = colors.get(type_, colors["info"])

        outer = tk.Frame(toast, bg=accent)
        outer.pack(fill=tk.BOTH, expand=True)

        frame = tk.Frame(outer, bg=bg, padx=18, pady=12)
        frame.pack(fill=tk.BOTH, expand=True, padx=(3, 0))

        icon_label = tk.Label(frame, text=icon, bg=bg, fg=accent, font=("Segoe UI", 12, "bold"))
        icon_label.pack(side=tk.LEFT, padx=(0, 10))

        label = tk.Label(frame, text=message, bg=bg, fg=Theme.TEXT_PRIMARY,
                         font=("Segoe UI", 10, "bold"), wraplength=300, justify="left")
        label.pack(side=tk.LEFT)

        toast.update_idletasks()
        final_x = self.parent.winfo_x() + (self.parent.winfo_width() // 2) - (toast.winfo_width() // 2)
        final_y = self.parent.winfo_y() + self.parent.winfo_height() - toast.winfo_height() - 40
        start_y = final_y + 24
        toast.geometry(f"+{final_x}+{start_y}")

        steps = 10

        def slide_in(i=0):
            try:
                if i > steps:
                    toast.geometry(f"+{final_x}+{final_y}")
                    try:
                        toast.attributes('-alpha', 1.0)
                    except tk.TclError:
                        pass
                    toast.after(duration, lambda: slide_out())
                    return
                t = i / steps
                # ease-out
                eased = 1 - (1 - t) ** 3
                y = int(start_y + (final_y - start_y) * eased)
                toast.geometry(f"+{final_x}+{y}")
                try:
                    toast.attributes('-alpha', eased)
                except tk.TclError:
                    pass
                toast.after(14, lambda: slide_in(i + 1))
            except tk.TclError:
                return

        def slide_out(i=0):
            try:
                if i > steps:
                    toast.destroy()
                    return
                t = i / steps
                eased = t ** 2
                y = int(final_y + (start_y - final_y) * eased)
                toast.geometry(f"+{final_x}+{y}")
                try:
                    toast.attributes('-alpha', 1.0 - eased)
                except tk.TclError:
                    pass
                toast.after(14, lambda: slide_out(i + 1))
            except tk.TclError:
                return

        slide_in()

class ToolTip:
    def __init__(self, widget, text):
        self.widget = widget
        self.text = text
        self.tooltip = None
        self.widget.bind("<Enter>", self.enter, add="+")
        self.widget.bind("<Leave>", self.leave, add="+")

    def enter(self, event=None):
        x = self.widget.winfo_rootx() + 25
        y = self.widget.winfo_rooty() + 25
        
        self.tooltip = tk.Toplevel(self.widget)
        self.tooltip.wm_overrideredirect(True)
        self.tooltip.wm_geometry(f"+{x}+{y}")
        
        label = tk.Label(self.tooltip, text=self.text, justify='left',
                         background=Theme.BG_CARD, foreground=Theme.TEXT_PRIMARY,
                         relief='solid', borderwidth=1,
                         font=("Segoe UI", 9, "normal"))
        label.pack(ipadx=4, ipady=2)

    def leave(self, event=None):
        if self.tooltip:
            self.tooltip.destroy()
            self.tooltip = None

class RoundedButton(tk.Canvas):
    """A rounded pill/circle button with a soft drop-shadow and a smooth
    animated hover-color transition."""

    def __init__(self, parent, text, command=None, radius=20, bg_color=Theme.BTN_BASE, hover_color=Theme.BTN_HOVER, text_color="white", **kwargs):
        super().__init__(parent, highlightthickness=0, bg=Theme.BG_ROOT, **kwargs)
        self.command = command
        self.radius = radius
        self.bg_color = bg_color
        self.hover_color = hover_color
        self.text_color = text_color
        self.text = text
        self._current_fill = bg_color
        self._anim_job = None

        self.bind("<Configure>", self._draw)
        self.bind("<Button-1>", self._on_click)
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        
        self.shadow_id = None
        self.rect_id = None
        self.text_id = None

    def _draw(self, event=None):
        self.delete("all")
        w = self.winfo_width()
        h = self.winfo_height()
        if w < 10 or h < 10:
            return
        
        r = min(self.radius, w//2, h//2)

        # Soft shadow: a slightly larger, offset rounded rect drawn first
        self.shadow_id = self._create_rounded_rect(2, 3, w - 1, h + 1, r, fill=Theme.SHADOW, outline="")

        self.rect_id = self._create_rounded_rect(0, 0, w-3, h-3, r, fill=self._current_fill, outline="")
        self.text_id = self.create_text((w - 3) / 2, ((h - 3) / 2) - 2, text=self.text, fill=self.text_color, font=("Segoe UI Emoji", 14), anchor="center")
        
        self.tag_bind(self.rect_id, "<Enter>", self._on_enter, add="+")
        self.tag_bind(self.text_id, "<Enter>", self._on_enter, add="+")
        self.tag_bind(self.rect_id, "<Leave>", self._on_leave, add="+")
        self.tag_bind(self.text_id, "<Leave>", self._on_leave, add="+")

    def _create_rounded_rect(self, x1, y1, x2, y2, r, **kwargs):
        points = (x1+r, y1, x1+r, y1, x2-r, y1, x2-r, y1, x2, y1, x2, y1+r, x2, y1+r, x2, y2-r, x2, y2-r, x2, y2, x2-r, y2, x2-r, y2, x1+r, y2, x1+r, y2, x1, y2, x1, y2-r, x1, y2-r, x1, y1+r, x1, y1+r, x1, y1)
        return self.create_polygon(points, **kwargs, smooth=True)

    def _animate_to(self, target_hex):
        if self._anim_job is not None:
            try:
                self.after_cancel(self._anim_job)
            except Exception:
                pass
            self._anim_job = None
        start_hex = self._current_fill
        steps = 8

        def step(i=0):
            if not self.rect_id:
                return
            if i > steps:
                self._current_fill = target_hex
                try:
                    self.itemconfig(self.rect_id, fill=target_hex)
                except tk.TclError:
                    pass
                self._anim_job = None
                return
            t = i / steps
            color = _lerp_color(start_hex, target_hex, t)
            self._current_fill = color
            try:
                self.itemconfig(self.rect_id, fill=color)
            except tk.TclError:
                return
            self._anim_job = self.after(12, lambda: step(i + 1))

        step(0)

    def _on_enter(self, e):
        self._animate_to(self.hover_color)

    def _on_leave(self, e):
        self._animate_to(self.bg_color)
            
    def _on_click(self, e):
        if self.command:
            self.command()

class ModernEntry(tk.Entry):
    def __init__(self, parent, **kwargs):
        super().__init__(
            parent,
            bg=Theme.BG_INPUT, fg=Theme.TEXT_PRIMARY,
            insertbackground=Theme.TEXT_PRIMARY,
            relief=tk.FLAT, borderwidth=10,
            font=("Segoe UI", 10),
            highlightbackground=Theme.BORDER,
            highlightcolor=Theme.BTN_BASE,
            highlightthickness=1,
            **kwargs
        )

class ModernCombobox(ttk.Combobox):
    def __init__(self, parent, **kwargs):
        super().__init__(parent, **kwargs)
        self.configure(font=("Segoe UI", 10), state="readonly")

# ============================================================
# Main Application
# ============================================================
class TempU03ConfigTool:
    def __init__(self, root):
        self.root = root
        self.root.title("PRITHVI Configuration Tool (SAW.P.FL.26.0.1)- Premium Edition")
        self.root.geometry("1280x800")
        self.root.minsize(1100, 700)
        self.root.configure(bg=Theme.BG_ROOT)

        self._configure_styles()

        self.serial_port = None
        self.connected = False
        self.read_thread = None
        self.stop_read = False
        self.port_name = ""
        self.downloaded_records = []
        
        self.nav_buttons = {}
        self.pages = {}

        self.toast = ToastNotification(root)

        self._build_ui()
        self._refresh_ports()
        self._bind_shortcuts()

        # Start at Config
        self._show_page("config")

    def _configure_styles(self):
        style = ttk.Style()
        style.theme_use("clam")

        try:
            # Borrow the radiobutton (circle) indicator from the clam theme so Checkbuttons look like circles
            style.layout('Modal.TCheckbutton', [
                ('Checkbutton.padding', {'sticky': 'nswe', 'children': [
                    ('Radiobutton.indicator', {'side': 'left', 'sticky': ''}),
                    ('Checkbutton.focus', {'side': 'left', 'sticky': 'w', 'children': [
                        ('Checkbutton.label', {'sticky': 'nswe'})
                    ]})
                ]})
            ])
        except Exception as e:
            print("Style error:", e)

        style.configure("Modern.Treeview",
                        background=Theme.BG_CARD,
                        foreground=Theme.TEXT_PRIMARY,
                        fieldbackground=Theme.BG_CARD,
                        font=("Segoe UI", 10),
                        rowheight=35,
                        borderwidth=0)
        style.configure("Modern.Treeview.Heading",
                        background=Theme.BG_INPUT,
                        foreground=Theme.TEXT_SECONDARY,
                        font=("Segoe UI", 10, "bold"),
                        borderwidth=0,
                        padding=5)
        style.map("Modern.Treeview",
                  background=[("selected", Theme.BTN_BASE)],
                  foreground=[("selected", "white")])

        style.configure("Modern.Vertical.TScrollbar",
                        background=Theme.BG_INPUT,
                        troughcolor=Theme.BG_ROOT,
                        borderwidth=0,
                        arrowcolor=Theme.TEXT_SECONDARY)

    def _build_ui(self):
        # MAIN LAYOUT: Sidebar (Left) + Content (Right)
        self.sidebar_frame = tk.Frame(self.root, bg=Theme.BG_SIDEBAR, width=250)
        self.sidebar_frame.pack(side=tk.LEFT, fill=tk.Y)
        self.sidebar_frame.pack_propagate(False)

        # Subtle border line between sidebar and content
        separator = tk.Frame(self.root, bg=Theme.BORDER, width=1)
        separator.pack(side=tk.LEFT, fill=tk.Y)

        self.content_frame = tk.Frame(self.root, bg=Theme.BG_ROOT)
        self.content_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self._build_sidebar()
        
        # Header inside content area
        self._build_header()

        # Container for all pages
        self.pages_frame = tk.Frame(self.content_frame, bg=Theme.BG_ROOT)
        self.pages_frame.pack(fill=tk.BOTH, expand=True, padx=25, pady=25)
        self.pages_frame.grid_rowconfigure(0, weight=1)
        self.pages_frame.grid_columnconfigure(0, weight=1)

        self._build_pages()
        self._build_footer()

    def _build_sidebar(self):
        # Logo Area
        logo_frame = tk.Frame(self.sidebar_frame, bg=Theme.BG_SIDEBAR)
        logo_frame.pack(fill=tk.X, pady=(0, 0), padx=20)
        
        self.logo_label = tk.Label(logo_frame, bg=Theme.BG_SIDEBAR)
        self.logo_label.pack(anchor="w", pady=(0, 0))
        self._update_logo()
        
        # Navigation Links
        nav_items = [
            ("data", "📁 Reports"),
            ("config", "⚙️  Configuration"),
            # ("monitor", "🖥️  Serial Monitor"),
            # ("info", "ℹ️  Device Info")
        ]

        # Use place to align perfectly with the Sensor Parameter card which starts at y=95 (header=70 + pady=25)
        nav_container = tk.Frame(self.sidebar_frame, bg=Theme.BG_SIDEBAR)
        nav_container.place(y=95, relwidth=1.0)

        for page_id, title in nav_items:
            btn = ModernButton(nav_container, text=title, variant="nav_inactive", 
                               anchor="w", padx=20, pady=13,
                               command=lambda p=page_id: self._show_page(p))
            btn.pack(fill=tk.X, padx=15, pady=6)
            self.nav_buttons[page_id] = btn
            
        # Theme Toggle at bottom of sidebar
        theme_frame = tk.Frame(self.sidebar_frame, bg=Theme.BG_SIDEBAR)
        theme_frame.pack(side=tk.BOTTOM, fill=tk.X, pady=20, padx=15)
        
        self.theme_btn = ModernButton(theme_frame, text="🌙 Switch to Dark Mode", command=self._toggle_theme,
                                      variant="secondary", pady=12)
        self.theme_btn.pack(fill=tk.X)

    def _build_header(self):
        header = tk.Frame(self.content_frame, bg=Theme.BG_ROOT, height=70)
        header.pack(fill=tk.X, side=tk.TOP)
        
        # Bottom border for header
        tk.Frame(header, bg=Theme.BORDER, height=1).pack(side=tk.BOTTOM, fill=tk.X, padx=25)

        conn_frame = tk.Frame(header, bg=Theme.BG_ROOT)
        conn_frame.pack(side=tk.LEFT, padx=25, pady=15)

        self.status_indicator = StatusIndicator(conn_frame, size=14)
        self.status_indicator.pack(side=tk.LEFT, padx=(0, 8))

        self.status_text = tk.Label(conn_frame, text="Disconnected", bg=Theme.BG_ROOT,
                                    fg=Theme.TEXT_MUTED, font=("Segoe UI", 11, "bold"))
        self.status_text.pack(side=tk.LEFT, padx=(0, 25))

        self.auto_connect_var = tk.BooleanVar(value=True)
        tk.Checkbutton(conn_frame, text="Auto-Connect", variable=self.auto_connect_var,
                       bg=Theme.BG_ROOT, fg=Theme.TEXT_SECONDARY,
                       selectcolor=Theme.BG_INPUT, activebackground=Theme.BG_ROOT,
                       activeforeground=Theme.TEXT_PRIMARY,
                       font=("Segoe UI", 9), cursor="hand2").pack(side=tk.LEFT, padx=(0, 15))

        tk.Label(conn_frame, text="Device:", bg=Theme.BG_ROOT,
                 fg=Theme.TEXT_SECONDARY, font=("Segoe UI", 10)).pack(side=tk.LEFT, padx=(0, 8))

        self.device_combo = ModernCombobox(conn_frame, width=15)
        self.device_combo["values"] = ["Select Device", "Nakshatra", "Rajmudra", "Rajmudra Pro", "Druv", "Veer"]
        self.device_combo.set("Select Device")
        self.device_combo.pack(side=tk.LEFT, padx=(0, 8))

        def on_device_select(event=None):
            device = self.device_combo.get()
            if hasattr(self, 'data_tree'):
                if device in ("Rajmudra Pro", "Druv"):
                    if device == "Druv":
                        cols = ("#", "Timestamp", "Chnl 1 (°C)", "Chnl 2 (°C)", "Chnl 3 (°C)", "Chnl 4 (°C)")
                    else:
                        cols = ("#", "Timestamp", "Chnl 1 (°C)", "Chnl 2 (°C)", "Chnl 3 (°C)", "Chnl 4 (%)")
                    self.data_tree.configure(columns=cols)
                    for col, heading, width in zip(cols, cols, [60, 200, 100, 100, 100, 100]):
                        self.data_tree.heading(col, text=heading)
                        self.data_tree.column(col, width=width, anchor=tk.CENTER if col != "Timestamp" else tk.W)
                elif device == "Veer":
                    cols = ("#", "Timestamp") + tuple(f"Chnl {i} (°C)" for i in range(1, 11))
                    self.data_tree.configure(columns=cols)
                    widths = [60, 200] + [80]*10
                    for col, width in zip(cols, widths):
                        self.data_tree.heading(col, text=col)
                        self.data_tree.column(col, width=width, anchor=tk.CENTER if col != "Timestamp" else tk.W)
                else:
                    cols = ("#", "Timestamp", "Temp (°C)", "Humidity (%)")
                    self.data_tree.configure(columns=cols)
                    for col, width in zip(cols, [80, 300, 150, 150]):
                        self.data_tree.column(col, width=width, anchor=tk.CENTER if col != "Timestamp" else tk.W)
                    if device == "Rajmudra":
                        self.data_tree.heading("#", text="#")
                        self.data_tree.heading("Timestamp", text="Timestamp")
                        self.data_tree.heading("Temp (°C)", text="T1 (°C)")
                        self.data_tree.heading("Humidity (%)", text="T2 (°C)")
                    else:
                        for col in cols:
                            self.data_tree.heading(col, text=col)
        self.device_combo.bind("<<ComboboxSelected>>", on_device_select)

        tk.Label(conn_frame, text="Port:", bg=Theme.BG_ROOT,
                 fg=Theme.TEXT_SECONDARY, font=("Segoe UI", 10)).pack(side=tk.LEFT, padx=(0, 8))

        self.port_combo = ModernCombobox(conn_frame, width=15)
        self.port_combo.pack(side=tk.LEFT, padx=(0, 8))
        
        def on_port_select(event):
            if self.auto_connect_var.get() and not self.connected:
                self.root.after(100, self._connect)
        self.port_combo.bind("<<ComboboxSelected>>", on_port_select)
        
        ModernButton(conn_frame, text="⟳", command=self._refresh_ports,
                    variant="secondary", width=3, padx=10).pack(side=tk.LEFT, padx=(0, 8))

        self.connect_btn = ModernButton(conn_frame, text="Connect",
                                        command=self._toggle_connect, variant="primary", padx=20, width=12)
        self.connect_btn.pack(side=tk.LEFT)

    def _show_page(self, page_id):
        # Update button styles
        for pid, btn in self.nav_buttons.items():
            if pid == page_id:
                btn.variant = "nav_active"
            else:
                btn.variant = "nav_inactive"
            btn.update_theme()

        # Bring page to front
        self.pages[page_id].tkraise()

    def _build_pages(self):
        # Create all pages and stack them in the grid
        # self.pages["dashboard"] = tk.Frame(self.pages_frame, bg=Theme.BG_ROOT)
        self.pages["config"] = tk.Frame(self.pages_frame, bg=Theme.BG_ROOT)
        self.pages["data"] = tk.Frame(self.pages_frame, bg=Theme.BG_ROOT)
        self.pages["monitor"] = tk.Frame(self.pages_frame, bg=Theme.BG_ROOT)
        self.pages["info"] = tk.Frame(self.pages_frame, bg=Theme.BG_ROOT)

        for page in self.pages.values():
            page.grid(row=0, column=0, sticky="nsew")

        # self._build_dashboard_tab()
        self._build_config_tab()
        self._build_data_tab()
        self._build_monitor_tab()
        self._build_info_tab()

    def _build_footer(self):
        footer = tk.Frame(self.content_frame, bg=Theme.BG_ROOT, height=40)
        footer.pack(fill=tk.X, side=tk.BOTTOM)
        footer.pack_propagate(False)

        tk.Frame(footer, bg=Theme.BORDER, height=1).pack(side=tk.TOP, fill=tk.X, padx=25)

        self.footer_label = tk.Label(footer, text="Ready", bg=Theme.BG_ROOT,
                                     fg=Theme.TEXT_MUTED, font=("Segoe UI", 9))
        self.footer_label.pack(side=tk.LEFT, padx=25, pady=10)

        version_label = tk.Label(footer, text="Firmware v3 Compatible", bg=Theme.BG_ROOT,
                                 fg=Theme.TEXT_MUTED, font=("Segoe UI", 9))
        version_label.pack(side=tk.RIGHT, padx=25, pady=10)

    # ===================== TAB BUILDERS =====================

    def _build_dashboard_tab(self):
        """ Dashboard disabled as per user request. """
        self.stat_labels = {}
        self.activity_text = None
        pass

    def _build_config_tab(self):
        canvas = tk.Canvas(self.pages["config"], bg=Theme.BG_ROOT, highlightthickness=0)
        scrollbar = ttk.Scrollbar(self.pages["config"], orient="vertical", command=canvas.yview)
        scroll_frame = tk.Frame(canvas, bg=Theme.BG_ROOT)

        window_id = canvas.create_window((0, 0), window=scroll_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        def _on_frame_configure(event=None):
            canvas.configure(scrollregion=canvas.bbox("all"))

        def _on_canvas_configure(event):
            canvas.itemconfig(window_id, width=event.width)

        scroll_frame.bind("<Configure>", _on_frame_configure)
        canvas.bind("<Configure>", _on_canvas_configure)

        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        def _on_mousewheel(event):
            delta = -1 if event.num == 5 or event.delta < 0 else 1
            canvas.yview_scroll(-delta, "units")
        canvas.bind_all("<MouseWheel>", _on_mousewheel)
        canvas.bind_all("<Button-4>", _on_mousewheel)
        canvas.bind_all("<Button-5>", _on_mousewheel)

        top_row = tk.Frame(scroll_frame, bg=Theme.BG_ROOT)
        top_row.pack(fill=tk.X, pady=(0, 20))
        top_row.columnconfigure(0, weight=6, minsize=400)
        top_row.columnconfigure(1, weight=4, minsize=300)

        left_card = CardFrame(top_row, title="🌡️ Sensor Parameters")
        if left_card._shadow_frame:
            left_card._shadow_frame.configure(bg=Theme.SHADOW)
        left_card.configure(highlightbackground=Theme.BORDER, highlightcolor=Theme.BORDER, highlightthickness=1)
        left_card.grid(row=0, column=0, sticky="nsew", padx=(0, 15))

        right_card = CardFrame(top_row, title="🌐 WiFi Credentials")
        right_card.grid(row=0, column=1, sticky="nsew")

        form_frame = tk.Frame(left_card, bg=Theme.BG_CARD)
        form_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
        form_frame.columnconfigure(1, weight=1)

        def create_form_row(parent, row, label_text, var, unit=""):
            tk.Label(parent, text=label_text, bg=Theme.BG_CARD,
                    fg=Theme.TEXT_SECONDARY, font=("Segoe UI", 10),
                    anchor="w").grid(row=row, column=0, sticky="w", pady=10)

            entry = ModernEntry(parent, textvariable=var, width=18)
            entry.grid(row=row, column=1, sticky="ew", padx=(15, 10))

            if unit:
                tk.Label(parent, text=unit, bg=Theme.BG_CARD,
                        fg=Theme.TEXT_MUTED, font=("Segoe UI", 10)).grid(row=row, column=2, sticky="w")

        self.interval_var = tk.StringVar(value="10")
        self.delay_var = tk.StringVar(value="0")
        self.t_low_var = tk.StringVar(value="2.0")
        self.t_high_var = tk.StringVar(value="8.0")
        self.h_low_var = tk.StringVar(value="40.0")
        self.h_high_var = tk.StringVar(value="80.0")
        self.wifi_interval_var = tk.StringVar(value="60")

        fields = [
            ("Log Interval", self.interval_var, "sec"),
            ("Delay", self.delay_var, "sec"),
            ("Temp Low Threshold", self.t_low_var, "°C"),
            ("Temp High Threshold", self.t_high_var, "°C"),
            ("Humidity Low Threshold", self.h_low_var, "%"),
            ("Humidity High Threshold", self.h_high_var, "%"),
            ("WiFi Report Interval", self.wifi_interval_var, "sec")
        ]

        for i, (label, var, unit) in enumerate(fields):
            create_form_row(form_frame, i, label, var, unit)

        bottom_frame = tk.Frame(left_card, bg=Theme.BG_CARD)
        bottom_frame.pack(fill=tk.X, padx=20, pady=(0, 20))

        checkbox_frame = tk.Frame(bottom_frame, bg=Theme.BG_CARD)
        checkbox_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.t_en_var = tk.BooleanVar(value=True)
        self.h_en_var = tk.BooleanVar(value=True)
        self.wifi_enable_var = tk.BooleanVar(value=True)
        self.auto_send_var = tk.BooleanVar(value=True)

        # for text, var in [
        #     ("Enable Temperature Alarm", self.t_en_var),
        #     ("Enable Humidity Alarm", self.h_en_var),
        #     ("Enable WiFi / MQTT", self.wifi_enable_var),
        #     ("Auto-send via MQTT", self.auto_send_var)
        # ]:
            # cb = tk.Checkbutton(checkbox_frame, text=text, variable=var,
            #                   bg=Theme.BG_CARD, fg=Theme.TEXT_SECONDARY,
            #                   selectcolor=Theme.BG_INPUT, activebackground=Theme.BG_CARD,
            #                   activeforeground=Theme.TEXT_PRIMARY,
            #                   font=("Segoe UI", 10), cursor="hand2")
            # cb.pack(anchor="w", pady=4)

        btn_frame = tk.Frame(bottom_frame, bg=Theme.BG_CARD)
        btn_frame.pack(side=tk.RIGHT, fill=tk.Y, padx=(10, 0))

        # ModernButton(btn_frame, text="📥 Read Config", command=self._read_config, variant="primary").pack(fill=tk.X, pady=(0, 10))
        ModernButton(btn_frame, text="📤 Update Config", command=self._write_config, variant="primary").pack(fill=tk.X)

        wifi_form = tk.Frame(right_card, bg=Theme.BG_CARD)
        wifi_form.pack(fill=tk.X, padx=20, pady=20)
        wifi_form.columnconfigure(1, weight=1)

        self.wifi_ssid_var = tk.StringVar()
        self.wifi_pass_var = tk.StringVar()

        tk.Label(wifi_form, text="SSID:", bg=Theme.BG_CARD, fg=Theme.TEXT_SECONDARY, font=("Segoe UI", 10)).grid(row=0, column=0, sticky="w")
        self.ssid_entry = ModernEntry(wifi_form, textvariable=self.wifi_ssid_var, show="•")
        self.ssid_entry.grid(row=0, column=1, sticky="ew", padx=(15, 0))
        
        self.show_ssid = False
        def toggle_ssid(e=None):
            self.show_ssid = not self.show_ssid
            self.ssid_entry.config(show="" if self.show_ssid else "\u2022")
            btn_ssid_show.config(text="\U0001f648" if self.show_ssid else "\U0001f441", fg=Theme.BTN_BASE if self.show_ssid else Theme.TEXT_SECONDARY)

        btn_ssid_show = tk.Label(wifi_form, text="\U0001f441", bg=Theme.BG_INPUT, fg=Theme.TEXT_SECONDARY, font=("Segoe UI Emoji", 11), cursor="hand2")
        btn_ssid_show.place(in_=self.ssid_entry, relx=1.0, rely=0.5, anchor="e", x=-8)
        btn_ssid_show.bind("<Button-1>", toggle_ssid)

        tk.Label(wifi_form, text="Password:", bg=Theme.BG_CARD, fg=Theme.TEXT_SECONDARY, font=("Segoe UI", 10)).grid(row=1, column=0, sticky="w", pady=15)
        self.pass_entry = ModernEntry(wifi_form, textvariable=self.wifi_pass_var, show="\u2022")
        self.pass_entry.grid(row=1, column=1, sticky="ew", padx=(15, 0))
        
        self.show_pass = False
        def toggle_pass(e=None):
            self.show_pass = not self.show_pass
            self.pass_entry.config(show="" if self.show_pass else "\u2022")
            btn_pass_show.config(text="\U0001f648" if self.show_pass else "\U0001f441", fg=Theme.BTN_BASE if self.show_pass else Theme.TEXT_SECONDARY)

        btn_pass_show = tk.Label(wifi_form, text="\U0001f441", bg=Theme.BG_INPUT, fg=Theme.TEXT_SECONDARY, font=("Segoe UI Emoji", 11), cursor="hand2")
        btn_pass_show.place(in_=self.pass_entry, relx=1.0, rely=0.5, anchor="e", x=-8)
        btn_pass_show.bind("<Button-1>", toggle_pass)

        wifi_btn_frame = tk.Frame(right_card, bg=Theme.BG_CARD)
        wifi_btn_frame.pack(fill=tk.X, padx=20, pady=(0, 20))
        
        # ModernButton(wifi_btn_frame, text="📥 Read WiFi", command=self._read_wifi, variant="primary").pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 5))
        ModernButton(wifi_btn_frame, text="📤 update WiFi", command=self._write_wifi, variant="primary").pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(5, 0))

        # Bottom row actions
        # bottom_actions = CardFrame(scroll_frame, title="💾 File Operations")
    def _build_data_tab(self):
        toolbar = tk.Frame(self.pages["data"], bg=Theme.BG_ROOT)
        toolbar.pack(fill=tk.X, pady=(0, 15))

        for text, cmd, variant, tooltip in [
            ("⬇️", self._download_data, "primary", "Import Data"),
            ("📑", self._generate_pdf_report, "primary", "Generate Report "),
            ("      🗑️ ", self._clear_data, "primary", "Clear Data")
        ]:
            btn = RoundedButton(toolbar, text=text, command=cmd, radius=20, width=40, height=40)
            btn.pack(side=tk.LEFT, padx=(0, 10))
            ToolTip(btn, tooltip)

        self.data_counter = tk.Label(toolbar, text="0 records", bg=Theme.BG_ROOT,
                                    fg=Theme.TEXT_MUTED, font=("Segoe UI", 12, "bold"))
        self.data_counter.pack(side=tk.RIGHT, padx=5)

        table_frame = tk.Frame(self.pages["data"], bg=Theme.BG_CARD,
                              highlightbackground=Theme.BORDER, highlightthickness=1)
        table_frame.pack(fill=tk.BOTH, expand=True)

        columns = ("#", "Timestamp", "Temp (°C)", "Humidity (%)")
        self.data_tree = ttk.Treeview(table_frame, columns=columns,
                                      show="headings", style="Modern.Treeview")

        for col, heading, width in zip(columns, ["#", "Timestamp", "Temp (°C)", "Humidity (%)"], [80, 300, 150, 150]):
            self.data_tree.heading(col, text=heading)
            self.data_tree.column(col, width=width, anchor=tk.CENTER if col != "Timestamp" else tk.W)

        vsb = ttk.Scrollbar(table_frame, orient="vertical", command=self.data_tree.yview, style="Modern.Vertical.TScrollbar")
        hsb = ttk.Scrollbar(table_frame, orient="horizontal", command=self.data_tree.xview)
        self.data_tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)

        hsb.pack(side=tk.BOTTOM, fill=tk.X)
        self.data_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=2, pady=2)
        vsb.pack(side=tk.RIGHT, fill=tk.Y)

    def _build_monitor_tab(self):
        ctrl_frame = tk.Frame(self.pages["monitor"], bg=Theme.BG_ROOT)
        ctrl_frame.pack(fill=tk.X, pady=(0, 15))

        ModernButton(ctrl_frame, text="🗑️ Clear Terminal", command=self._clear_monitor, variant="secondary").pack(side=tk.LEFT)

        self.auto_scroll_var = tk.BooleanVar(value=True)
        tk.Checkbutton(ctrl_frame, text="Auto-scroll", variable=self.auto_scroll_var,
                      bg=Theme.BG_ROOT, fg=Theme.TEXT_SECONDARY,
                      selectcolor=Theme.BG_INPUT, font=("Segoe UI", 10),
                      activebackground=Theme.BG_ROOT).pack(side=tk.LEFT, padx=15)

        monitor_frame = tk.Frame(self.pages["monitor"], bg=Theme.BG_CARD,
                                highlightbackground=Theme.BORDER, highlightthickness=1)
        monitor_frame.pack(fill=tk.BOTH, expand=True)

        self.monitor_text = scrolledtext.ScrolledText(
            monitor_frame, wrap=tk.WORD,
            bg=Theme.BG_CARD, fg=Theme.TEXT_SECONDARY,
            font=("Consolas", 11),
            relief=tk.FLAT, borderwidth=0,
            insertbackground=Theme.TEXT_PRIMARY,
            state=tk.DISABLED
        )
        self.monitor_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

    def _build_info_tab(self):
        report_card = CardFrame(self.pages["info"], title="📄 PDF Report Settings")
        report_card.pack(fill=tk.X, pady=(0, 20))

        report_form = tk.Frame(report_card, bg=Theme.BG_CARD)
        report_form.pack(fill=tk.X, padx=20, pady=20)

        def report_row(row, col, label_text, var, width=28):
            base_col = col * 3
            tk.Label(report_form, text=label_text, bg=Theme.BG_CARD, fg=Theme.TEXT_SECONDARY, font=("Segoe UI", 10), anchor="w").grid(row=row, column=base_col, sticky="w", padx=(0, 10), pady=8)
            ModernEntry(report_form, textvariable=var, width=width).grid(row=row, column=base_col + 1, sticky="w", padx=(0, 40), pady=8)

        self.report_title_var = tk.StringVar(value="")
        self.device_name_var = tk.StringVar(value="")
        self.make_var = tk.StringVar(value="PRITHVI")
        self.model_var = tk.StringVar(value="TempU-03")
        self.serial_var = tk.StringVar(value="")
        try:
            import login
            default_email = login.get_logged_in_email()
        except Exception:
            default_email = ""
        self.report_email_var = tk.StringVar(value=default_email)
        self.temp_resolution_var = tk.StringVar(value="0.1")
        self.temp_accuracy_var = tk.StringVar(value="0.5")
        self.hum_resolution_var = tk.StringVar(value="0.1")
        self.hum_accuracy_var = tk.StringVar(value="3.0")

        report_row(0, 0, "Report Title:", self.report_title_var)
        report_row(0, 1, "Device Name:", self.device_name_var)
        report_row(1, 0, "Make:", self.make_var)
        report_row(1, 1, "Model:", self.model_var)
        report_row(2, 0, "Serial No / ID:", self.serial_var)
        report_row(2, 1, "Generated By:", self.report_email_var)
        report_row(3, 0, "Temp Res (°C):", self.temp_resolution_var, width=12)
        report_row(3, 1, "Temp Acc (± °C):", self.temp_accuracy_var, width=12)
        report_row(4, 0, "Hum Res (%):", self.hum_resolution_var, width=12)
        report_row(4, 1, "Hum Acc (± %):", self.hum_accuracy_var, width=12)

        report_btn_frame = tk.Frame(report_card, bg=Theme.BG_CARD)
        report_btn_frame.pack(fill=tk.X, padx=20, pady=(0, 20))

        self.auto_report_var = tk.BooleanVar(value=False)
        tk.Checkbutton(report_btn_frame, text="Auto-generate PDF report after each download",
                      variable=self.auto_report_var, bg=Theme.BG_CARD, fg=Theme.TEXT_SECONDARY,
                      selectcolor=Theme.BG_INPUT, activebackground=Theme.BG_CARD,
                      activeforeground=Theme.TEXT_PRIMARY, font=("Segoe UI", 10), cursor="hand2").pack(side=tk.LEFT)

        ModernButton(report_btn_frame, text="📄 Generate Now", command=self._generate_pdf_report, variant="primary").pack(side=tk.RIGHT)

        if not REPORT_AVAILABLE:
            tk.Label(report_card,
                    text="⚠ reportlab / matplotlib not installed - PDF report generation disabled.\n"
                         "Install with: pip install reportlab matplotlib",
                    bg=Theme.BG_CARD, fg=Theme.ACCENT_WARNING, font=("Segoe UI", 9),
                    justify=tk.LEFT, anchor="w").pack(fill=tk.X, padx=20, pady=(0, 20))

        info_card = CardFrame(self.pages["info"], title="ℹ️ Protocol Information")
        info_card.pack(fill=tk.BOTH, expand=True)

        ModernButton(info_card, text="🆔 Get Device ID", command=self._get_device_id, variant="secondary").pack(anchor="w", padx=20, pady=(20, 0))

        self.info_text = scrolledtext.ScrolledText(
            info_card, wrap=tk.WORD,
            bg=Theme.BG_CARD, fg=Theme.TEXT_SECONDARY,
            font=("Consolas", 10),
            relief=tk.FLAT, borderwidth=0,
            insertbackground=Theme.TEXT_PRIMARY,
            state=tk.DISABLED
        )
        self.info_text.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)

        info_content = """PRITHVI Configuration Tool (SAW.P.FL.26.0.1)- Premium Edition
================================
Serial Commands Supported:
  GET_CONFIG    - Read 48-byte config struct (40 data + 8 padding)
  SET_CONFIG    - Write 48-byte config struct
  START_LOG     - Start logging session
  GET_STATUS    - Get device status
  GET_DATA      - Download all logged records
  CLEAR_DATA    - Erase all stored data
  GET_ID        - Get device MAC/ID
  SET_WIFI      - Set WiFi credentials
  GET_WIFI      - Read WiFi credentials
  SYNC_TIME     - Sync time via NTP
  SEND_MQTT     - Trigger manual MQTT send
"""
        self._append_info(info_content)

    # ============================================================
    # Bindings & Theme Logic
    # ============================================================
    def _bind_shortcuts(self):
        self.root.bind("<Control-r>", lambda e: self._refresh_ports())
        self.root.bind("<Control-c>", lambda e: self._toggle_connect())
        self.root.bind("<Control-d>", lambda e: self._download_data())
        self.root.bind("<F5>", lambda e: self._read_config())
        self.root.bind("<F6>", lambda e: self._write_config())
        self.root.bind("<F7>", lambda e: self._start_logging())

    def _update_logo(self):
        if not hasattr(self, 'logo_label'): return
        try:
            from PIL import Image, ImageTk
            import os, sys
            base_path = getattr(sys, '_MEIPASS', os.path.dirname(os.path.abspath(__file__)))
            logo_name = 'logo_light.jpg' if Theme.is_dark else 'LOGO1.png'
            logo_path = os.path.join(base_path, 'assets', logo_name)
            if os.path.exists(logo_path):
                img = Image.open(logo_path)
                img = img.resize((120, 120), Image.Resampling.LANCZOS)
                self.logo_img = ImageTk.PhotoImage(img)
                self.logo_label.configure(image=self.logo_img, text="")
            else:
                raise FileNotFoundError
        except Exception:
            self.logo_label.configure(image="", text="PRITHVI", fg=Theme.BTN_BASE, font=("Segoe UI", 22, "bold"))

    def _toggle_theme(self):
        mapping = Theme.get_color_mapping()
        Theme.toggle()
        
        self._update_logo()

        if Theme.is_dark:
            self.theme_btn.config(text="☀️ Switch to Light Mode")
        else:
            self.theme_btn.config(text="🌙 Switch to Dark Mode")

        self._configure_styles()
        
        # Manually update specific components
        self.root.configure(bg=Theme.BG_ROOT)
        self.sidebar_frame.configure(bg=Theme.BG_SIDEBAR)
        self.content_frame.configure(bg=Theme.BG_ROOT)
        self.pages_frame.configure(bg=Theme.BG_ROOT)
        for page in self.pages.values():
            page.configure(bg=Theme.BG_ROOT)

        def update_widget(w):
            if isinstance(w, ModernButton):
                w.update_theme()
            elif isinstance(w, StatusIndicator):
                w.update_theme()
            else:
                try:
                    current_bg = w.cget("bg")
                    if current_bg in mapping:
                        w.configure(bg=mapping[current_bg])
                except tk.TclError:
                    pass
                try:
                    current_fg = w.cget("fg")
                    if current_fg in mapping:
                        w.configure(fg=mapping[current_fg])
                except tk.TclError:
                    pass
                for prop in ["activebackground", "activeforeground", "selectcolor", "insertbackground", "highlightbackground", "highlightcolor"]:
                    try:
                        current_val = w.cget(prop)
                        if current_val in mapping:
                            w.configure(**{prop: mapping[current_val]})
                    except tk.TclError:
                        pass
            for child in w.winfo_children():
                update_widget(child)

        update_widget(self.root)

    # ============================================================
    # Core Logic
    # ============================================================
    def _append_monitor(self, text):
        self.monitor_text.config(state=tk.NORMAL)
        self.monitor_text.insert(tk.END, text)
        if self.auto_scroll_var.get():
            self.monitor_text.see(tk.END)
        self.monitor_text.config(state=tk.DISABLED)

    def _append_info(self, text):
        self.info_text.config(state=tk.NORMAL)
        self.info_text.insert(tk.END, text)
        self.info_text.config(state=tk.DISABLED)

    def _append_activity(self, text, type_="info"):
        timestamp = datetime.now().strftime("%H:%M:%S")
        colors = {
            "info": Theme.ACCENT_INFO,
            "success": Theme.ACCENT_SUCCESS,
            "warning": Theme.ACCENT_WARNING,
            "error": Theme.ACCENT_DANGER
        }
        color = colors.get(type_, Theme.TEXT_SECONDARY)

        if getattr(self, 'activity_text', None):
            self.activity_text.config(state=tk.NORMAL)
            self.activity_text.insert(tk.END, f"[{timestamp}] ", "timestamp")
            self.activity_text.insert(tk.END, f"{text}\n", type_)
            self.activity_text.tag_config("timestamp", foreground=Theme.TEXT_MUTED)
            self.activity_text.tag_config(type_, foreground=color)
            self.activity_text.see(tk.END)
            self.activity_text.config(state=tk.DISABLED)

    def _clear_monitor(self):
        self.monitor_text.config(state=tk.NORMAL)
        self.monitor_text.delete(1.0, tk.END)
        self.monitor_text.config(state=tk.DISABLED)

    def _update_status(self, status, text):
        self.status_indicator.set_status(status)
        self.status_text.config(text=text)

        colors = {
            "disconnected": Theme.TEXT_MUTED,
            "connecting": Theme.ACCENT_WARNING,
            "connected": Theme.ACCENT_SUCCESS,
            "error": Theme.ACCENT_DANGER
        }
        self.status_text.config(foreground=colors.get(status, Theme.TEXT_MUTED))
        if getattr(self, 'stat_labels', None) and "Connection" in self.stat_labels:
            self.stat_labels["Connection"].config(text=text, fg=colors.get(status, Theme.TEXT_MUTED))

    def _ensure_connected(self):
        if not self.connected:
            self.toast.show("Not connected to device!", "error")
            return False
        return True

    def _safe_serial_write(self, data):
        if not SERIAL_AVAILABLE:
            self._append_monitor(f"[SIMULATE] Would write: {data}\n")
            return True
        try:
            if not self.serial_port or not self.serial_port.is_open:
                return False
            self.serial_port.write(data)
            self.serial_port.flush()
            return True
        except Exception as e:
            self._append_monitor(f"[Serial Error] {e}\n")
            self._handle_disconnect()
            return False

    def _handle_disconnect(self):
        self.connected = False
        if self.serial_port:
            try:
                self.serial_port.close()
            except:
                pass
            self.serial_port = None
        self.connect_btn.config(text="Connect")
        self._update_status("disconnected", "Disconnected")
        self._append_activity("Device disconnected", "warning")

    def _send_command(self, cmd, wait_for_response=True, timeout=READ_TIMEOUT, expect_binary=False):
        if not self._ensure_connected():
            return None

        if not SERIAL_AVAILABLE:
            self._append_monitor(f"[SIMULATE] Command: {cmd}\n")
            return b"OK,SIMULATED\n"

        self.pause_read = True
        import time
        time.sleep(0.10)
        try:
            try:
                self.serial_port.reset_input_buffer()
            except:
                pass

            if not self._safe_serial_write((cmd + "\n").encode()):
                return None

            if not wait_for_response:
                return b""

            self.serial_port.timeout = timeout
            response = b""
            start = time.time()
            while time.time() - start < timeout:
                try:
                    if self.serial_port.in_waiting:
                        chunk = self.serial_port.read(self.serial_port.in_waiting)
                        response += chunk
                        if not expect_binary and b"\n" in response:
                            break
                    time.sleep(0.01)
                except Exception as e:
                    self._handle_disconnect()
                    return None
            return response
        except Exception as e:
            self.toast.show(f"Serial Error: {e}", "error")
            return None
        finally:
            self.pause_read = False

    def _refresh_ports(self):
        if SERIAL_AVAILABLE:
            raw_ports = [p.device for p in serial.tools.list_ports.comports()]
            ports = []
            
            for p in raw_ports:
                device_id = None
                if self.connected and hasattr(self, "port_name") and self.port_name == p:
                    if hasattr(self, "serial_var") and self.serial_var.get():
                        device_id = self.serial_var.get()
                else:
                    try:
                        ser = serial.Serial()
                        ser.port = p
                        ser.baudrate = BAUD_RATE
                        ser.timeout = 0.15
                        ser.dtr = False
                        ser.rts = False
                        ser.open()
                        time.sleep(0.05)
                        try:
                            ser.reset_input_buffer()
                        except:
                            pass
                        ser.write(b"GET_ID\n")
                        resp = b""
                        start = time.time()
                        while time.time() - start < 0.15:
                            if ser.in_waiting:
                                resp += ser.read(ser.in_waiting)
                                if b"\n" in resp: break
                            time.sleep(0.01)
                        ser.close()
                        
                        if resp:
                            text = resp.decode("utf-8", errors="ignore").strip()
                            lines = text.split('\n')
                            for line in reversed(lines):
                                line = line.strip()
                                if "," in line:
                                    line = line.split(",")[-1].strip()
                                
                                line_lower = line.lower()
                                # A valid ID won't contain spaces or '=' (which are typical in boot banners)
                                if line and len(line) < 30 and " " not in line and "=" not in line and not line.startswith("[") and "alarm" not in line_lower and "resume" not in line_lower and "unknown" not in line_lower:
                                    device_id = line
                                    break
                    except Exception:
                        pass
                
                if device_id:
                    ports.append(f"{device_id} ({p})")
                else:
                    ports.append(p)
        else:
            ports = ["COM1 (simulated)", "COM2 (simulated)", "/dev/ttyUSB0 (simulated)"]

        self.port_combo["values"] = ports
        if ports:
            target_port = ports[0]
            for p in ports:
                if "(" in p and "simulated" not in p:
                    target_port = p
                    break
                    
            self.port_combo.set(target_port)
            self._append_activity(f"Port list refreshed ({len(ports)} found)", "info")
            
            if not self.connected and hasattr(self, "auto_connect_var") and self.auto_connect_var.get():
                if "(" in target_port and "simulated" not in target_port:
                    self.root.after(500, self._connect)
        else:
            self._append_activity("Port list refreshed (no ports)", "warning")

    def _toggle_connect(self):
        if self.connected:
            self._disconnect()
        else:
            self._connect()

    def _connect(self):
        if not hasattr(self, "device_combo") or self.device_combo.get() == "Select Device":
            self.toast.show("Please select a device before connecting!", "warning")
            return

        port = self.port_combo.get()
        if not port:
            self.toast.show("No port selected!", "warning")
            return

        import re
        m = re.search(r'\(([^)]+)\)', port)
        if m:
            port = m.group(1)

        self._update_status("connecting", "Connecting...")
        self._append_activity(f"Connecting to {port}...", "info")

        if not SERIAL_AVAILABLE:
            time.sleep(0.5)
            self.connected = True
            self.port_name = port
            self.connect_btn.config(text="Disconnect")
            self._update_status("connected", f"Connected: {port}")
            self._append_activity(f"Connected to {port} (simulated)", "success")
            self.toast.show("Connected successfully!", "success")
            if hasattr(self, 'device_combo') and self.device_combo.get() in ("Rajmudra Pro", "Druv", "Veer"):
                self.root.after(500, self._download_data)
            return

        try:
            self.serial_port = serial.Serial()
            self.serial_port.port = port
            self.serial_port.baudrate = BAUD_RATE
            self.serial_port.timeout = 1
            self.serial_port.dtr = False
            self.serial_port.rts = False
            self.serial_port.open()
            self.port_name = port
            time.sleep(0.5)
            self.connected = True
            self.connect_btn.config(text="Disconnect")
            self._update_status("connected", f"Connected: {port}")
            self._append_activity(f"Connected to {port}", "success")
            self.toast.show("Connected successfully!", "success")
            
            resp = self._send_command("GET_ID", wait_for_response=True, timeout=0.3)
            if resp:
                text = resp.decode("utf-8", errors="ignore").strip()
                lines = text.split('\n')
                device_id = None
                for line in reversed(lines):
                    line = line.strip()
                    if "," in line:
                        line = line.split(",")[-1].strip()
                    if line and len(line) < 30 and " " not in line and "=" not in line:
                        device_id = line
                        break
                if device_id:
                    new_display = f"{device_id} ({port})"
                    vals = list(self.port_combo["values"])
                    for i, v in enumerate(vals):
                        if port in v:
                            vals[i] = new_display
                    self.port_combo["values"] = vals
                    self.port_combo.set(new_display)
                    self._update_status("connected", f"Connected: {device_id}")
                    if hasattr(self, "serial_var"):
                        self.serial_var.set(device_id)

            self.stop_read = False
            self.read_thread = threading.Thread(target=self._read_loop, daemon=True)
            self.read_thread.start()
            
            if hasattr(self, 'device_combo') and self.device_combo.get() in ("Rajmudra Pro", "Druv", "Veer"):
                self.root.after(500, self._download_data)
            self.root.after(500, self._auto_fetch_device_id)
        except Exception as e:
            self._update_status("error", "Connection failed")
            self.toast.show(f"Connection failed: {e}", "error")
            self._append_activity(f"Connection failed: {e}", "error")

    def _disconnect(self):
        self.stop_read = True
        self.connected = False
        if self.serial_port:
            try:
                self.serial_port.close()
            except:
                pass
            self.serial_port = None
        self.connect_btn.config(text="Connect")
        self._update_status("disconnected", "Disconnected")
        self._append_activity("Disconnected", "info")

    def _read_loop(self):
        while not self.stop_read and self.serial_port:
            if getattr(self, "pause_read", False):
                time.sleep(0.1)
                continue
            try:
                if self.serial_port.is_open and self.serial_port.in_waiting:
                    data = self.serial_port.read(self.serial_port.in_waiting)
                    try:
                        text = data.decode("utf-8", errors="replace")
                        self.root.after(0, lambda t=text: self._append_monitor(t))
                    except:
                        pass
                time.sleep(0.1)
            except:
                if not self.stop_read:
                    self.root.after(0, self._handle_disconnect)
                break

    def _read_config(self):
        if not self._ensure_connected():
            return

        self._append_activity("Reading configuration...", "info")

        resp = self._send_command("GET_CONFIG", wait_for_response=True, timeout=3, expect_binary=True)

        device = self.device_combo.get() if hasattr(self, 'device_combo') else "Nakshatra"
        if device in ("Rajmudra", "Rajmudra Probe"):
            exp_size = 70
            fmt = "<HHIIffffBBBBI BB ffffff I B 3s"
            exp_ver = 5
        else:
            exp_size = CONFIG_DATA_SIZE
            fmt = CONFIG_FMT
            exp_ver = CONFIG_VER

        if not resp or len(resp) < exp_size:
            self.toast.show(f"Failed to read config! Got {len(resp) if resp else 0} bytes (expected {exp_size})", "error")
            return

        data = resp[:exp_size]

        try:
            if device in ("Rajmudra", "Rajmudra Probe"):
                magic, version, interval, delay_val, t_low, t_high, h_low, h_high, \
                t_en, h_en, wifi_en, auto_send, wifi_interval, \
                t1_en, t2_en, t1_offset, t2_offset, t1_low, t1_high, t2_low, t2_high, \
                alarm_buzz_sec, alarm_max_count, reserved = struct.unpack(fmt, data)
                self.rajmudra_extra = (t1_en, t2_en, t1_offset, t2_offset, t1_low, t1_high, t2_low, t2_high, alarm_buzz_sec, alarm_max_count)
            else:
                magic, version, interval, delay_val, t_low, t_high, h_low, h_high, \
                t_en, h_en, wifi_en, auto_send, wifi_interval, reserved = \
                    struct.unpack(fmt, data)
        except struct.error as e:
            self.toast.show(f"Parse error: {e}", "error")
            return

        if magic != CONFIG_MAGIC:
            self.toast.show(f"Magic mismatch: expected 0x{CONFIG_MAGIC:04X}, got 0x{magic:04X}", "warning")

        if version != exp_ver:
            self.toast.show(f"Version mismatch: expected {exp_ver}, got {version}", "warning")

        self.interval_var.set(str(interval))
        self.delay_var.set(str(delay_val))
        self.t_low_var.set(str(t_low))
        self.t_high_var.set(str(t_high))
        self.h_low_var.set(str(h_low))
        self.h_high_var.set(str(h_high))
        self.t_en_var.set(bool(t_en))
        self.h_en_var.set(bool(h_en))
        self.wifi_enable_var.set(bool(wifi_en))
        self.auto_send_var.set(bool(auto_send))
        self.wifi_interval_var.set(str(wifi_interval))

        self.toast.show(f"Config read (v{version}, magic=0x{magic:04X})", "success")
        self._append_activity(f"Config read: interval={interval}s, auto_send={'ON' if auto_send else 'OFF'}", "success")
        self._append_monitor(f"[Config Read] ver={version}, size={len(resp)} bytes (data={CONFIG_DATA_SIZE}, padding={len(resp)-CONFIG_DATA_SIZE})\n")

    def _write_config(self):
        if not self._ensure_connected():
            return

        self.pause_read = True
        import time
        time.sleep(0.15)
        try:
            interval = int(self.interval_var.get())
            delay_val = int(self.delay_var.get())
            t_low = float(self.t_low_var.get())
            t_high = float(self.t_high_var.get())
            h_low = float(self.h_low_var.get())
            h_high = float(self.h_high_var.get())
            t_en = 1 if self.t_en_var.get() else 0
            h_en = 1 if self.h_en_var.get() else 0
            wifi_en = 1 if self.wifi_enable_var.get() else 0
            auto_send = 1 if self.auto_send_var.get() else 0
            wifi_interval = int(self.wifi_interval_var.get())
            
            device = self.device_combo.get() if hasattr(self, 'device_combo') else "Nakshatra"
            if device in ("Rajmudra", "Rajmudra Probe"):
                t1_en, t2_en, t1_offset, t2_offset, t1_low, t1_high, t2_low, t2_high, alarm_buzz_sec, alarm_max_count = \
                    getattr(self, 'rajmudra_extra', (1, 1, 0.0, 0.0, -200.0, 800.0, -200.0, 800.0, 3, 3))
                
                config_data_padded = struct.pack("<HHIIffffBBBBI BB ffffff I B 3s",
                    CONFIG_MAGIC, 5, interval, delay_val,
                    t_low, t_high, h_low, h_high,
                    t_en, h_en, wifi_en, auto_send,
                    wifi_interval,
                    t1_en, t2_en, t1_offset, t2_offset, t1_low, t1_high, t2_low, t2_high,
                    alarm_buzz_sec, alarm_max_count, b"\x00\x00\x00")
                self.last_write_data_size = "70"
                self.last_write_total_size = "70"
            else:
                config_data = struct.pack(CONFIG_FMT,
                    CONFIG_MAGIC, CONFIG_VER, interval, delay_val,
                    t_low, t_high, h_low, h_high,
                    t_en, h_en, wifi_en, auto_send,
                    wifi_interval,
                    b"\x00" * 4)

                if len(config_data) != CONFIG_DATA_SIZE:
                    self.toast.show(f"Config data size error: {len(config_data)} != {CONFIG_DATA_SIZE}", "error")
                    return

                config_data_padded = config_data + b"\x00" * (CONFIG_SIZE - CONFIG_DATA_SIZE)
                self.last_write_data_size = str(CONFIG_DATA_SIZE)
                self.last_write_total_size = str(CONFIG_SIZE)

            if not self._safe_serial_write(b"SET_CONFIG\n"):
                return
            time.sleep(0.1)
            if not self._safe_serial_write(config_data_padded):
                return

            resp = self._send_command("", wait_for_response=True, timeout=3)
            if resp and b"OK" in resp:
                self.toast.show("Config written successfully!", "success")
                self._append_activity("Config written to device", "success")
                self._append_monitor(f"[Config Written] {self.last_write_data_size} bytes data = {self.last_write_total_size} total\n")
            else:
                self.toast.show("Config write failed!", "error")
        except ValueError as e:
            self.toast.show(f"Invalid value: {e}", "error")
        finally:
            self.pause_read = False

    def _save_config_file(self):
        path = filedialog.asksaveasfilename(defaultextension=".json",
                                            filetypes=[("JSON files", "*.json")])
        if not path:
            return
        config_dict = {
            "magic": CONFIG_MAGIC,
            "version": CONFIG_VER,
            "interval": int(self.interval_var.get()),
            "delay": int(self.delay_var.get()),
            "t_low": float(self.t_low_var.get()),
            "t_high": float(self.t_high_var.get()),
            "h_low": float(self.h_low_var.get()),
            "h_high": float(self.h_high_var.get()),
            "t_en": 1 if self.t_en_var.get() else 0,
            "h_en": 1 if self.h_en_var.get() else 0,
            "wifi_enable": 1 if self.wifi_enable_var.get() else 0,
            "auto_send": 1 if self.auto_send_var.get() else 0,
            "wifi_interval": int(self.wifi_interval_var.get())
        }
        with open(path, "w") as f:
            json.dump(config_dict, f, indent=2)
        self.toast.show(f"Config saved to {os.path.basename(path)}", "success")

    def _load_config_file(self):
        path = filedialog.askopenfilename(filetypes=[("JSON files", "*.json"), ("All files", "*.*")])
        if not path:
            return
        try:
            with open(path, "r") as f:
                cfg = json.load(f)
            self.interval_var.set(str(cfg.get("interval", 10)))
            self.delay_var.set(str(cfg.get("delay", 0)))
            self.t_low_var.set(str(cfg.get("t_low", 2.0)))
            self.t_high_var.set(str(cfg.get("t_high", 8.0)))
            self.h_low_var.set(str(cfg.get("h_low", 40.0)))
            self.h_high_var.set(str(cfg.get("h_high", 80.0)))
            self.t_en_var.set(bool(cfg.get("t_en", 1)))
            self.h_en_var.set(bool(cfg.get("h_en", 1)))
            self.wifi_enable_var.set(bool(cfg.get("wifi_enable", 1)))
            self.auto_send_var.set(bool(cfg.get("auto_send", 1)))
            self.wifi_interval_var.set(str(cfg.get("wifi_interval", 60)))
            self.toast.show(f"Config loaded from {os.path.basename(path)}", "success")
        except Exception as e:
            self.toast.show(f"Load error: {e}", "error")

    def _read_wifi(self):
        resp = self._send_command("GET_WIFI")
        if resp:
            text = resp.decode("utf-8", errors="replace").strip()
            if text.startswith("OK,"):
                parts = text.split(",")
                if len(parts) >= 3:
                    self.wifi_ssid_var.set(parts[1])
                    self.wifi_pass_var.set(parts[2])
                    self.toast.show("WiFi credentials loaded", "success")

    def _write_wifi(self):
        ssid = self.wifi_ssid_var.get().strip()
        pwd = self.wifi_pass_var.get().strip()
        if not ssid:
            self.toast.show("SSID cannot be empty!", "warning")
            return
        cmd = f"SET_WIFI,{ssid},{pwd}"
        resp = self._send_command(cmd)
        if resp and b"OK" in resp:
            self.toast.show("WiFi credentials saved!", "success")
        else:
            self.toast.show("Failed to save WiFi credentials", "error")

    def _get_status(self):
        resp = self._send_command("GET_STATUS")
        if resp:
            text = resp.decode("utf-8", errors="replace").strip()
            self._append_monitor(f"[STATUS] {text}\n")
            self.toast.show(text, "info")

    def _download_data(self, skip_auto_report=False):
        if not self._ensure_connected():
            return
        if getattr(self, "downloading_in_progress", False):
            return
            
        self.downloading_in_progress = True
        self.pause_read = True
        import time
        time.sleep(0.15)
        try:
            self._download_data_inner(skip_auto_report)
        finally:
            self.pause_read = False
            self.downloading_in_progress = False

    def _download_data_inner(self, skip_auto_report=False):
        self._append_activity("Downloading data...", "info")

        try:
            if SERIAL_AVAILABLE:
                self.serial_port.reset_input_buffer()
        except:
            pass

        device = self.device_combo.get() if hasattr(self, 'device_combo') else "Nakshatra"
        # The user confirmed the firmware uses DUMP_DATA. We send it with \r\n just in case.
        cmd = b"GET_DATA\n"
        
        if not self._safe_serial_write(cmd):
            return

        records = []
        if SERIAL_AVAILABLE and device not in ("Rajmudra Pro", "Druv", "Veer"):
            if 'buffer' not in locals():
                buffer = bytearray()
            self.serial_port.timeout = 0.1
            empty_reads = 0
            while empty_reads < 15: # 1.5 seconds timeout
                self.root.update()
                try:
                    chunk = self.serial_port.read(1024)
                except:
                    break
                if not chunk:
                    empty_reads += 1
                else:
                    empty_reads = 0
                    buffer.extend(chunk)

            self.root.after(0, lambda: self._append_monitor(f"[DEBUG] Downloaded {len(buffer)} bytes of raw data.\n"))
            if len(buffer) > 0:
                self.root.after(0, lambda: self._append_monitor(f"[DEBUG] Raw hex (first 100): {buffer[:100].hex()}\n"))
            
            with open("raw_dump.bin", "wb") as f:
                f.write(buffer)
            
            idx = 0
            if device in ("Rajmudra", "Rajmudra Probe"):
                # Prithvi/Rajmudra new firmware sends 70-byte config before records
                idx = 70
                # Rajmudra format: 16 bytes <IIhhhh
                # uint32 record_id, uint32 timestamp, int16 temp, int16 hum, int16 t1, int16 t2
                while idx + 16 <= len(buffer):
                    rec_id, ts, temp, hum, t1, t2 = struct.unpack("<IIhhhh", buffer[idx:idx+16])
                    if 1400000000 < ts < 2500000000 and -20000 <= t1 <= 20000 and -20000 <= t2 <= 20000:
                        if device == "Rajmudra":
                            records.append({"timestamp": ts, "temperature": t1/10.0, "humidity": t2/10.0})
                        else:
                            records.append({"timestamp": ts, "temperature": temp/10.0, "humidity": hum/10.0})
                        idx += 16
                    else:
                        idx += 1
            else:
                # Nakshatra format: 8 bytes <Ihh
                while idx + 8 <= len(buffer):
                    ts, temp, hum = struct.unpack("<Ihh", buffer[idx:idx+8])
                    if 1400000000 < ts < 2500000000 and -2000 <= temp <= 20000 and -2000 <= hum <= 20000:
                        records.append({"timestamp": ts, "temperature": temp/10.0, "humidity": hum/10.0})
                        idx += 8
                    else:
                        idx += 1
        else:
            import random
            if device in ("Rajmudra Pro", "Druv", "Veer"):
                for i in range(50):
                    ts = int(time.time()) - (50 - i) * 60
                    rec = {
                        "timestamp": ts,
                        "temperature": 25.0 + random.uniform(-2, 2),
                        "humidity": 50.0 + random.uniform(-5, 5),
                        "t3": 25.0 + random.uniform(-2, 2),
                        "h4": 50.0 + random.uniform(-5, 5) if device == "Rajmudra Pro" else 25.0 + random.uniform(-2, 2)
                    }
                    if device == "Veer":
                        for ch in range(5, 11):
                            rec[f"t{ch}"] = 25.0 + random.uniform(-2, 2)
                    records.append(rec)
            else:
                for i in range(10):
                    ts = int(time.time()) - i * 60
                    records.append({
                        "timestamp": ts,
                        "temperature": round(20 + random.uniform(-5, 5), 1),
                        "humidity": round(50 + random.uniform(-10, 10), 1)
                    })

        self.downloaded_records = records

        for item in self.data_tree.get_children():
            self.data_tree.delete(item)

        IST_local = timezone(timedelta(hours=5, minutes=30))
        device = self.device_combo.get() if hasattr(self, 'device_combo') else "Nakshatra"
        for i, rec in enumerate(records[:50]):
            dt = datetime.fromtimestamp(rec["timestamp"], tz=IST_local).strftime("%Y-%m-%d %H:%M:%S")
            if device in ("Rajmudra Pro", "Druv"):
                self.data_tree.insert("", tk.END, values=(
                    i + 1, dt, f"{rec.get('temperature', 0):.1f}", f"{rec.get('humidity', 0):.1f}",
                    f"{rec.get('t3', 0):.1f}", f"{rec.get('h4', 0):.1f}"
                ))
            elif device == "Veer":
                self.data_tree.insert("", tk.END, values=(
                    i + 1, dt,
                    f"{rec.get('temperature', 0):.1f}", f"{rec.get('humidity', 0):.1f}",
                    f"{rec.get('t3', 0):.1f}", f"{rec.get('h4', 0):.1f}",
                    f"{rec.get('t5', 0):.1f}", f"{rec.get('t6', 0):.1f}",
                    f"{rec.get('t7', 0):.1f}", f"{rec.get('t8', 0):.1f}",
                    f"{rec.get('t9', 0):.1f}", f"{rec.get('t10', 0):.1f}"
                ))
            else:
                self.data_tree.insert("", tk.END, values=(
                    i + 1, dt, f"{rec.get('temperature', 0):.1f}", f"{rec.get('humidity', 0):.1f}"
                ))

        display_count = f"{len(records)} records" if len(records) > 25 else f"{len(records)} records"
        self.data_counter.config(text=display_count)
        if getattr(self, 'stat_labels', None) and "Records" in self.stat_labels:
            self.stat_labels["Records"].config(text=str(len(records)))
        self._append_activity(f"Loaded {len(records)} records", "success")
        self.toast.show(f"Loaded {len(records)} records", "success")

        if records and not skip_auto_report and getattr(self, "auto_report_var", None) and self.auto_report_var.get():
            self._generate_pdf_report(auto=True)

    def _clear_data(self):
        if messagebox.askyesno("Confirm", "Clear all logged data from device?"):
            resp = self._send_command("CLEAR_DATA")
            if resp and b"OK" in resp:
                self.downloaded_records = []
                for item in self.data_tree.get_children():
                    self.data_tree.delete(item)
                self.data_counter.config(text="0 records")
                if getattr(self, 'stat_labels', None) and "Records" in self.stat_labels:
                    self.stat_labels["Records"].config(text="0")
                self.toast.show("Data cleared!", "success")
                self._append_activity("Data cleared from device", "success")
            else:
                self.toast.show("Failed to clear data", "error")

    def _export_csv(self):
        if not self.downloaded_records:
            self.toast.show("No data to export!", "warning")
            return
        path = filedialog.asksaveasfilename(defaultextension=".csv",
                                            filetypes=[("CSV files", "*.csv")])
        if not path:
            return
        IST_local = timezone(timedelta(hours=5, minutes=30))
        with open(path, "w") as f:
            f.write("Serial No,Timestamp,Temperature,Humidity")
            for i, rec in enumerate(self.downloaded_records):
                dt = datetime.fromtimestamp(rec["timestamp"], tz=IST_local).strftime("%Y-%m-%d %H:%M:%S")
                f.write(f"{i+1},{dt},{rec['temperature']:.1f},{rec['humidity']:.1f}\n")
        self.toast.show(f"Exported to {os.path.basename(path)}", "success")

    def _start_logging(self):
        if messagebox.askyesno("Confirm", "Start logging? This will erase existing data.\n\nDevice will go to deep sleep."):
            resp = self._send_command("START_LOG", wait_for_response=False)
            self.toast.show("Logging started! Device will sleep.", "success")
            self._append_activity("Logging started - device entering deep sleep", "warning")
            if getattr(self, 'stat_labels', None) and "Device Mode" in self.stat_labels:
                self.stat_labels["Device Mode"].config(text="Logging", fg=Theme.ACCENT_SUCCESS)

    def _sync_time(self):
        resp = self._send_command("SYNC_TIME", timeout=30)
        if resp:
            text = resp.decode("utf-8", errors="replace").strip()
            if b"OK" in resp:
                self.toast.show("Time synchronized via NTP!", "success")
                if getattr(self, 'stat_labels', None) and "Last Sync" in self.stat_labels:
                    self.stat_labels["Last Sync"].config(text=datetime.now().strftime("%H:%M:%S"))
                self._append_activity("Time synchronized via NTP", "success")
            else:
                self.toast.show(f"Time sync failed: {text}", "error")

    def _get_device_id(self):
        resp = self._send_command("GET_ID")
        if resp:
            text = resp.decode("utf-8", errors="replace").strip()
            self._append_info(f"\nDevice Response: {text}")
            self.toast.show(f"Device ID: {text}", "info")

            candidate = text
            if "," in text:
                candidate = text.split(",")[-1].strip()
            if candidate and hasattr(self, "serial_var"):
                self.serial_var.set(candidate)

    def _auto_fetch_device_id(self):
        resp = self._send_command("GET_ID", timeout=2)
        if resp:
            text = resp.decode("utf-8", errors="replace").strip()
            lines = text.split('\n')
            candidate = ""
            for line in reversed(lines):
                line = line.strip()
                if "," in line:
                    line = line.split(",")[-1].strip()
                
                line_lower = line.lower()
                if line and len(line) < 30 and " " not in line and "=" not in line and not line.startswith("[") and "alarm" not in line_lower and "resume" not in line_lower and "unknown" not in line_lower:
                    candidate = line
                    break
            
            if candidate:
                if hasattr(self, "serial_var"):
                    self.serial_var.set(candidate)
                if hasattr(self, "device_name_var"):
                    self.device_name_var.set("PRITHVI Data Logger")
                if hasattr(self, "make_var"):
                    self.make_var.set("PRITHVI")
                if hasattr(self, "model_var"):
                    self.model_var.set("v3.0")
                
                # Update port combo box
                current_combo = list(self.port_combo["values"])
                new_combo = []
                new_val = f"{candidate} ({self.port_name})"
                
                for val in current_combo:
                    if self.port_name in val:
                        new_combo.append(new_val)
                    else:
                        new_combo.append(val)
                
                self.port_combo["values"] = new_combo
                self.port_combo.set(new_val)

    def _fmt_interval(self, seconds_value):
        try:
            s = int(float(seconds_value))
        except (TypeError, ValueError):
            return str(seconds_value)
        if s >= 60 and s % 60 == 0:
            return f"{s // 60} mins"
        return f"{s} sec"

    def _generate_pdf_report(self, auto=False):
        if not REPORT_AVAILABLE:
            self.toast.show("Install reportlab & matplotlib to enable PDF reports", "error")
            return

        if not self.downloaded_records:
            if not self._ensure_connected():
                return
                
            self.toast.show("Fetching data first...", "info")
            self.root.update()
            
            self._download_data(skip_auto_report=True)
            
            if not self.downloaded_records:
                if not auto:
                    self.toast.show("No data available to generate report!", "warning")
                return

        if auto:
            hw_profile = self.device_combo.get() if hasattr(self, 'device_combo') and self.device_combo.get() != "Select Device" else "Nakshatra"
            self._do_generate_report(auto=True, export_format="PDF", date_mode="All", start_date="", end_date="", hardware_profile=hw_profile)
            return

        modal = tk.Toplevel(self.root)
        modal.title("Generate Report")
        modal.geometry("560x650")
        modal.resizable(False, False)
        modal.transient(self.root)
        modal.configure(bg=Theme.BG_CARD)

        modal.update_idletasks()
        x = (modal.winfo_screenwidth() // 2) - (480 // 2)
        y = (modal.winfo_screenheight() // 2) - (480 // 2)
        modal.geometry(f'+{x}+{y}')

        style = ttk.Style(modal)
        style.configure("Modal.TLabel", background=Theme.BG_CARD, foreground=Theme.TEXT_PRIMARY, font=("Segoe UI", 10))
        style.configure("ModalTitle.TLabel", background=Theme.BG_CARD, foreground=Theme.BTN_BASE, font=("Segoe UI", 12, "bold"))
        style.configure("Modal.TLabelframe", background=Theme.BG_CARD, foreground=Theme.TEXT_PRIMARY, font=("Segoe UI", 10, "bold"))
        style.configure("Modal.TLabelframe.Label", background=Theme.BG_CARD, foreground=Theme.TEXT_PRIMARY, font=("Segoe UI", 10, "bold"))
        style.configure("Modal.TRadiobutton", background=Theme.BG_CARD, foreground=Theme.TEXT_SECONDARY, font=("Segoe UI", 9))

        main_frame = tk.Frame(modal, bg=Theme.BG_CARD)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)

        selected_dev_for_title = self.device_combo.get() if (hasattr(self, 'device_combo') and self.device_combo.get() != "Select Device") else "Nakshatra"
        ttk.Label(main_frame, text="Report Name:", style="ModalTitle.TLabel").pack(pady=(10, 0))
        report_title_lbl = ttk.Label(main_frame, text=self.report_title_var.get().strip() or f"{selected_dev_for_title} Report", style="Modal.TLabel")
        report_title_lbl.pack(pady=(0, 15))

        export_format_frame = tk.Frame(main_frame, bg=Theme.BG_CARD)
        export_format_frame.pack(fill=tk.X, pady=(0, 10))
        
        export_format_var = tk.StringVar(value="PDF")
        ttk.Radiobutton(export_format_frame, text="Export PDF", variable=export_format_var, value="PDF", style="Modal.TRadiobutton").pack(side=tk.LEFT, padx=(0, 20))
        ttk.Radiobutton(export_format_frame, text="Export Excel", variable=export_format_var, value="Excel", style="Modal.TRadiobutton").pack(side=tk.LEFT)

        date_frame = ttk.LabelFrame(main_frame, text="Date Range Filter", style="Modal.TLabelframe")
        date_frame.pack(fill=tk.X, pady=5)

        date_mode_var = tk.StringVar(value="All")

        def toggle_date_entries():
            pass

        ttk.Radiobutton(date_frame, text="All Available Data", variable=date_mode_var, value="All", style="Modal.TRadiobutton", command=lambda: toggle_date_entries()).pack(anchor=tk.W, padx=15, pady=4)
        ttk.Radiobutton(date_frame, text="Custom Date Range", variable=date_mode_var, value="Custom", style="Modal.TRadiobutton", command=lambda: toggle_date_entries()).pack(anchor=tk.W, padx=15, pady=4)

        try:
            from tkcalendar import DateEntry
        except ImportError:
            DateEntry = None

        range_frame = tk.Frame(date_frame, bg=Theme.BG_CARD)
        range_frame.pack(fill=tk.X, padx=15, pady=10)

        if DateEntry:
            ttk.Label(range_frame, text="Start Date:", style="Modal.TLabel").grid(row=0, column=0, sticky=tk.W, pady=2)
            start_date_ent = DateEntry(range_frame, width=12, background=Theme.BTN_BASE, foreground='white', borderwidth=0, date_pattern='yyyy-mm-dd')
            start_date_ent.grid(row=0, column=1, padx=5, pady=2)

            ttk.Label(range_frame, text="End Date:", style="Modal.TLabel").grid(row=1, column=0, sticky=tk.W, pady=2)
            end_date_ent = DateEntry(range_frame, width=12, background=Theme.BTN_BASE, foreground='white', borderwidth=0, date_pattern='yyyy-mm-dd')
            end_date_ent.grid(row=1, column=1, padx=5, pady=2)
        else:
            ttk.Label(range_frame, text="Start (YYYY-MM-DD):", style="Modal.TLabel").grid(row=0, column=0, sticky=tk.W, pady=2)
            start_date_ent = ttk.Entry(range_frame, width=12, font=("Segoe UI", 9))
            start_date_ent.grid(row=0, column=1, padx=5, pady=2)

            ttk.Label(range_frame, text="End (YYYY-MM-DD):", style="Modal.TLabel").grid(row=1, column=0, sticky=tk.W, pady=2)
            end_date_ent = ttk.Entry(range_frame, width=12, font=("Segoe UI", 9))
            end_date_ent.grid(row=1, column=1, padx=5, pady=2)

        ttk.Label(range_frame, text="Time (HH:MM:SS):", style="Modal.TLabel").grid(row=0, column=2, sticky=tk.W, padx=(15, 5), pady=2)
        start_time_ent = ttk.Entry(range_frame, width=10, font=("Segoe UI", 9))
        start_time_ent.grid(row=0, column=3, padx=5, pady=2)
        start_time_ent.insert(0, "00:00:00")

        ttk.Label(range_frame, text="Time (HH:MM:SS):", style="Modal.TLabel").grid(row=1, column=2, sticky=tk.W, padx=(15, 5), pady=2)
        end_time_ent = ttk.Entry(range_frame, width=10, font=("Segoe UI", 9))
        end_time_ent.grid(row=1, column=3, padx=5, pady=2)
        end_time_ent.insert(0, "23:59:59")

        if self.downloaded_records:
            first_rec_dt = datetime.fromtimestamp(self.downloaded_records[0]["timestamp"], tz=IST)
            last_rec_dt = datetime.fromtimestamp(self.downloaded_records[-1]["timestamp"], tz=IST)
            if DateEntry and isinstance(start_date_ent, DateEntry):
                start_date_ent.set_date(first_rec_dt.date())
                end_date_ent.set_date(last_rec_dt.date())
            else:
                start_date_ent.delete(0, tk.END)
                start_date_ent.insert(0, first_rec_dt.strftime("%Y-%m-%d"))
                end_date_ent.delete(0, tk.END)
                end_date_ent.insert(0, last_rec_dt.strftime("%Y-%m-%d"))

            start_time_ent.delete(0, tk.END)
            start_time_ent.insert(0, first_rec_dt.strftime("%H:%M:%S"))
            end_time_ent.delete(0, tk.END)
            end_time_ent.insert(0, last_rec_dt.strftime("%H:%M:%S"))

        def toggle_date_entries():
            state = "disabled" if date_mode_var.get() == "All" else "normal"
            start_date_ent.config(state=state)
            end_date_ent.config(state=state)
            start_time_ent.config(state=state)
            end_time_ent.config(state=state)

        toggle_date_entries()

        options_frame = tk.Frame(main_frame, bg=Theme.BG_CARD)
        options_frame.pack(fill=tk.X, pady=10)

        profile_frame = ttk.LabelFrame(options_frame, text="Hardware Profile", style="Modal.TLabelframe")
        profile_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5)

        right_col = tk.Frame(options_frame, bg=Theme.BG_CARD)
        
        selected_dev = self.device_combo.get() if (hasattr(self, 'device_combo') and self.device_combo.get() != "Select Device") else "Nakshatra"
        hardware_profile_var = tk.StringVar(value=selected_dev)
        nak_temp_var = tk.BooleanVar(value=True)
        nak_hum_var = tk.BooleanVar(value=True)
        graph_layout_var = tk.StringVar(value="Combine")
        
        nak_opts_frame = ttk.LabelFrame(right_col, text="Nakshatra Options", style="Modal.TLabelframe")
        graph_opts_frame = ttk.LabelFrame(right_col, text="Graph Layout", style="Modal.TLabelframe")
        ttk.Radiobutton(graph_opts_frame, text="Combine", variable=graph_layout_var, value="Combine", style="Modal.TRadiobutton").pack(anchor=tk.W, padx=15, pady=4)
        ttk.Radiobutton(graph_opts_frame, text="Separate", variable=graph_layout_var, value="Separate", style="Modal.TRadiobutton").pack(anchor=tk.W, padx=15, pady=4)
        
        rajpro_ch1_var = tk.BooleanVar(value=True)
        rajpro_ch2_var = tk.BooleanVar(value=True)
        rajpro_ch3_var = tk.BooleanVar(value=True)
        rajpro_ch4_var = tk.BooleanVar(value=True)
        
        rajpro_opts_frame = ttk.LabelFrame(right_col, text="4-Channel Options", style="Modal.TLabelframe")
        
        self.veer_ch_vars = [tk.BooleanVar(value=True) for _ in range(10)]
        veer_opts_frame = ttk.LabelFrame(right_col, text="10-Channel Options (Veer)", style="Modal.TLabelframe")

        def update_graph_layout():
            hw = hardware_profile_var.get()
            if hw in ("Nakshatra", "Rajmudra"):
                if nak_temp_var.get() and nak_hum_var.get():
                    graph_opts_frame.pack(side=tk.TOP, fill=tk.X, expand=False, pady=(10, 0))
                else:
                    graph_opts_frame.pack_forget()
            elif hw in ("Rajmudra Pro", "Druv"):
                if (rajpro_ch1_var.get() and rajpro_ch2_var.get()) or (rajpro_ch3_var.get() and rajpro_ch4_var.get()):
                    graph_opts_frame.pack(side=tk.TOP, fill=tk.X, expand=False, pady=(10, 0))
                else:
                    graph_opts_frame.pack_forget()
            elif hw == "Veer":
                can_combine = any((self.veer_ch_vars[i].get() and self.veer_ch_vars[i+1].get()) for i in range(0, 10, 2))
                if can_combine:
                    graph_opts_frame.pack(side=tk.TOP, fill=tk.X, expand=False, pady=(10, 0))
                else:
                    graph_opts_frame.pack_forget()
            else:
                graph_opts_frame.pack_forget()

        temp_chk = ttk.Checkbutton(nak_opts_frame, text="Temperature", variable=nak_temp_var, style="Modal.TCheckbutton", command=update_graph_layout)
        temp_chk.pack(anchor=tk.W, padx=15, pady=4)
        hum_chk = ttk.Checkbutton(nak_opts_frame, text="Humidity", variable=nak_hum_var, style="Modal.TCheckbutton", command=update_graph_layout)
        hum_chk.pack(anchor=tk.W, padx=15, pady=4)
        
        ttk.Checkbutton(rajpro_opts_frame, text="Channel 1 (Temp)", variable=rajpro_ch1_var, style="Modal.TCheckbutton", command=update_graph_layout).pack(anchor=tk.W, padx=15, pady=4)
        ttk.Checkbutton(rajpro_opts_frame, text="Channel 2 (Temp)", variable=rajpro_ch2_var, style="Modal.TCheckbutton", command=update_graph_layout).pack(anchor=tk.W, padx=15, pady=4)
        ttk.Checkbutton(rajpro_opts_frame, text="Channel 3 (Temp)", variable=rajpro_ch3_var, style="Modal.TCheckbutton", command=update_graph_layout).pack(anchor=tk.W, padx=15, pady=4)
        ch4_chk = ttk.Checkbutton(rajpro_opts_frame, text="Channel 4", variable=rajpro_ch4_var, style="Modal.TCheckbutton", command=update_graph_layout)
        ch4_chk.pack(anchor=tk.W, padx=15, pady=4)
        
        for i in range(10):
            r = i // 2
            c = i % 2
            ttk.Checkbutton(veer_opts_frame, text=f"Channel {i+1} (Temp)", variable=self.veer_ch_vars[i], style="Modal.TCheckbutton", command=update_graph_layout).grid(row=r, column=c, padx=15, pady=4, sticky=tk.W)

        def toggle_nak_opts():
            hw = hardware_profile_var.get()
            if hw in ("Nakshatra", "Rajmudra", "Rajmudra Pro", "Druv", "Veer"):
                right_col.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5)
                if hw in ("Rajmudra Pro", "Druv"):
                    nak_opts_frame.pack_forget()
                    veer_opts_frame.pack_forget()
                    rajpro_opts_frame.pack(side=tk.TOP, fill=tk.X, expand=False)
                    if hw == "Druv":
                        ch4_chk.config(text="Channel 4 (Temp)")
                    else:
                        ch4_chk.config(text="Channel 4 (Humidity)")
                elif hw == "Veer":
                    nak_opts_frame.pack_forget()
                    rajpro_opts_frame.pack_forget()
                    veer_opts_frame.pack(side=tk.TOP, fill=tk.X, expand=False)
                else:
                    rajpro_opts_frame.pack_forget()
                    veer_opts_frame.pack_forget()
                    nak_opts_frame.pack(side=tk.TOP, fill=tk.X, expand=False)
                    if hw == "Rajmudra":
                        nak_opts_frame.config(text="Rajmudra Options")
                        temp_chk.config(text="T1")
                        hum_chk.config(text="T2")
                    else:
                        nak_opts_frame.config(text="Nakshatra Options")
                        temp_chk.config(text="Temperature")
                        hum_chk.config(text="Humidity")
                update_graph_layout()
            else:
                right_col.pack_forget()
                nak_opts_frame.pack_forget()
                rajpro_opts_frame.pack_forget()
                veer_opts_frame.pack_forget()
                graph_opts_frame.pack_forget()

        ttk.Radiobutton(profile_frame, text="Nakshatra", variable=hardware_profile_var, value="Nakshatra", style="Modal.TRadiobutton", command=toggle_nak_opts).pack(anchor=tk.W, padx=15, pady=4)
        ttk.Radiobutton(profile_frame, text="Rajmudra", variable=hardware_profile_var, value="Rajmudra", style="Modal.TRadiobutton", command=toggle_nak_opts).pack(anchor=tk.W, padx=15, pady=4)
        ttk.Radiobutton(profile_frame, text="Rajmudra Probe", variable=hardware_profile_var, value="Rajmudra Probe", style="Modal.TRadiobutton", command=toggle_nak_opts).pack(anchor=tk.W, padx=15, pady=4)
        ttk.Radiobutton(profile_frame, text="Rajmudra Pro", variable=hardware_profile_var, value="Rajmudra Pro", style="Modal.TRadiobutton", command=toggle_nak_opts).pack(anchor=tk.W, padx=15, pady=4)
        ttk.Radiobutton(profile_frame, text="Druv", variable=hardware_profile_var, value="Druv", style="Modal.TRadiobutton", command=toggle_nak_opts).pack(anchor=tk.W, padx=15, pady=4)
        ttk.Radiobutton(profile_frame, text="Veer", variable=hardware_profile_var, value="Veer", style="Modal.TRadiobutton", command=toggle_nak_opts).pack(anchor=tk.W, padx=15, pady=4)
        ttk.Radiobutton(profile_frame, text="Prithvi", variable=hardware_profile_var, value="Prithvi", style="Modal.TRadiobutton", command=toggle_nak_opts).pack(anchor=tk.W, padx=15, pady=4)

        toggle_nak_opts()
        
        btn_frame = tk.Frame(main_frame, bg=Theme.BG_CARD)
        btn_frame.pack(pady=15)

        def on_generate():
            date_mode = date_mode_var.get()
            try:
                try:
                    from tkcalendar import DateEntry
                except ImportError:
                    DateEntry = None

                if DateEntry and isinstance(start_date_ent, DateEntry):
                    start_d = start_date_ent.get_date().strftime("%Y-%m-%d")
                    end_d = end_date_ent.get_date().strftime("%Y-%m-%d")
                else:
                    start_d = start_date_ent.get().strip()
                    end_d = end_date_ent.get().strip()

                start_str = f"{start_d} {start_time_ent.get().strip()}"
                end_str = f"{end_d} {end_time_ent.get().strip()}"
            except Exception as e:
                self.toast.show(f"Invalid date/time format.", "error")
                return
            hardware_profile = hardware_profile_var.get()
            if hardware_profile == "Nakshatra":
                if not nak_temp_var.get() and not nak_hum_var.get():
                    self.toast.show("Please select at least one option (Temperature or Humidity)", "error")
                    return
                elif nak_temp_var.get() and nak_hum_var.get():
                    pass # Keep as "Nakshatra"
                elif nak_temp_var.get():
                    hardware_profile = "Nakshatra (Temp)"
                elif nak_hum_var.get():
                    hardware_profile = "Nakshatra (Hum)"
            elif hardware_profile == "Rajmudra":
                if not nak_temp_var.get() and not nak_hum_var.get():
                    self.toast.show("Please select at least one option (CHNL 1 or CHNL 2)", "error")
                    return
                elif nak_temp_var.get() and nak_hum_var.get():
                    pass # Keep as "Rajmudra"
                elif nak_temp_var.get():
                    hardware_profile = "Rajmudra (T1)"
                elif nak_hum_var.get():
                    hardware_profile = "Rajmudra (T2)"
            rajpro_channels = (True, True, True, True)
            veer_channels = tuple(True for _ in range(10))
            if hardware_profile in ("Rajmudra Pro", "Druv"):
                if not any([rajpro_ch1_var.get(), rajpro_ch2_var.get(), rajpro_ch3_var.get(), rajpro_ch4_var.get()]):
                    self.toast.show(f"Please select at least one channel for {hardware_profile}", "error")
                    return
                rajpro_channels = (rajpro_ch1_var.get(), rajpro_ch2_var.get(), rajpro_ch3_var.get(), rajpro_ch4_var.get())
            elif hardware_profile == "Veer":
                if not any(v.get() for v in self.veer_ch_vars):
                    self.toast.show(f"Please select at least one channel for {hardware_profile}", "error")
                    return
                veer_channels = tuple(v.get() for v in self.veer_ch_vars)
            export_format = export_format_var.get()
            gl = graph_layout_var.get()
            modal.destroy()
            self._do_generate_report(auto=False, export_format=export_format, date_mode=date_mode, start_date=start_str, end_date=end_str, hardware_profile=hardware_profile, graph_layout=gl, rajpro_channels=rajpro_channels, veer_channels=veer_channels)

        ModernButton(btn_frame, text="Generate", command=on_generate, variant="primary", padx=40).pack(side=tk.LEFT, padx=15)
        ModernButton(btn_frame, text="Cancel", command=modal.destroy, variant="secondary", padx=40).pack(side=tk.LEFT, padx=15)

    def _do_generate_report(self, auto, export_format, date_mode, start_date, end_date, hardware_profile, graph_layout="Combine", rajpro_channels=(True,True,True,True), veer_channels=(True,)*10):
        filtered_records = self.downloaded_records
        if date_mode == "Custom" and start_date and end_date:
            try:
                start_dt = datetime.strptime(start_date, "%Y-%m-%d %H:%M:%S").replace(tzinfo=IST)
                end_dt = datetime.strptime(end_date, "%Y-%m-%d %H:%M:%S").replace(tzinfo=IST)

                filtered_records = []
                for r in self.downloaded_records:
                    dt = datetime.fromtimestamp(r["timestamp"], tz=IST)
                    if start_dt <= dt <= end_dt:
                        filtered_records.append(r)

                if not filtered_records:
                    self.toast.show("No records found in the selected date range.", "error")
                    return
            except ValueError:
                self.toast.show("Invalid date format. Use YYYY-MM-DD HH:MM:SS.", "error")
                return

        try:
            t_low = float(self.t_low_var.get())
            t_high = float(self.t_high_var.get())
            h_low = float(self.h_low_var.get())
            h_high = float(self.h_high_var.get())
        except ValueError:
            t_low = t_high = h_low = h_high = None

        is_rajmudra = "Rajmudra" in hardware_profile
        t1_label = "T1" if is_rajmudra else "Temperature"
        t2_label = "T2" if is_rajmudra else "Humidity"
        t2_unit = "°C" if is_rajmudra else "%RH"

        report_config = {
            "hardware_profile": hardware_profile,
            "graph_layout": graph_layout,
            "device_name": self.device_name_var.get().strip() or "-",
            "make": self.make_var.get().strip() or "-",
            "model": self.model_var.get().strip() or "-",
            "serial_no": self.serial_var.get().strip() or "-",
            "temp_res": self.temp_resolution_var.get(),
            "temp_acc": self.temp_accuracy_var.get(),
            "hum_res": self.hum_resolution_var.get(),
            "hum_acc": self.hum_accuracy_var.get(),
            "t_low": t_low, "t_high": t_high,
            "h_low": h_low, "h_high": h_high,
            "recording_interval": self._fmt_interval(self.interval_var.get()),
            "sending_interval": self._fmt_interval(self.wifi_interval_var.get()),
            "t1_label": t1_label,
            "t2_label": t2_label,
            "t1_unit": "°C",
            "t2_unit": t2_unit,
            "rajpro_channels": rajpro_channels
        }

        meta = {
            "report_title": self.report_title_var.get().strip() or f"{hardware_profile} Report",
            "email": self.report_email_var.get().strip() or "-",
            "generated_at": datetime.now(IST).strftime("%d-%m-%Y %H:%M:%S")
        }

        if export_format == "Excel":
            default_name = f"{meta['report_title'].replace(' ', '_')}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
        else:
            default_name = f"{meta['report_title'].replace(' ', '_')}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"

        if auto:
            out_dir = os.path.join(os.path.expanduser("~"), "PRITHVI_Reports")
            os.makedirs(out_dir, exist_ok=True)
            path = os.path.join(out_dir, default_name)
        else:
            ext = ".xlsx" if export_format == "Excel" else ".pdf"
            filetypes = [("Excel files", "*.xlsx")] if export_format == "Excel" else [("PDF files", "*.pdf")]
            path = filedialog.asksaveasfilename(
                defaultextension=ext, initialfile=default_name,
                filetypes=filetypes
            )
            if not path:
                return

        def _gen_thread():
            success = False
            msg = ""
            if export_format == "Excel":
                try:
                    import openpyxl
                    wb = openpyxl.Workbook()
                    
                    import math
                    import re
                    from openpyxl.styles import Font, PatternFill, Alignment

                    def sanitize_excel_str(val):
                        if isinstance(val, str):
                            # Remove control characters that break XML (e.g., null bytes, etc)
                            return re.sub(r'[\000-\010]|[\013-\014]|[\016-\037]', '', val)
                        return val

                    # Sheet 1: Details
                    ws_details = wb.active
                    ws_details.title = "details"
                    
                    temps = [r["temperature"] for r in filtered_records]
                    hums = [r["humidity"] for r in filtered_records]
                    dt_list = [datetime.fromtimestamp(r["timestamp"], tz=IST) for r in filtered_records]

                    start_dt = dt_list[0].strftime("%d-%m-%Y %H:%M:%S") if dt_list else "-"
                    end_dt = dt_list[-1].strftime("%d-%m-%Y %H:%M:%S") if dt_list else "-"

                    min_t, max_t = (min(temps), max(temps)) if temps else (0, 0)
                    avg_t = sum(temps) / len(temps) if temps else 0

                    min_h, max_h = (min(hums), max(hums)) if hums else (0, 0)
                    avg_h = sum(hums) / len(hums) if hums else 0

                    def calc_mkt(temps_c):
                        if not temps_c: return None
                        R = 0.008314472
                        ea_kjmol = 83.144
                        temps_k = [t + 273.15 for t in temps_c]
                        try:
                            avg_exp = sum(math.exp(-ea_kjmol / (R * T)) for T in temps_k) / len(temps_k)
                            mkt_k = -ea_kjmol / (R * math.log(avg_exp))
                            return mkt_k - 273.15
                        except Exception:
                            return None
                            
                    mkt_t = calc_mkt(temps)
                    mkt_text = f"{mkt_t:.1f} °C" if mkt_t is not None else "-"
                    
                    def calc_std(vals):
                        if not vals: return None
                        mean = sum(vals) / len(vals)
                        variance = sum((x - mean) ** 2 for x in vals) / len(vals)
                        return math.sqrt(variance)

                    std_t = calc_std(temps)
                    std_text = f"{std_t:.1f}" if std_t is not None else "-"

                    t_low = report_config.get("t_low")
                    t_high = report_config.get("t_high")
                    h_low = report_config.get("h_low")
                    h_high = report_config.get("h_high")

                    try:
                        from openpyxl.drawing.image import Image as OpenpyxlImage
                        base_path = getattr(sys, '_MEIPASS', os.path.dirname(os.path.abspath(__file__)))
                        logo_path = os.path.join(base_path, 'assets', 'LOGO1.png')
                        if os.path.exists(logo_path):
                            xl_img = OpenpyxlImage(logo_path)
                            xl_img.width, xl_img.height = 100, 100
                            ws_details.add_image(xl_img, 'A1')
                    except Exception as e:
                        pass

                    _orig_details_append = ws_details.append
                    ws_details.append = lambda row: _orig_details_append([sanitize_excel_str(x) for x in row])

                    ws_details.append(["Report"])
                    ws_details.append([meta.get("report_title", "")])
                    ws_details.append([f"By :- {meta.get('email', '')}    At :- {meta.get('generated_at', '')}"])
                    ws_details.append([])
                    
                    
                    t1_lbl = report_config.get("t1_label", "Temperature")
                    t2_lbl = report_config.get("t2_label", "Humidity")
                    t1_u = report_config.get("t1_unit", "°C")
                    t2_u = report_config.get("t2_unit", "%RH")
                    ws_details.append(["Device Info"])
                    ws_details.append(["Make:", report_config.get("make", ""), "Device Name:", report_config.get("device_name", "")])
                    ws_details.append(["Model:", report_config.get("model", ""), "Serial No:", report_config.get("serial_no", "")])
                    ws_details.append([f"{t1_lbl} ({t1_u}) Resolution:", f"{report_config.get('temp_res', '')} {t1_u}", "Instrument ID:", report_config.get("serial_no", "")])
                    ws_details.append([f"{t1_lbl} ({t1_u}) Accuracy:", f"± {report_config.get('temp_acc', '')} {t1_u}", f"{t2_lbl} ({t2_u}) Resolution:", f"{report_config.get('hum_res', '')} {t2_u}"])
                    ws_details.append([f"{t2_lbl} ({t2_u}) Accuracy:", f"± {report_config.get('hum_acc', '')} {t2_u}", "", ""])
                    ws_details.append([])

                    ws_details.append(["Logger Summary"])
                    ws_details.append(["Start Date & Time:", start_dt, "End Date & Time:", end_dt])
                    ws_details.append(["Sending Interval:", report_config.get('sending_interval', ''), "Recording Interval:", report_config.get('recording_interval', '')])
                    ws_details.append([f"Min-Max {t1_lbl} ({t1_u}):", f"{t_low:.1f} {t1_u} - {t_high:.1f} {t1_u}" if t_low is not None and t_high is not None else "-"])
                    ws_details.append([f"Min-Max {t2_lbl} ({t2_u}):", f"{h_low:.1f} {t2_u} - {h_high:.1f} {t2_u}" if h_low is not None and h_high is not None else "-"])
                    ws_details.append([])

                    ws_details.append(["Observed Report Summary"])
                    ws_details.append([f"Min-Max {t1_lbl} ({t1_u}):", f"{min_t:.1f} {t1_u} - {max_t:.1f} {t1_u}", f"Avg {t1_lbl} ({t1_u}):", f"{avg_t:.1f} {t1_u}"])
                    ws_details.append([f"Min-Max {t2_lbl} ({t2_u}):", f"{min_h:.1f} {t2_u} - {max_h:.1f} {t2_u}", f"Avg {t2_lbl} ({t2_u}):", f"{avg_h:.1f} {t2_u}"])
                    ws_details.append([f"Standard Deviation ({t1_u}):", std_text, f"MKT ({t1_u}):", mkt_text])

                    # Formatting
                    header_fill = PatternFill(start_color="D9D9D9", end_color="D9D9D9", fill_type="solid")
                    bold_font = Font(bold=True)
                    
                    ws_details.column_dimensions['A'].width = 30
                    ws_details.column_dimensions['B'].width = 30
                    ws_details.column_dimensions['C'].width = 30
                    ws_details.column_dimensions['D'].width = 30
                    
                    for i, row in enumerate(ws_details.iter_rows(min_row=1, max_row=ws_details.max_row, min_col=1, max_col=4)):
                        row_idx = i + 1
                        cell_a = row[0]
                        cell_c = row[2]
                        
                        if row_idx == 1:
                            ws_details.merge_cells(start_row=row_idx, start_column=1, end_row=row_idx, end_column=4)
                            cell_a.font = Font(bold=True, size=16)
                            cell_a.alignment = Alignment(horizontal="center", vertical="center")
                            ws_details.row_dimensions[row_idx].height = 70
                            continue
                        elif row_idx == 2:
                            ws_details.merge_cells(start_row=row_idx, start_column=1, end_row=row_idx, end_column=4)
                            cell_a.font = Font(bold=True, size=14)
                            cell_a.alignment = Alignment(horizontal="center", vertical="center")
                            ws_details.row_dimensions[row_idx].height = 25
                            continue
                        elif row_idx == 3:
                            ws_details.merge_cells(start_row=row_idx, start_column=1, end_row=row_idx, end_column=4)
                            cell_a.font = Font(size=10)
                            cell_a.alignment = Alignment(horizontal="right", vertical="center")
                            ws_details.row_dimensions[row_idx].height = 20
                            continue

                        # Apply bold to keys (A and C) if they contain text
                        if cell_a.value: cell_a.font = bold_font
                        if cell_c.value: cell_c.font = bold_font
                        
                        # If it's a heading
                        if cell_a.value in ["Device Info", "Logger Summary", "Observed Report Summary"]:
                            ws_details.merge_cells(start_row=row_idx, start_column=1, end_row=row_idx, end_column=4)
                            cell_a.fill = header_fill
                            cell_a.font = Font(bold=True, size=12)
                            cell_a.alignment = Alignment(horizontal="left", vertical="center")
                            ws_details.row_dimensions[row_idx].height = 25  # Add padding
                        
                    # Sheet 2: Data
                    ws_data = wb.create_sheet(title="data")
                    _orig_data_append = ws_data.append
                    ws_data.append = lambda row: _orig_data_append([sanitize_excel_str(x) for x in row])
                    
                    if hardware_profile in ("Rajmudra Pro", "Druv"):
                        headers = ["Timestamp"]
                        if rajpro_channels[0]: headers.append("Chnl 1 / Temp (°C)")
                        if rajpro_channels[1]: headers.append("Chnl 2 / Temp (°C)")
                        if rajpro_channels[2]: headers.append("Chnl 3 / Temp (°C)")
                        if rajpro_channels[3]: 
                            if hardware_profile == "Druv":
                                headers.append("Chnl 4 / Temp (°C)")
                            else:
                                headers.append("Chnl 4 / Humidity (%)")
                        ws_data.append(headers)
                        for r in filtered_records:
                            dt = datetime.fromtimestamp(r["timestamp"], tz=IST).strftime("%Y-%m-%d %H:%M:%S")
                            row = [dt]
                            if rajpro_channels[0]: row.append(f"{float(r['temperature']):.1f}")
                            if rajpro_channels[1]: row.append(f"{float(r['humidity']):.1f}")
                            if rajpro_channels[2]: row.append(f"{float(r.get('t3', 0)):.1f}")
                            if rajpro_channels[3]: row.append(f"{float(r.get('h4', 0)):.1f}")
                            ws_data.append(row)
                    elif hardware_profile == "Veer":
                        headers = ["Timestamp"]
                        for i in range(10):
                            if veer_channels[i]: headers.append(f"Chnl {i+1} / Temp (°C)")
                        ws_data.append(headers)
                        t_keys = ["temperature", "humidity", "t3", "h4", "t5", "t6", "t7", "t8", "t9", "t10"]
                        for r in filtered_records:
                            dt = datetime.fromtimestamp(r["timestamp"], tz=IST).strftime("%Y-%m-%d %H:%M:%S")
                            row = [dt]
                            for i in range(10):
                                if veer_channels[i]:
                                    row.append(f"{float(r.get(t_keys[i], 0)):.1f}")
                            ws_data.append(row)
                    elif hardware_profile in ("Rajmudra", "Prithvi"):
                        ws_data.append(["Timestamp", "T1 (°C)", "T2 (°C)"])
                        for r in filtered_records:
                            dt = datetime.fromtimestamp(r["timestamp"], tz=IST).strftime("%Y-%m-%d %H:%M:%S")
                            ws_data.append([dt, f"{float(r['temperature']):.1f}", f"{float(r['humidity']):.1f}"])
                    # elif hardware_profile == "Rajmudra Probe":
                        ws_data.append(["Timestamp", "Chnl 1 / Temp (\u00b0C)", "Chnl 2 / Humidity (%)"])
                        for r in filtered_records:
                            dt = datetime.fromtimestamp(r["timestamp"], tz=IST).strftime("%Y-%m-%d %H:%M:%S")
                            ws_data.append([dt, f"{float(r['temperature']):.1f}", f"{float(r['humidity']):.1f}"])
                    elif hardware_profile == "Rajmudra (T1)":
                        ws_data.append(["Timestamp", "T1 (\u00b0C)"])
                        for r in filtered_records:
                            dt = datetime.fromtimestamp(r["timestamp"], tz=IST).strftime("%Y-%m-%d %H:%M:%S")
                            ws_data.append([dt, f"{float(r['temperature']):.1f}"])
                    elif hardware_profile == "Rajmudra (T2)":
                        ws_data.append(["Timestamp", "T2 (\u00b0C)"])
                        for r in filtered_records:
                            dt = datetime.fromtimestamp(r["timestamp"], tz=IST).strftime("%Y-%m-%d %H:%M:%S")
                            ws_data.append([dt, f"{float(r['humidity']):.1f}"])
                    elif hardware_profile == "Nakshatra (Temp)":
                        ws_data.append(["Timestamp", "Temperature (\u00b0C)"])
                        for r in filtered_records:
                            dt = datetime.fromtimestamp(r["timestamp"], tz=IST).strftime("%Y-%m-%d %H:%M:%S")
                            ws_data.append([dt, f"{float(r['temperature']):.1f}"])
                    elif hardware_profile == "Nakshatra (Hum)":
                        ws_data.append(["Timestamp", "Humidity (%)"])
                        for r in filtered_records:
                            dt = datetime.fromtimestamp(r["timestamp"], tz=IST).strftime("%Y-%m-%d %H:%M:%S")
                            ws_data.append([dt, f"{float(r['humidity']):.1f}"])
                    else: # Nakshatra (Both)
                        ws_data.append(["Timestamp", "Temperature (\u00b0C)", "Humidity (%)"])
                        for r in filtered_records:
                            dt = datetime.fromtimestamp(r["timestamp"], tz=IST).strftime("%Y-%m-%d %H:%M:%S")
                            ws_data.append([dt, f"{float(r['temperature']):.1f}", f"{float(r['humidity']):.1f}"])
                            
                    ws_data.column_dimensions['A'].width = 25
                    ws_data.column_dimensions['B'].width = 25
                    ws_data.column_dimensions['C'].width = 25
                    
                    wb.save(path)
                    success = True
                    msg = f"Excel report saved: {os.path.basename(path)}"
                except Exception as e:
                    success = False
                    msg = f"Excel generation failed: {e}"
            else:
                try:
                    generator = PDFReportGenerator(filtered_records, report_config, meta)
                    generator.generate(path)
                    success = True
                    msg = f"PDF report saved: {os.path.basename(path)}"
                except Exception as e:
                    success = False
                    msg = f"Report generation failed: {e}"

            def _on_done():
                if success:
                    self.toast.show(msg, "success")
                    self._append_activity(msg, "success")
                    if not auto and messagebox.askyesno("Report Generated", f"Report saved to:\n{path}\n\nOpen it now?"):
                        try:
                            if sys.platform.startswith("win"):
                                os.startfile(path)
                            elif sys.platform == "darwin":
                                subprocess.Popen(["open", path])
                            else:
                                subprocess.Popen(["xdg-open", path])
                        except Exception as e:
                            self.toast.show(f"Could not open file automatically: {e}", "warning")
                else:
                    self.toast.show(msg, "error")
                    self._append_activity(msg, "error")

            self.root.after(0, _on_done)

        if not auto:
            self.toast.show("Generating report, please wait...", "info")
        threading.Thread(target=_gen_thread, daemon=True).start()

# ============================================================
# Main
# ============================================================
if __name__ == "__main__":
    try:
        from ctypes import windll
        windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass

    try:
        import login
        if login.is_session_valid():
            root = tk.Tk()
            app = TempU03ConfigTool(root)
            root.mainloop()
        else:
            root = tk.Tk()
            app = login.LoginWindow(root)
            root.mainloop()
    except ImportError:
        # Fallback if login.py is missing
        root = tk.Tk()
        app = TempU03ConfigTool(root)
        root.mainloop()