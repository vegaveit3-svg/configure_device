import re

with open(r'c:\Users\USER\Documents\pdf\pdf_engine.py', 'r', encoding='utf-8') as f:
    content = f.read()

# 1. Change PAGE_SIZE to portrait
content = content.replace('PAGE_SIZE = landscape(A4)', 'PAGE_SIZE = A4')

# 2. Update figsize in _make_trend_chart
content = content.replace('figsize=(10.5, 3.2)', 'figsize=(7.5, 3.2)')

# 3. Update summary table widths
content = content.replace('colWidths=[138 * mm, 138 * mm]', 'colWidths=[95 * mm, 95 * mm]')

# 4. Update Image widths and heights
content = content.replace('width=270 * mm, height=135 * mm', 'width=190 * mm, height=100 * mm')
content = content.replace('width=270 * mm, height=65 * mm', 'width=190 * mm, height=75 * mm')

# 5. Update data table COLS and ROWS_PER_PAGE
data_table_old = '''        if dt_list:
            ROWS_PER_PAGE = 42
            COLS = 4'''
data_table_new = '''        if dt_list:
            ROWS_PER_PAGE = 45
            COLS = 1'''
content = content.replace(data_table_old, data_table_new)

# 6. Update data table col_widths
col_widths_old = '''                if hw_profile == "Nakshatra (Temp)":
                    header_group = ["Date", "Time", "°C"]
                    num_cols_per_block = 3
                    col_widths = [34*mm, 28*mm, 28*mm] * current_cols
                elif hw_profile == "Nakshatra (Hum)":
                    header_group = ["Date", "Time", "%RH"]
                    num_cols_per_block = 3
                    col_widths = [34*mm, 28*mm, 28*mm] * current_cols
                else:
                    header_group = ["Date", "Time", "°C", "%RH"]
                    num_cols_per_block = 4
                    col_widths = [21*mm, 16.25*mm, 16*mm, 16*mm] * current_cols'''

col_widths_new = '''                if hw_profile == "Nakshatra (Temp)":
                    header_group = ["Date", "Time", "°C"]
                    num_cols_per_block = 3
                    col_widths = [70*mm, 60*mm, 60*mm] * current_cols
                elif hw_profile == "Nakshatra (Hum)":
                    header_group = ["Date", "Time", "%RH"]
                    num_cols_per_block = 3
                    col_widths = [70*mm, 60*mm, 60*mm] * current_cols
                else:
                    header_group = ["Date", "Time", "°C", "%RH"]
                    num_cols_per_block = 4
                    col_widths = [55*mm, 45*mm, 45*mm, 45*mm] * current_cols'''

# Handle encoding quirks with degrees symbol if any
# It's safer to just regex replace the specific col_widths line
col1 = re.compile(r'col_widths = \[34\*mm, 28\*mm, 28\*mm\] \* current_cols')
content = col1.sub('col_widths = [70*mm, 60*mm, 60*mm] * current_cols', content)
col2 = re.compile(r'col_widths = \[21\*mm, 16.25\*mm, 16\*mm, 16\*mm\] \* current_cols')
content = col2.sub('col_widths = [55*mm, 45*mm, 45*mm, 45*mm] * current_cols', content)

# 7. Update total_pages calculation
page_calc_old = '''            ROWS_PER_PAGE_T = 42
            COLS_T = 4'''
page_calc_new = '''            ROWS_PER_PAGE_T = 45
            COLS_T = 1'''
content = content.replace(page_calc_old, page_calc_new)

with open(r'c:\Users\USER\Documents\pdf\pdf_engine.py', 'w', encoding='utf-8') as f:
    f.write(content)
print("Patch 3 applied successfully.")
