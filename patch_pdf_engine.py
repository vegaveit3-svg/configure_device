import re
import io

with open(r'c:\Users\USER\Documents\pdf\pdf_engine.py', 'r', encoding='utf-8') as f:
    content = f.read()

# 1. Update _make_trend_chart
chart_regex = re.compile(r'    def _make_trend_chart\(.*?\n        return buf', re.DOTALL)
new_chart = """    def _make_trend_chart(self, dt_list, values, label, unit, color_hex, legend_fill, low=None, high=None,
                           values2=None, label2=None, unit2=None, color_hex2=None, legend_fill2=None, low2=None, high2=None, title=None):
        import matplotlib.patches as mpatches
        fig, ax = plt.subplots(figsize=(10.5, 3.2), dpi=160)

        # Primary line plot
        ax.plot(dt_list, values, color=color_hex, linewidth=2.5, linestyle='-')

        candidates = list(values)
        if high is not None:
            candidates.append(high)
        if low is not None:
            candidates.append(low)

        y_top = max(max(candidates) + 5, 25)
        y_bot = min(min(candidates) - 5, 0)
        ax.set_ylim(y_bot, y_top)

        if title:
            ax.set_title(title, loc='left', fontweight='bold', fontsize=12, pad=15)

        # Primary Min/Max threshold lines
        if low is not None:
            ax.axhline(low, color=color_hex, linestyle='--', linewidth=1.5, dashes=(5, 4))
            text_str = f'Min {label} ({unit}): {low:g} {unit}' if label != 'Humidity' else f'Min: {low:g} {unit}'
            ax.annotate(text_str, xy=(dt_list[0], low), xytext=(5, -8),
                        textcoords='offset points', color=color_hex, fontsize=9, fontweight='bold', va='top')
        if high is not None:
            ax.axhline(high, color=color_hex, linestyle='--', linewidth=1.5, dashes=(5, 4))
            text_str = f'Max {label} ({unit}): {high:g} {unit}' if label != 'Humidity' else f'Max: {high:g} {unit}'
            ax.annotate(text_str, xy=(dt_list[0], high), xytext=(5, 6),
                        textcoords='offset points', color=color_hex, fontsize=9, fontweight='bold', va='bottom')

        ax.set_ylabel(f'{label} ({unit})', fontsize=10, fontweight='bold')
        ax.yaxis.grid(True, color='#e0e0e0', linewidth=0.5)
        ax.xaxis.grid(False)

        legend_patches = []
        patch1 = mpatches.Patch(facecolor=legend_fill, edgecolor=color_hex, linewidth=1.5, label=f'{label} ({unit})')
        legend_patches.append(patch1)

        # Secondary line plot
        if values2 is not None:
            if unit2 is None:
                unit2 = unit
            ax2 = ax.twinx()
            ax2.plot(dt_list, values2, color=color_hex2, linewidth=2.0, linestyle='-')
            
            candidates2 = list(values2)
            if high2 is not None:
                candidates2.append(high2)
            if low2 is not None:
                candidates2.append(low2)
            
            y2_top = max(max(candidates2) + 5, 25)
            y2_bot = min(min(candidates2) - 5, 0)
            ax2.set_ylim(y2_bot, y2_top)
            
            ax2.set_ylabel(f'{label2} ({unit2})', fontsize=10, fontweight='bold', rotation=270, labelpad=15)

            if low2 is not None:
                ax2.axhline(low2, color=color_hex2, linestyle='--', linewidth=1.5, dashes=(5, 4))
                ax2.annotate(f'Min {label2} ({unit2}): {low2:g} {unit2}', xy=(dt_list[-1], low2), xytext=(-5, -8),
                           textcoords='offset points', color=color_hex2, fontsize=9, fontweight='bold', ha='right', va='top')
            if high2 is not None:
                ax2.axhline(high2, color=color_hex2, linestyle='--', linewidth=1.5, dashes=(5, 4))
                ax2.annotate(f'Max {label2} ({unit2}): {high2:g} {unit2}', xy=(dt_list[-1], high2), xytext=(-5, 6),
                           textcoords='offset points', color=color_hex2, fontsize=9, fontweight='bold', ha='right', va='bottom')

            patch2 = mpatches.Patch(facecolor=legend_fill2, edgecolor=color_hex2, linewidth=1.5, label=f'{label2} ({unit2})')
            legend_patches.append(patch2)

        ax.set_xlabel('Date & Time', fontsize=10, fontweight='bold')
        ax.tick_params(axis='both', labelsize=9)
        if values2 is not None:
            ax2.tick_params(axis='y', labelsize=9)

        ax.spines['top'].set_visible(False)
        if values2 is None:
            ax.spines['right'].set_visible(False)
        else:
            ax2.spines['top'].set_visible(False)

        locator = mdates.AutoDateLocator(minticks=10, maxticks=20)
        ax.xaxis.set_major_locator(locator)
        ax.xaxis.set_major_formatter(mdates.DateFormatter('%d-%m-%Y %H:%M:%S'))
        fig.autofmt_xdate(rotation=45, ha='right')

        fig.legend(handles=legend_patches, loc='lower center', bbox_to_anchor=(0.5, -0.05), frameon=False, fontsize=9, ncol=len(legend_patches))

        fig.tight_layout(rect=[0, 0.08, 1, 1])
        buf = io.BytesIO()
        fig.savefig(buf, format='png', bbox_inches='tight')
        plt.close(fig)
        buf.seek(0)
        return buf"""

