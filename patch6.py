import sys

path = r'c:\Users\USER\Documents\pdf\config_tool.py'
with open(path, 'r', encoding='utf-8') as f:
    content = f.read()

# Lines to replace in config_tool.py Excel generation
old_lines = [
    'ws_details.append(["Temperature (°C) Resolution:", f"{report_config.get(\'temp_res\', \'\')} °C", "Instrument ID:", report_config.get("serial_no", "")])',
    'ws_details.append(["Temperature (°C) Accuracy:", f"± {report_config.get(\'temp_acc\', \'\')} °C", "Humidity (%RH) Resolution:", f"{report_config.get(\'hum_res\', \'\')} %RH"])',
    'ws_details.append(["Humidity (%RH) Accuracy:", f"± {report_config.get(\'hum_acc\', \'\')} %RH", "", ""])',
    'ws_details.append(["Min-Max Temperature (°C):", f"{t_low:.1f} °C - {t_high:.1f} °C" if t_low is not None and t_high is not None else "-"])',
    'ws_details.append(["Min-Max Humidity (%RH):", f"{h_low:.1f} %RH - {h_high:.1f} %RH" if h_low is not None and h_high is not None else "-"])',
    'ws_details.append(["Min-Max Temperature (°C):", f"{min_t:.1f} °C - {max_t:.1f} °C", "Avg Temperature (°C):", f"{avg_t:.1f} °C"])',
    'ws_details.append(["Min-Max Humidity (%RH):", f"{min_h:.1f} %RH - {max_h:.1f} %RH", "Avg Humidity (%RH):", f"{avg_h:.1f} %RH"])',
    'ws_details.append(["Standard Deviation (°C):", std_text, "MKT (°C):", mkt_text])'
]

# We setup helper variables right before the append calls
setup_vars = """
                    t1_lbl = report_config.get("t1_label", "Temperature")
                    t2_lbl = report_config.get("t2_label", "Humidity")
                    t1_u = report_config.get("t1_unit", "°C")
                    t2_u = report_config.get("t2_unit", "%RH")
"""

new_lines = [
    'ws_details.append([f"{t1_lbl} ({t1_u}) Resolution:", f"{report_config.get(\'temp_res\', \'\')} {t1_u}", "Instrument ID:", report_config.get("serial_no", "")])',
    'ws_details.append([f"{t1_lbl} ({t1_u}) Accuracy:", f"± {report_config.get(\'temp_acc\', \'\')} {t1_u}", f"{t2_lbl} ({t2_u}) Resolution:", f"{report_config.get(\'hum_res\', \'\')} {t2_u}"])',
    'ws_details.append([f"{t2_lbl} ({t2_u}) Accuracy:", f"± {report_config.get(\'hum_acc\', \'\')} {t2_u}", "", ""])',
    'ws_details.append([f"Min-Max {t1_lbl} ({t1_u}):", f"{t_low:.1f} {t1_u} - {t_high:.1f} {t1_u}" if t_low is not None and t_high is not None else "-"])',
    'ws_details.append([f"Min-Max {t2_lbl} ({t2_u}):", f"{h_low:.1f} {t2_u} - {h_high:.1f} {t2_u}" if h_low is not None and h_high is not None else "-"])',
    'ws_details.append([f"Min-Max {t1_lbl} ({t1_u}):", f"{min_t:.1f} {t1_u} - {max_t:.1f} {t1_u}", f"Avg {t1_lbl} ({t1_u}):", f"{avg_t:.1f} {t1_u}"])',
    'ws_details.append([f"Min-Max {t2_lbl} ({t2_u}):", f"{min_h:.1f} {t2_u} - {max_h:.1f} {t2_u}", f"Avg {t2_lbl} ({t2_u}):", f"{avg_h:.1f} {t2_u}"])',
    'ws_details.append([f"Standard Deviation ({t1_u}):", std_text, f"MKT ({t1_u}):", mkt_text])'
]

# Before applying replacements, we need to inject the setup variables
insertion_point = 'ws_details.append(["Device Info"])'
content = content.replace(insertion_point, setup_vars + insertion_point)

for old, new in zip(old_lines, new_lines):
    if old not in content:
        print(f"Warning: Could not find line: {old}")
    content = content.replace(old, new)

with open(path, 'w', encoding='utf-8') as f:
    f.write(content)

print("Patch complete.")
