import re

with open(r'c:\Users\USER\Documents\pdf\pdf_engine.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Fix 1: Restore 2-column layout for device_table
device_old = '''        device_table = Table([
            [kv("Make:", self.config['make'])],
            [kv("Device Name:", self.config['device_name'])],
            [kv("Model:", self.config['model'])],
            [kv("Serial No:", self.config['serial_no'])],
            [kv("Instrument ID:", self.config['serial_no'])],
            [kv("Temperature (&#176;C) Resolution:", f"{self.config['temp_res']} &#176;C")],
            [kv("Temperature (&#176;C) Accuracy:", f"&#177; {self.config['temp_acc']} &#176;C")],
            [kv("Humidity (%RH) Resolution:", f"{self.config['hum_res']} %RH")],
            [kv("Humidity (%RH) Accuracy:", f"&#177; {self.config.get('hum_acc', 3)} %RH")],
        ], colWidths=[190 * mm])'''

device_new = '''        device_table = Table([
            [kv("Make:", self.config['make']), kv("Device Name:", self.config['device_name'])],
            [kv("Model:", self.config['model']), kv("Serial No:", self.config['serial_no'])],
            [kv("Temperature (&#176;C) Resolution:", f"{self.config['temp_res']} &#176;C"), kv("Instrument ID:", self.config['serial_no'])],
            [kv("Temperature (&#176;C) Accuracy:", f"&#177; {self.config['temp_acc']} &#176;C"), kv("Humidity (%RH) Resolution:", f"{self.config['hum_res']} %RH")],
            [kv("Humidity (%RH) Accuracy:", f"&#177; {self.config.get('hum_acc', 3)} %RH"), ""],
        ], colWidths=[138 * mm, 138 * mm])'''
content = content.replace(device_old, device_new)


# Fix 2: Restore 2-column layout for logger_table
logger_old = '''        if hw_profile == "Nakshatra" or hw_profile == "Rajmudra":
            logger_table = Table([
                [kv("Start Date &amp; Time:", start_dt)],
                [kv("End Date &amp; Time:", end_dt)],
                [Paragraph(f"<b>Sending Interval:</b> {self.config['sending_interval']} mins / <b>Recording Interval:</b> {self.config['recording_interval']} mins", label_style)],
                [Paragraph(f"<b>Temperature Range (&#176;C):</b> {t_range}", label_style)],
                [Paragraph(f"<b>Humidity Range (%RH):</b> {h_range}", label_style)],
            ], colWidths=[190 * mm])
        elif hw_profile == "Nakshatra (Temp)":
            logger_table = Table([
                [kv("Start Date &amp; Time:", start_dt)],
                [kv("End Date &amp; Time:", end_dt)],
                [Paragraph(f"<b>Sending Interval:</b> {self.config['sending_interval']} mins / <b>Recording Interval:</b> {self.config['recording_interval']} mins", label_style)],
                [Paragraph(f"<b>Temperature Range (&#176;C):</b> {t_range}", label_style)],
            ], colWidths=[190 * mm])
        else:
            logger_table = Table([
                [kv("Start Date &amp; Time:", start_dt)],
                [kv("End Date &amp; Time:", end_dt)],
                [Paragraph(f"<b>Sending Interval:</b> {self.config['sending_interval']} mins / <b>Recording Interval:</b> {self.config['recording_interval']} mins", label_style)],
                [Paragraph(f"<b>Humidity Range (%RH):</b> {h_range}", label_style)],
            ], colWidths=[190 * mm])'''

logger_new = '''        if hw_profile == "Nakshatra" or hw_profile == "Rajmudra":
            logger_table = Table([
                [kv("Start Date &amp; Time:", start_dt), Paragraph(f"<b>Temperature Range (&#176;C):</b> {t_range}", label_style)],
                [kv("End Date &amp; Time:", end_dt), Paragraph(f"<b>Humidity Range (%RH):</b> {h_range}", label_style)],
                [Paragraph(f"<b>Sending Interval:</b> {self.config['sending_interval']} mins / <b>Recording Interval:</b> {self.config['recording_interval']} mins", label_style), ""],
            ], colWidths=[138 * mm, 138 * mm])
        elif hw_profile == "Nakshatra (Temp)":
            logger_table = Table([
                [kv("Start Date &amp; Time:", start_dt), Paragraph(f"<b>Temperature Range (&#176;C):</b> {t_range}", label_style)],
                [kv("End Date &amp; Time:", end_dt), ""],
                [Paragraph(f"<b>Sending Interval:</b> {self.config['sending_interval']} mins / <b>Recording Interval:</b> {self.config['recording_interval']} mins", label_style), ""],
            ], colWidths=[138 * mm, 138 * mm])
        else:
            logger_table = Table([
                [kv("Start Date &amp; Time:", start_dt), Paragraph(f"<b>Humidity Range (%RH):</b> {h_range}", label_style)],
                [kv("End Date &amp; Time:", end_dt), ""],
                [Paragraph(f"<b>Sending Interval:</b> {self.config['sending_interval']} mins / <b>Recording Interval:</b> {self.config['recording_interval']} mins", label_style), ""],
            ], colWidths=[138 * mm, 138 * mm])'''
content = content.replace(logger_old, logger_new)


# Fix 3: Restore 2-column layout for observed_table
obs_old = '''        if hw_profile == "Nakshatra" or hw_profile == "Rajmudra":
            observed_table = Table([
                [kv("Min Temperature (&#176;C):", f"{min_t:.1f} &#176;C")],
                [kv("Max Temperature (&#176;C):", f"{max_t:.1f} &#176;C")],
                [kv("Avg Temperature (&#176;C):", f"{avg_t:.1f} &#176;C")],
                [kv("MKT (&#176;C):", mkt_text)],
                [kv("Min Humidity (%RH):", f"{min_h:.1f} %RH")],
                [kv("Max Humidity (%RH):", f"{max_h:.1f} %RH")],
                [kv("Avg Humidity (%RH):", f"{avg_h:.1f} %RH")],
            ], colWidths=[190 * mm])
        elif hw_profile == "Nakshatra (Temp)":
            observed_table = Table([
                [kv("Min Temperature (&#176;C):", f"{min_t:.1f} &#176;C")],
                [kv("Max Temperature (&#176;C):", f"{max_t:.1f} &#176;C")],
                [kv("Avg Temperature (&#176;C):", f"{avg_t:.1f} &#176;C")],
                [kv("MKT (&#176;C):", mkt_text)],
            ], colWidths=[190 * mm])
        else: # Nakshatra (Hum)
            observed_table = Table([
                [kv("Min Humidity (%RH):", f"{min_h:.1f} %RH")],
                [kv("Max Humidity (%RH):", f"{max_h:.1f} %RH")],
                [kv("Avg Humidity (%RH):", f"{avg_h:.1f} %RH")],
            ], colWidths=[190 * mm])'''

obs_new = '''        if hw_profile == "Nakshatra" or hw_profile == "Rajmudra":
            observed_table = Table([
                [kv("Min Temperature (&#176;C):", f"{min_t:.1f} &#176;C"), kv("Max Temperature (&#176;C):", f"{max_t:.1f} &#176;C")],
                [kv("Avg Temperature (&#176;C):", f"{avg_t:.1f} &#176;C"), kv("MKT (&#176;C):", mkt_text)],
                [kv("Min Humidity (%RH):", f"{min_h:.1f} %RH"), kv("Max Humidity (%RH):", f"{max_h:.1f} %RH")],
                [kv("Avg Humidity (%RH):", f"{avg_h:.1f} %RH"), ""],
            ], colWidths=[138 * mm, 138 * mm])
        elif hw_profile == "Nakshatra (Temp)":
            observed_table = Table([
                [kv("Min Temperature (&#176;C):", f"{min_t:.1f} &#176;C"), kv("Max Temperature (&#176;C):", f"{max_t:.1f} &#176;C")],
                [kv("Avg Temperature (&#176;C):", f"{avg_t:.1f} &#176;C"), kv("MKT (&#176;C):", mkt_text)],
            ], colWidths=[138 * mm, 138 * mm])
        else: # Nakshatra (Hum)
            observed_table = Table([
                [kv("Min Humidity (%RH):", f"{min_h:.1f} %RH"), kv("Max Humidity (%RH):", f"{max_h:.1f} %RH")],
                [kv("Avg Humidity (%RH):", f"{avg_h:.1f} %RH"), ""],
            ], colWidths=[138 * mm, 138 * mm])'''
content = content.replace(obs_old, obs_new)

# Fix 4: Fix Graph sizing and layout for "Separate"
chart_old = '''            if hw_profile == "Nakshatra (Temp)":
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

chart_new = '''            if hw_profile == "Nakshatra (Temp)":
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
                    # Both charts on one page, slightly squashed height
                    story.append(Image(temp_chart, width=270 * mm, height=65 * mm))
                    story.append(Spacer(1, 10))
                    story.append(Paragraph("Trend (Humidity)", ParagraphStyle("TrendTitle", parent=h_style, fontSize=14, textColor=colors.HexColor("#0f172a"), spaceBefore=5, spaceAfter=5)))
                    story.append(Image(hum_chart, width=270 * mm, height=65 * mm))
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
content = content.replace(chart_old, chart_new)

# Fix 5: Total Pages Calculation
page_old = '''        total_pages = 1
        if dt_list:
            hw_profile = self.config.get("hardware_profile", "Nakshatra")
            is_separate = self.config.get("graph_layout", "Combine") == "Separate"
            
            if hw_profile == "Nakshatra (Temp)" or hw_profile == "Nakshatra (Hum)":
                total_pages += 1
            elif is_separate:
                total_pages += 2
            else:
                total_pages += 1'''
                
page_new = '''        total_pages = 1
        if dt_list:
            hw_profile = self.config.get("hardware_profile", "Nakshatra")
            # Separate graphs now fit on 1 page!
            total_pages += 1'''

content = content.replace(page_old, page_new)

with open(r'c:\Users\USER\Documents\pdf\pdf_engine.py', 'w', encoding='utf-8') as f:
    f.write(content)
print("Patch 2 applied successfully.")