content = chart_regex.sub(new_chart, content)

# 2. Update logger_table and observed_table logic
content = content.replace('is_dual = self.config.get("dual_temperature", True)', 'hw_profile = self.config.get("hardware_profile", "Nakshatra")')

content = content.replace('if is_dual:\n            logger_table = Table(', '''if hw_profile == "Nakshatra" or hw_profile == "Rajmudra":
            logger_table = Table(''')
content = content.replace('else:\n            logger_table = Table([', '''elif hw_profile == "Nakshatra (Temp)":
            logger_table = Table([
                [kv("Start Date &amp; Time:", start_dt), Paragraph(f"<b>Min Set Temperature (&#176;C):</b>{t_range}", label_style)],
                [kv("End Date &amp; Time:", end_dt), ""],
                [Paragraph(f"<b>Sending Interval:</b>{self.config['sending_interval']} mins / <b>Recording Interval:</b>{self.config['recording_interval']} mins", label_style), ""],
            ], colWidths=[190 * mm, 190 * mm])
        else:
            logger_table = Table([''')

content = content.replace('if is_dual:\n            observed_table = Table([', '''if hw_profile == "Nakshatra" or hw_profile == "Rajmudra":
            observed_table = Table([''')
content = content.replace('else:\n            observed_table = Table([', '''elif hw_profile == "Nakshatra (Temp)":
            observed_table = Table([
                [kv("Min Temperature (&#176;C):", f"{min_t:.1f} &#176;C"), kv("Max Temperature (&#176;C):", f"{max_t:.1f} &#176;C")],
                [kv("MKT:", mkt_text), kv("Avg Temperature (&#176;C):", f"{avg_t:.1f} &#176;C")],
            ], colWidths=[190 * mm, 190 * mm])
        elif hw_profile == "Nakshatra (Hum)":
            observed_table = Table([
                [kv("Min Humidity (%RH):", f"{min_h:.1f} %RH"), kv("Max Humidity (%RH):", f"{max_h:.1f} %RH")],
                [kv("Avg Humidity (%RH):", f"{avg_h:.1f} %RH"), ""],
            ], colWidths=[190 * mm, 190 * mm])
        else:
            observed_table = Table([''')

