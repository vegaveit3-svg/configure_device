import re

with open('config_tool.py', 'r', encoding='utf-8') as f:
    content = f.read()

# 1. Device combo list
content = content.replace(
    'self.device_combo["values"] = ["Select Device", "Nakshatra", "Rajmudra", "Rajmudra Probe"]',
    'self.device_combo["values"] = ["Select Device", "Nakshatra", "Rajmudra", "Rajmudra Probe", "Prithvi"]'
)

# 2. UI headings
content = content.replace(
    'if device == "Rajmudra":',
    'if device in ("Rajmudra", "Prithvi"):'
)

# 3. size, format, unpacking
content = content.replace(
    'if device in ("Rajmudra", "Rajmudra Probe"):',
    'if device in ("Rajmudra", "Rajmudra Probe", "Prithvi"):'
)

# 4. _download_data_inner parsing loop modifications
content = content.replace(
    '            idx = 0\n            if device in ("Rajmudra", "Rajmudra Probe", "Prithvi"):\n                # Rajmudra format: 16 bytes <IIhhhh',
    '            idx = 0\n            if device in ("Rajmudra", "Rajmudra Probe", "Prithvi"):\n                if device == "Prithvi":\n                    idx = 70\n                # Rajmudra format: 16 bytes <IIhhhh'
)

# 5. Radio buttons for config modal
old_radio = 'ttk.Radiobutton(profile_frame, text="Rajmudra Probe", variable=hardware_profile_var, \nvalue="Rajmudra Probe", style="Modal.TRadiobutton", command=toggle_nak_opts).pack(anchor=tk.W, padx=15, pady=4)'
new_radio = 'ttk.Radiobutton(profile_frame, text="Rajmudra Probe", variable=hardware_profile_var, \nvalue="Rajmudra Probe", style="Modal.TRadiobutton", command=toggle_nak_opts).pack(anchor=tk.W, padx=15, pady=4)\n        ttk.Radiobutton(profile_frame, text="Prithvi", variable=hardware_profile_var, \nvalue="Prithvi", style="Modal.TRadiobutton", command=toggle_nak_opts).pack(anchor=tk.W, padx=15, pady=4)'
content = content.replace(old_radio, new_radio)

# 6. Report generation
content = content.replace(
    'if hardware_profile == "Rajmudra":',
    'if hardware_profile in ("Rajmudra", "Prithvi"):'
)

with open('config_tool.py', 'w', encoding='utf-8') as f:
    f.write(content)

print("Replaced successfully")
