import re

with open('config_tool.py', 'r', encoding='utf-8') as f:
    content = f.read()

# 1. Revert device combo list
content = content.replace(
    'self.device_combo["values"] = ["Select Device", "Nakshatra", "Rajmudra", "Rajmudra Probe", "Prithvi"]',
    'self.device_combo["values"] = ["Select Device", "Nakshatra", "Rajmudra", "Rajmudra Probe"]'
)

# 2. Revert UI headings
content = content.replace(
    'if device in ("Rajmudra", "Prithvi"):',
    'if device == "Rajmudra":'
)

# 3. Revert size, format, unpacking
content = content.replace(
    'if device in ("Rajmudra", "Rajmudra Probe", "Prithvi"):',
    'if device in ("Rajmudra", "Rajmudra Probe"):'
)

# 4. Modify command logic for Rajmudra
# old: cmd = b"DUMP_DATA\r\n" if device in ("Rajmudra", "Rajmudra Probe") else b"GET_DATA\n"
# new: cmd = b"GET_DATA\n"  # Rajmudra now uses GET_DATA too!
content = content.replace(
    'cmd = b"DUMP_DATA\\r\\n" if device in ("Rajmudra", "Rajmudra Probe") else b"GET_DATA\\n"',
    'cmd = b"GET_DATA\\n"'
)

# 5. Modify _download_data_inner parsing loop for Rajmudra (skip 70 bytes)
old_parse = '''            idx = 0
            if device in ("Rajmudra", "Rajmudra Probe"):
                if device == "Prithvi":
                    idx = 70
                # Rajmudra format: 16 bytes <IIhhhh'''
new_parse = '''            idx = 0
            if device in ("Rajmudra", "Rajmudra Probe"):
                # Prithvi/Rajmudra new firmware sends 70-byte config before records
                idx = 70
                # Rajmudra format: 16 bytes <IIhhhh'''
content = content.replace(old_parse, new_parse)

# Wait, my previous replacement was:
old_parse_actual = '''            idx = 0
            if device in ("Rajmudra", "Rajmudra Probe", "Prithvi"):
                if device == "Prithvi":
                    idx = 70
                # Rajmudra format: 16 bytes <IIhhhh'''
new_parse_actual = '''            idx = 0
            if device in ("Rajmudra", "Rajmudra Probe"):
                idx = 70 # Firmware now sends 70-byte Config before data
                # Rajmudra format: 16 bytes <IIhhhh'''
content = content.replace(old_parse_actual, new_parse_actual)

# Revert record loop condition
content = content.replace(
    'if device in ("Rajmudra", "Prithvi"):',
    'if device == "Rajmudra":'
)

# 6. Revert radio buttons
old_radio = 'ttk.Radiobutton(profile_frame, text="Rajmudra Probe", variable=hardware_profile_var, \nvalue="Rajmudra Probe", style="Modal.TRadiobutton", command=toggle_nak_opts).pack(anchor=tk.W, padx=15, pady=4)\n        ttk.Radiobutton(profile_frame, text="Prithvi", variable=hardware_profile_var, \nvalue="Prithvi", style="Modal.TRadiobutton", command=toggle_nak_opts).pack(anchor=tk.W, padx=15, pady=4)'
new_radio = 'ttk.Radiobutton(profile_frame, text="Rajmudra Probe", variable=hardware_profile_var, \nvalue="Rajmudra Probe", style="Modal.TRadiobutton", command=toggle_nak_opts).pack(anchor=tk.W, padx=15, pady=4)'
content = content.replace(old_radio, new_radio)

with open('config_tool.py', 'w', encoding='utf-8') as f:
    f.write(content)

print("Rajmudra fix applied.")