# 3. Update Chart generation blocks
chart_gen_old = '''            is_separate = self.config.get("graph_layout", "Combine") == "Separate"

            if is_dual and is_separate:
                temp_chart = self._make_trend_chart(
                    dt_list, temps, "Temperature", "°C", color_hex="#5E5CE6", legend_fill="#E5E5FA",
                    low=self.config['t_low'], high=self.config['t_high'],
                    title="Temperature (°C)"
                )
                probe_chart = self._make_trend_chart(
                    dt_list, probes, "Temp Probe", "°C", color_hex="#BF5AF2", legend_fill="#F4E6FA",
                    low=self.config['t_low'], high=self.config['t_high'],
                    title="Temp Probe (°C)"
                )
                hum_chart = self._make_trend_chart(
                    dt_list, hums, "Humidity", "%RH", color_hex="#34C759", legend_fill="#E6F9EC",
                    low=self.config['h_low'], high=self.config['h_high'],
                    title="Humidity (%RH)"
                )
                story.append(Image(temp_chart, width=270 * mm, height=135 * mm))
                story.append(PageBreak())
                story.append(Paragraph("Trend (Temp Probe)", ParagraphStyle("TrendTitle", parent=h_style, fontSize=14, textColor=colors.HexColor("#0f172a"), spaceBefore=10, spaceAfter=15)))
                story.append(Image(probe_chart, width=270 * mm, height=135 * mm))
                story.append(PageBreak())
                story.append(Paragraph("Trend (Humidity)", ParagraphStyle("TrendTitle", parent=h_style, fontSize=14, textColor=colors.HexColor("#0f172a"), spaceBefore=10, spaceAfter=15)))
                story.append(Image(hum_chart, width=270 * mm, height=135 * mm))
            else:
                if is_dual:
                    temp_chart = self._make_trend_chart(
                        dt_list, temps, "Temperature", "°C", color_hex="#5E5CE6", legend_fill="#E5E5FA",
                        low=self.config['t_low'], high=self.config['t_high'],
                        values2=probes, label2="Temp Probe", color_hex2="#BF5AF2", legend_fill2="#F4E6FA",
                        title="Temperature (°C) - Temp Probe (°C)"
                    )
                else:
                    temp_chart = self._make_trend_chart(
                        dt_list, temps, "Temperature", "°C", color_hex="#5E5CE6", legend_fill="#E5E5FA",
                        low=self.config['t_low'], high=self.config['t_high'],
                        title="Temperature (°C)"
                    )
                hum_chart = self._make_trend_chart(
                    dt_list, hums, "Humidity", "%RH", color_hex="#34C759", legend_fill="#E6F9EC",
                    low=self.config['h_low'], high=self.config['h_high'],
                    title="Humidity (%RH)"
                )
                story.append(Image(temp_chart, width=270 * mm, height=135 * mm))
                story.append(PageBreak())
                story.append(Paragraph("Trend (Humidity)", ParagraphStyle("TrendTitle", parent=h_style, fontSize=14, textColor=colors.HexColor("#0f172a"), spaceBefore=10, spaceAfter=15)))
                story.append(Image(hum_chart, width=270 * mm, height=135 * mm))'''

chart_gen_new = '''            is_separate = self.config.get("graph_layout", "Combine") == "Separate"
            
            if hw_profile == "Nakshatra (Temp)":
                temp_chart = self._make_trend_chart(
                    dt_list, temps, "Temperature", "°C", color_hex="#5E5CE6", legend_fill="#E5E5FA",
                    low=self.config['t_low'], high=self.config['t_high'],
                    title="Temperature (°C)"
                )
                story.append(Image(temp_chart, width=270 * mm, height=135 * mm))
            elif hw_profile == "Nakshatra (Hum)":
                hum_chart = self._make_trend_chart(
                    dt_list, hums, "Humidity", "%RH", color_hex="#34C759", legend_fill="#E6F9EC",
                    low=self.config['h_low'], high=self.config['h_high'],
                    title="Humidity (%RH)"
                )
                story.append(Image(hum_chart, width=270 * mm, height=135 * mm))
            else:
                if is_separate:
                    temp_chart = self._make_trend_chart(
                        dt_list, temps, "Temperature", "°C", color_hex="#5E5CE6", legend_fill="#E5E5FA",
                        low=self.config['t_low'], high=self.config['t_high'],
                        title="Temperature (°C)"
                    )
                    hum_chart = self._make_trend_chart(
                        dt_list, hums, "Humidity", "%RH", color_hex="#34C759", legend_fill="#E6F9EC",
                        low=self.config['h_low'], high=self.config['h_high'],
                        title="Humidity (%RH)"
                    )
                    story.append(Image(temp_chart, width=270 * mm, height=135 * mm))
                    story.append(PageBreak())
                    story.append(Paragraph("Trend (Humidity)", ParagraphStyle("TrendTitle", parent=h_style, fontSize=14, textColor=colors.HexColor("#0f172a"), spaceBefore=10, spaceAfter=15)))
                    story.append(Image(hum_chart, width=270 * mm, height=135 * mm))
                else:
                    # Combine Temp and Hum
                    comb_chart = self._make_trend_chart(
                        dt_list, temps, "Temperature", "°C", color_hex="#5E5CE6", legend_fill="#E5E5FA",
                        low=self.config['t_low'], high=self.config['t_high'],
                        values2=hums, label2="Humidity", unit2="%RH", color_hex2="#34C759", legend_fill2="#E6F9EC",
                        low2=self.config['h_low'], high2=self.config['h_high'],
                        title="Temperature (°C) & Humidity (%RH)"
                    )
                    story.append(Image(comb_chart, width=270 * mm, height=135 * mm))'''
