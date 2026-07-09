import sys
import re

path = r'c:\Users\USER\Documents\pdf\pdf_engine.py'
with open(path, 'r', encoding='utf-8') as f:
    content = f.read()

# Setup defaults for labels if they don't exist
content = content.replace(
    '        hw_profile = self.config.get("hardware_profile", "Nakshatra")',
    '        hw_profile = self.config.get("hardware_profile", "Nakshatra")\n'
    '        t1_lbl = self.config.get("t1_label", "Temperature")\n'
    '        t2_lbl = self.config.get("t2_label", "Humidity")\n'
    '        t1_u = self.config.get("t1_unit", "&#176;C")\n'
    '        t2_u = self.config.get("t2_unit", "%RH")\n'
    '        if t1_u == "°C": t1_u = "&#176;C"\n'
    '        if t2_u == "°C": t2_u = "&#176;C"\n'
    '        t1_u_text = self.config.get("t1_unit", "°C")\n'
    '        t2_u_text = self.config.get("t2_unit", "%RH")'
)

# Device Info
content = content.replace('"Temperature (&#176;C) Resolution:"', 'f"{t1_lbl} ({t1_u}) Resolution:"')
content = content.replace('"Temperature (&#176;C) Accuracy:"', 'f"{t1_lbl} ({t1_u}) Accuracy:"')
content = content.replace('"Humidity (%RH) Resolution:"', 'f"{t2_lbl} ({t2_u}) Resolution:"')
content = content.replace('"Humidity (%RH) Accuracy:"', 'f"{t2_lbl} ({t2_u}) Accuracy:"')

# Logger summary ranges
content = content.replace('f"{t_low:.1f} &#176;C / <b>Max Set Temperature (&#176;C):</b>{t_high:.1f} &#176;C"', 'f"{t_low:.1f} {t1_u} / <b>Max Set {t1_lbl} ({t1_u}):</b>{t_high:.1f} {t1_u}"')
content = content.replace('f"{h_low:.1f} %RH / <b>Max Set Humidity (%RH):</b>{h_high:.1f} %RH"', 'f"{h_low:.1f} {t2_u} / <b>Max Set {t2_lbl} ({t2_u}):</b>{h_high:.1f} {t2_u}"')

content = content.replace('"Min-Max Temperature:"', 'f"Min-Max {t1_lbl}:"')
content = content.replace('f"{t_low:.1f} &#176;C - {t_high:.1f} &#176;C"', 'f"{t_low:.1f} {t1_u} - {t_high:.1f} {t1_u}"')
content = content.replace('"Min-Max Humidity:"', 'f"Min-Max {t2_lbl}:"')
content = content.replace('f"{h_low:.1f} %RH - {h_high:.1f} %RH"', 'f"{h_low:.1f} {t2_u} - {h_high:.1f} {t2_u}"')

# Observed report summary
content = content.replace('f"{mkt_t:.1f} &#176;C"', 'f"{mkt_t:.1f} {t1_u}"')
content = content.replace('f"{mkt_p:.1f} &#176;C"', 'f"{mkt_p:.1f} {t1_u}"')
content = content.replace('"Min - Max Temperature (&#176;C):"', 'f"Min - Max {t1_lbl} ({t1_u}):"')
content = content.replace('"Avg Temperature (&#176;C):"', 'f"Avg {t1_lbl} ({t1_u}):"')
content = content.replace('f"{min_t:.1f} &#176;C - {max_t:.1f} &#176;C"', 'f"{min_t:.1f} {t1_u} - {max_t:.1f} {t1_u}"')
content = content.replace('f"{avg_t:.1f} &#176;C"', 'f"{avg_t:.1f} {t1_u}"')
content = content.replace('"Min - Max Humidity (%RH):"', 'f"Min - Max {t2_lbl} ({t2_u}):"')
content = content.replace('"Avg Humidity (%RH):"', 'f"Avg {t2_lbl} ({t2_u}):"')
content = content.replace('f"{min_h:.1f} %RH - {max_h:.1f} %RH"', 'f"{min_h:.1f} {t2_u} - {max_h:.1f} {t2_u}"')
content = content.replace('f"{avg_h:.1f} %RH"', 'f"{avg_h:.1f} {t2_u}"')
content = content.replace('"Standard Deviation (&#176;C):"', 'f"Standard Deviation ({t1_u}):"')
content = content.replace('"MKT (&#176;C):"', 'f"MKT ({t1_u}):"')

# Charts
content = content.replace('"Trend (Humidity)"', 'f"Trend ({t2_lbl})"')

content = content.replace('"Temperature", "°C"', 't1_lbl, t1_u_text')
content = content.replace('title="Temperature (°C)"', 'title=f"{t1_lbl} ({t1_u_text})"')
content = content.replace('"Humidity", "%RH"', 't2_lbl, t2_u_text')
content = content.replace('title="Humidity (%RH)"', 'title=f"{t2_lbl} ({t2_u_text})"')
content = content.replace('label2="Humidity", unit2="%RH"', 'label2=t2_lbl, unit2=t2_u_text')
content = content.replace('title="Temperature (°C) & Humidity (%RH)"', 'title=f"{t1_lbl} ({t1_u_text}) & {t2_lbl} ({t2_u_text})"')

# Table headers
content = content.replace('"Temperature & Humidity Table"', 'f"{t1_lbl} & {t2_lbl} Table"')
content = content.replace('["Date", "Time", "°C"]', '["Date", "Time", t1_u_text]')
content = content.replace('["Date", "Time", "%RH"]', '["Date", "Time", t2_u_text]')
content = content.replace('["Date", "Time", "°C", "%RH"]', '["Date", "Time", t1_u_text, t2_u_text]')

with open(path, 'w', encoding='utf-8') as f:
    f.write(content)

print("Patch complete.")
