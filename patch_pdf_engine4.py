import os

path = r'c:\Users\USER\Documents\pdf\pdf_engine.py'
with open(path, 'r', encoding='utf-8') as f:
    content = f.read()

# Replace Nakshatra (Temp)
content = content.replace(
    'hw_profile == "Nakshatra (Temp)"',
    'hw_profile in ("Nakshatra (Temp)", "Rajmudra (CHNL 1)")'
)

# Replace Nakshatra (Hum) where it explicitly exists
content = content.replace(
    'hw_profile == "Nakshatra (Hum)"',
    'hw_profile in ("Nakshatra (Hum)", "Rajmudra (CHNL 2)")'
)

# For the 'else: # Nakshatra (Hum)' cases
content = content.replace(
    'else: # Nakshatra (Hum)',
    'elif hw_profile in ("Nakshatra (Hum)", "Rajmudra (CHNL 2)"): # Nakshatra (Hum)'
)

# For the 'else:' cases without comment in some places (like line 250 and 368)
content = content.replace(
    '            ], colWidths=[120 * mm, 70 * mm])\n        else:\n            logger_table = Table([',
    '            ], colWidths=[120 * mm, 70 * mm])\n        elif hw_profile in ("Nakshatra (Hum)", "Rajmudra (CHNL 2)"):\n            logger_table = Table(['
)
content = content.replace(
    '                elif hw_profile == "Nakshatra (Hum)":\n                    header_group = ["Date", "Time", "%RH"]\n                    num_cols_per_block = 3\n                    col_widths = [18*mm, 15*mm, 14.5*mm] * current_cols\n                else:\n                    header_group = ["Date", "Time", "°C", "%RH"]',
    '                elif hw_profile in ("Nakshatra (Hum)", "Rajmudra (CHNL 2)"):\n                    header_group = ["Date", "Time", "%RH"]\n                    num_cols_per_block = 3\n                    col_widths = [18*mm, 15*mm, 14.5*mm] * current_cols\n                else:\n                    header_group = ["Date", "Time", "°C", "%RH"]'
)

with open(path, 'w', encoding='utf-8') as f:
    f.write(content)

print('Patch applied successfully')