content = content.replace(chart_gen_old, chart_gen_new)

# 4. Update Data Table layout logic
table_old = '''                if is_dual:
                    header_group = ["Date", "Time", "°C", "%RH", "°C\\n(Probe)"]
                    num_cols_per_block = 5
                    col_widths = [18*mm, 16*mm, 11.75*mm, 11.75*mm, 11.75*mm] * current_cols
                else:
                    header_group = ["Date", "Time", "°C", "%RH"]
                    num_cols_per_block = 4
                    col_widths = [21*mm, 16.25*mm, 16*mm, 16*mm] * current_cols'''

table_new = '''                if hw_profile == "Nakshatra (Temp)":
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

content = content.replace(table_old, table_new)

row_old = '''                            if is_dual:
                                row.extend([
                                    dt_obj.strftime("%m/%d/%Y"),
                                    dt_obj.strftime("%H:%M:%S"),
                                    f"{rec['temperature']:.1f}",
                                    f"{rec['humidity']:.1f}",
                                    f"{rec.get('probe', rec['temperature']):.1f}"
                                ])
                            else:
                                row.extend([
                                    dt_obj.strftime("%m/%d/%Y"),
                                    dt_obj.strftime("%H:%M:%S"),
                                    f"{rec['temperature']:.1f}",
                                    f"{rec['humidity']:.1f}"
                                ])'''

row_new = '''                            if hw_profile == "Nakshatra (Temp)":
                                row.extend([
                                    dt_obj.strftime("%m/%d/%Y"),
                                    dt_obj.strftime("%H:%M:%S"),
                                    f"{rec['temperature']:.1f}"
                                ])
                            elif hw_profile == "Nakshatra (Hum)":
                                row.extend([
                                    dt_obj.strftime("%m/%d/%Y"),
                                    dt_obj.strftime("%H:%M:%S"),
                                    f"{rec['humidity']:.1f}"
                                ])
                            else:
                                row.extend([
                                    dt_obj.strftime("%m/%d/%Y"),
                                    dt_obj.strftime("%H:%M:%S"),
                                    f"{rec['temperature']:.1f}",
                                    f"{rec['humidity']:.1f}"
                                ])'''

content = content.replace(row_old, row_new)

# 5. Fix page count calculation
page_old = '''        total_pages = 1
        if dt_list:
            is_dual = self.config.get("dual_temperature", False)
            is_separate = self.config.get("graph_layout", "Combine") == "Separate"
            if is_dual and is_separate:
                total_pages += 3
            else:
                total_pages += 2

            ROWS_PER_PAGE_T = 42
            COLS_T = 4
            RECORDS_PER_PAGE_T = ROWS_PER_PAGE_T * COLS_T
            total_pages += math.ceil(len(self.records) / RECORDS_PER_PAGE_T)'''

page_new = '''        total_pages = 1
        if dt_list:
            hw_profile = self.config.get("hardware_profile", "Nakshatra")
            is_separate = self.config.get("graph_layout", "Combine") == "Separate"
            
            if hw_profile == "Nakshatra (Temp)" or hw_profile == "Nakshatra (Hum)":
                total_pages += 1
            elif is_separate:
                total_pages += 2
            else:
                total_pages += 1

            ROWS_PER_PAGE_T = 42
            COLS_T = 4
            RECORDS_PER_PAGE_T = ROWS_PER_PAGE_T * COLS_T
            total_pages += math.ceil(len(self.records) / RECORDS_PER_PAGE_T)'''
            
content = content.replace(page_old, page_new)

with open(r'c:\Users\USER\Documents\pdf\pdf_engine.py', 'w', encoding='utf-8') as f:
    f.write(content)
print("Patch applied successfully.")
