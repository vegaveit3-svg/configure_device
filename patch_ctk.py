import re

with open('config_tool.py', 'r', encoding='utf-8') as f:
    content = f.read()

wrapper_code = """
import customtkinter as ctk

ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

class CTkFrameWrapper(ctk.CTkFrame):
    def __init__(self, master=None, **kwargs):
        if 'bg' in kwargs: kwargs['fg_color'] = kwargs.pop('bg')
        kwargs.pop('highlightbackground', None)
        kwargs.pop('highlightthickness', None)
        kwargs.pop('relief', None)
        kwargs.pop('borderwidth', None)
        kwargs.pop('bd', None)
        kwargs.pop('padx', None)
        kwargs.pop('pady', None)
        super().__init__(master, **kwargs)

class CTkLabelWrapper(ctk.CTkLabel):
    def __init__(self, master=None, **kwargs):
        if 'bg' in kwargs: kwargs['fg_color'] = kwargs.pop('bg')
        if 'fg' in kwargs: kwargs['text_color'] = kwargs.pop('fg')
        kwargs.pop('padx', None)
        kwargs.pop('pady', None)
        if 'font' in kwargs:
            font_val = kwargs['font']
            if isinstance(font_val, tuple) and len(font_val) >= 2:
                pass
        super().__init__(master, **kwargs)

class CTkButtonWrapper(ctk.CTkButton):
    def __init__(self, master=None, **kwargs):
        if 'bg' in kwargs: kwargs['fg_color'] = kwargs.pop('bg')
        if 'fg' in kwargs: kwargs['text_color'] = kwargs.pop('fg')
        if 'activebackground' in kwargs: kwargs['hover_color'] = kwargs.pop('activebackground')
        kwargs.pop('activeforeground', None)
        kwargs.pop('relief', None)
        kwargs.pop('borderwidth', None)
        kwargs.pop('bd', None)
        kwargs.pop('padx', None)
        kwargs.pop('pady', None)
        super().__init__(master, **kwargs)

class CTkEntryWrapper(ctk.CTkEntry):
    def __init__(self, master=None, **kwargs):
        if 'bg' in kwargs: kwargs['fg_color'] = kwargs.pop('bg')
        if 'fg' in kwargs: kwargs['text_color'] = kwargs.pop('fg')
        kwargs.pop('insertbackground', None)
        kwargs.pop('selectbackground', None)
        kwargs.pop('relief', None)
        kwargs.pop('borderwidth', None)
        kwargs.pop('highlightthickness', None)
        kwargs.pop('bd', None)
        super().__init__(master, **kwargs)

class CTkComboBoxWrapper(ctk.CTkComboBox):
    def __init__(self, master=None, **kwargs):
        if 'values' in kwargs:
            kwargs['values'] = list(kwargs['values'])
        kwargs.pop('state', None)
        kwargs.pop('font', None)
        super().__init__(master, **kwargs)
"""

content = content.replace("from datetime import datetime, timezone, timedelta", "from datetime import datetime, timezone, timedelta\n" + wrapper_code)

# Replace instances safely
content = re.sub(r'\btk\.Frame\b', 'CTkFrameWrapper', content)
content = re.sub(r'\btk\.Label\b', 'CTkLabelWrapper', content)
content = re.sub(r'\btk\.Button\b', 'CTkButtonWrapper', content)
content = re.sub(r'\btk\.Entry\b', 'CTkEntryWrapper', content)
content = re.sub(r'\bttk\.Combobox\b', 'CTkComboBoxWrapper', content)
content = re.sub(r'\btk\.Tk\(\)', 'ctk.CTk()', content)
content = re.sub(r'\bttk\.Label\b', 'CTkLabelWrapper', content)
content = re.sub(r'\bttk\.Button\b', 'CTkButtonWrapper', content)
content = re.sub(r'\bttk\.Entry\b', 'CTkEntryWrapper', content)
content = re.sub(r'\bttk\.Frame\b', 'CTkFrameWrapper', content)

with open('config_tool_ctk.py', 'w', encoding='utf-8') as f:
    f.write(content)

print("Created config_tool_ctk.py")
