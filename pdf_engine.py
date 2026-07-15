import io
import math
import os
import sys
from datetime import datetime, timezone, timedelta

# ============================================================
# PDF Generation & Plotting Dependencies
# ============================================================
try:
    # pyrefly: ignore [missing-import]
    import matplotlib
    matplotlib.use("Agg")
    # pyrefly: ignore [missing-import]
    import matplotlib.pyplot as plt
    # pyrefly: ignore [missing-import]
    import matplotlib.dates as mdates

    from reportlab.lib.pagesizes import A4, A3, landscape
    from reportlab.lib.units import mm
    from reportlab.lib import colors
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.enums import TA_CENTER
    from reportlab.platypus import (
        SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image, PageBreak,
        KeepTogether
    )
    from reportlab.pdfgen import canvas as rl_canvas
    REPORT_AVAILABLE = True
except ImportError:
    REPORT_AVAILABLE = False
    print("WARNING: reportlab or matplotlib not installed. PDF generation disabled.")

IST = timezone(timedelta(hours=5, minutes=30))
MKT_ACTIVATION_ENERGY_KJMOL = 83.144
MKT_GAS_CONSTANT_KJ = 8.3144621e-3

# Single, consistent page size used EVERYWHERE (document build + chrome drawing).
PAGE_SIZE = A4

class PDFReportGenerator:
    def __init__(self, records, config, meta):
        self.records = records
        self.config = config
        self.meta = meta

    def _calc_mkt(self, temps_c, ea_kjmol=MKT_ACTIVATION_ENERGY_KJMOL):
        if not temps_c:
            return None
        R = MKT_GAS_CONSTANT_KJ
        temps_k = [t + 273.15 for t in temps_c]
        n = len(temps_k)
        try:
            avg_exp = sum(math.exp(-ea_kjmol / (R * T)) for T in temps_k) / n
            mkt_k = -ea_kjmol / (R * math.log(avg_exp))
        except (ValueError, ZeroDivisionError, OverflowError):
            return None
        return mkt_k - 273.15

    def _make_trend_chart(self, dt_list, values, label, unit, color_hex, legend_fill, low=None, high=None,
                           values2=None, label2=None, unit2=None, color_hex2=None, legend_fill2=None, low2=None, high2=None, title=None):
        import matplotlib.patches as mpatches
        
        if len(dt_list) > 2000:
            step = max(1, len(dt_list) // 1000)
            dt_list = dt_list[::step]
            values = values[::step]
            if values2 is not None:
                values2 = values2[::step]

        fig, ax = plt.subplots(figsize=(7.5, 3.2), dpi=160)

        # Primary line plot
        ax.plot(dt_list, values, color=color_hex, linewidth=2.5, linestyle='-')

        candidates = list(values)
        if high is not None:
            candidates.append(high)
        if low is not None:
            candidates.append(low)

        if "Rajmudra" in self.config.get("hardware_profile", "Nakshatra"):
            import math
            import matplotlib.ticker as ticker
            y_bot = math.floor(min(candidates) / 10.0) * 10
            y_top = math.ceil(max(candidates) / 10.0) * 10
            if y_top == y_bot:
                y_bot -= 5
                y_top += 5
            ax.set_ylim(y_bot, y_top)
            ax.yaxis.set_major_locator(ticker.MaxNLocator(integer=True, nbins=5))
        else:
            y_top = max(max(candidates) + 5, 25)
            y_bot = min(min(candidates) - 5, 0)
            ax.set_ylim(y_bot, y_top)

        if title:
            ax.set_title(title, loc='left', fontweight='bold', fontsize=12, pad=15)

        # Primary Min/Max threshold lines
        if low is not None:
            ax.axhline(low, color=color_hex, linestyle='--', linewidth=1.5, dashes=(5, 4))
            text_str = f'Min {label} ({unit}): {low:.1f} {unit}' if label != 'Humidity' else f'Min: {low:.1f} {unit}'
            ax.annotate(text_str, xy=(0.01, low), xycoords=('axes fraction', 'data'), xytext=(0, -4),
                        textcoords='offset points', color=color_hex, fontsize=8, fontweight='bold', va='top', ha='left')
        if high is not None:
            ax.axhline(high, color=color_hex, linestyle='--', linewidth=1.5, dashes=(5, 4))
            text_str = f'Max {label} ({unit}): {high:.1f} {unit}' if label != 'Humidity' else f'Max: {high:.1f} {unit}'
            ax.annotate(text_str, xy=(0.01, high), xycoords=('axes fraction', 'data'), xytext=(0, 4),
                        textcoords='offset points', color=color_hex, fontsize=8, fontweight='bold', va='bottom', ha='left')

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
                ax2.annotate(f'Min {label2} ({unit2}): {low2:.1f} {unit2}', xy=(0.99, low2), xycoords=('axes fraction', 'data'), xytext=(0, -4),
                           textcoords='offset points', color=color_hex2, fontsize=8, fontweight='bold', ha='right', va='top')
            if high2 is not None:
                ax2.axhline(high2, color=color_hex2, linestyle='--', linewidth=1.5, dashes=(5, 4))
                ax2.annotate(f'Max {label2} ({unit2}): {high2:.1f} {unit2}', xy=(0.99, high2), xycoords=('axes fraction', 'data'), xytext=(0, 4),
                           textcoords='offset points', color=color_hex2, fontsize=8, fontweight='bold', ha='right', va='bottom')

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
        return buf

    def generate(self, path):
        if not REPORT_AVAILABLE:
            raise ImportError("Reportlab or Matplotlib is missing.")

        styles = getSampleStyleSheet()
        hw_profile = self.config.get("hardware_profile", "Nakshatra")
        t1_lbl = self.config.get("t1_label", "Temperature")
        t2_lbl = self.config.get("t2_label", "Humidity")
        t1_u = self.config.get("t1_unit", "&#176;C")
        t2_u = self.config.get("t2_unit", "%RH")
        if t1_u == "°C": t1_u = "&#176;C"
        if t2_u == "°C": t2_u = "&#176;C"
        t1_u_text = self.config.get("t1_unit", "°C")
        t2_u_text = self.config.get("t2_unit", "%RH")
        h_style = ParagraphStyle("SectionHeading", parent=styles["Heading2"], fontSize=14, textColor=colors.HexColor("#0f3b7d"), spaceAfter=4, spaceBefore=10)
        label_style = ParagraphStyle("Label", parent=styles["Normal"], fontSize=13, textColor=colors.black)

        def kv(label_text, value_text):
            return Paragraph(f"<b>{label_text}</b> {value_text}", label_style)

        t_keys = ["temperature", "humidity", "t3", "h4", "t5", "t6", "t7", "t8", "t9", "t10"]
        veer_data = [[r.get(k, 0) if k not in ("temperature", "humidity") else r[k] for r in self.records] for k in t_keys]
        veer_stats = [(min(vals), max(vals), sum(vals)/len(vals)) if vals else (0,0,0) for vals in veer_data]

        temps = veer_data[0]
        probes = [r.get("probe", r["temperature"]) for r in self.records]
        hums = veer_data[1]
        t3s = veer_data[2]
        h4s = veer_data[3]
        dt_list = [datetime.fromtimestamp(r["timestamp"], tz=IST) for r in self.records]

        start_dt = dt_list[0].strftime("%d-%m-%Y %H:%M:%S") if dt_list else "-"
        end_dt = dt_list[-1].strftime("%d-%m-%Y %H:%M:%S") if dt_list else "-"

        min_t, max_t, avg_t = veer_stats[0]
        mkt_t = self._calc_mkt(temps)

        min_p, max_p = (min(probes), max(probes)) if probes else (0, 0)
        avg_p = sum(probes) / len(probes) if probes else 0
        mkt_p = self._calc_mkt(probes)

        min_h, max_h, avg_h = veer_stats[1]
        min_t3, max_t3, avg_t3 = veer_stats[2]
        min_h4, max_h4, avg_h4 = veer_stats[3]

        def calc_std(vals):
            if not vals: return None
            mean = sum(vals) / len(vals)
            variance = sum((x - mean) ** 2 for x in vals) / len(vals)
            return math.sqrt(variance)

        std_t = calc_std(temps)
        std_text = f"{std_t:.1f}" if std_t is not None else "-"

        story = []

        table_style = TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ('LINEBELOW', (0, -1), (-1, -1), 0.5, colors.HexColor("#cccccc"))
        ])

        # Device Info
        story.append(Paragraph("Device Info", h_style))
        device_table = Table([
            [kv("Make:", self.config['make']), kv("Device Name:", self.config['device_name'])],
            [kv("Model:", 'SAW.P.FL.26.0.1'), kv("Serial No:", self.config['serial_no'])],
            [kv(f"{t1_lbl} ({t1_u}) Resolution:", f"{self.config['temp_res']} &#176;C"), kv("Instrument ID:", self.config['serial_no'])],
            [kv(f"{t1_lbl} ({t1_u}) Accuracy:", f"&#177; {self.config['temp_acc']} &#176;C"), kv(f"{t2_lbl} ({t2_u}) Resolution:", f"{self.config['hum_res']} %RH")],
            [kv(f"{t2_lbl} ({t2_u}) Accuracy:", f"&#177; {self.config.get('hum_acc', 3)} %RH"), ""],
        ], colWidths=[95 * mm, 95 * mm])
        device_table.setStyle(table_style)
        story.append(device_table)

        # Logger Summary
        story.append(Paragraph("Logger Summary", h_style))

        t_low = self.config['t_low']
        t_high = self.config['t_high']
        t_range = f"{t_low:.1f} {t1_u} / <b>Max Set {t1_lbl} ({t1_u}):</b>{t_high:.1f} {t1_u}" if t_low is not None else "-"
        # p_range = f"{t_low:.1f} &#176;C / <b>Max Set Temp Probe (&#176;C):</b>{t_high:.1f} &#176;C" if t_low is not None else "-"
        h_low = self.config['h_low']
        h_high = self.config['h_high']
        h_range = f"{h_low:.1f} {t2_u} / <b>Max Set {t2_lbl} ({t2_u}):</b>{h_high:.1f} {t2_u}" if h_low is not None else "-"

        logger_col_widths = [95 * mm, 95 * mm] if "Rajmudra" in hw_profile else [120 * mm, 70 * mm]

        if hw_profile == "Nakshatra" or hw_profile == "Rajmudra":
            logger_table = Table([
                [kv("Start Date &amp; Time:", start_dt), kv("End Date &amp; Time:", end_dt)],
                [kv("Sending Interval:", f"{self.config['sending_interval']} mins"), kv("Recording Interval:", f"{self.config['recording_interval']} mins")],
                [kv(f"Min-Max {t1_lbl}:", f"{t_low:.1f} {t1_u} - {t_high:.1f} {t1_u}"), ""],
                [kv(f"Min-Max {t2_lbl}:", f"{h_low:.1f} {t2_u} - {h_high:.1f} {t2_u}"), ""],
            ], colWidths=logger_col_widths)
        elif hw_profile in ("Nakshatra (Temp)", "Rajmudra (T1)"):
            logger_table = Table([
                [kv("Start Date &amp; Time:", start_dt), kv("End Date &amp; Time:", end_dt)],
                [kv("Sending Interval:", f"{self.config['sending_interval']} mins"), kv("Recording Interval:", f"{self.config['recording_interval']} mins")],
                [kv(f"Min-Max {t1_lbl}:", f"{t_low:.1f} {t1_u} - {t_high:.1f} {t1_u}"), ""],
            ], colWidths=logger_col_widths)
        elif hw_profile in ("Nakshatra (Hum)", "Rajmudra (T2)"):
            logger_table = Table([
                [kv("Start Date &amp; Time:", start_dt), kv("End Date &amp; Time:", end_dt)],
                [kv("Sending Interval:", f"{self.config['sending_interval']} mins"), kv("Recording Interval:", f"{self.config['recording_interval']} mins")],
                [kv(f"Min-Max {t2_lbl}:", f"{h_low:.1f} {t2_u} - {h_high:.1f} {t2_u}"), ""],
            ], colWidths=logger_col_widths)
        elif hw_profile in ("Rajmudra Pro", "Druv"):
            rpc = self.config.get("rajpro_channels", (True, True, True, True))
            rows = [
                [kv("Start Date &amp; Time:", start_dt), kv("End Date &amp; Time:", end_dt)],
                [kv("Sending Interval:", f"{self.config['sending_interval']} mins"), kv("Recording Interval:", f"{self.config['recording_interval']} mins")]
            ]
            if rpc[0]: rows.append([kv(f"Min-Max Chnl 1:", f"{t_low:.1f} {t1_u} - {t_high:.1f} {t1_u}"), ""])
            if rpc[1]: rows.append([kv(f"Min-Max Chnl 2:", f"{t_low:.1f} {t1_u} - {t_high:.1f} {t1_u}"), ""])
            if rpc[2]: rows.append([kv(f"Min-Max Chnl 3:", f"{t_low:.1f} {t1_u} - {t_high:.1f} {t1_u}"), ""])
            if rpc[3]: rows.append([kv(f"Min-Max Chnl 4:", f"{h_low:.1f} {t2_u} - {h_high:.1f} {t2_u}"), ""])
            logger_table = Table(rows, colWidths=[95 * mm, 95 * mm])
        elif hw_profile == "Veer":
            vc = self.config.get("veer_channels", (True,)*10)
            rows = [
                [kv("Start Date &amp; Time:", start_dt), kv("End Date &amp; Time:", end_dt)],
                [kv("Sending Interval:", f"{self.config['sending_interval']} mins"), kv("Recording Interval:", f"{self.config['recording_interval']} mins")]
            ]
            for i in range(10):
                if vc[i]: rows.append([kv(f"Min-Max Chnl {i+1}:", f"{t_low:.1f} {t1_u} - {t_high:.1f} {t1_u}"), ""])
            logger_table = Table(rows, colWidths=[95 * mm, 95 * mm])

        logger_table.setStyle(table_style)
        story.append(logger_table)

        # Observed Report Summary
        story.append(Paragraph("Observed Report Summary", h_style))
        mkt_text = f"{mkt_t:.1f} {t1_u}" if mkt_t is not None else "-"
        mkt_p_text = f"{mkt_p:.1f} {t1_u}" if mkt_p is not None else "-"

        if hw_profile == "Nakshatra" or hw_profile == "Rajmudra":
            observed_table = Table([
                [kv(f"Min - Max {t1_lbl} ({t1_u}):", f"{min_t:.1f} {t1_u} - {max_t:.1f} {t1_u}"), kv(f"Avg {t1_lbl} ({t1_u}):", f"{avg_t:.1f} {t1_u}")],
                [kv(f"Min - Max {t2_lbl} ({t2_u}):", f"{min_h:.1f} {t2_u} - {max_h:.1f} {t2_u}"), kv(f"Avg {t2_lbl} ({t2_u}):", f"{avg_h:.1f} {t2_u}")],
                [kv(f"Standard Deviation ({t1_u}):", std_text), kv(f"MKT ({t1_u}):", mkt_text)],
            ], colWidths=[95 * mm, 95 * mm])
        elif hw_profile in ("Nakshatra (Temp)", "Rajmudra (CHNL 1)"):
            observed_table = Table([
                [kv(f"Min - Max {t1_lbl} ({t1_u}):", f"{min_t:.1f} {t1_u} - {max_t:.1f} {t1_u}"), kv(f"Avg {t1_lbl} ({t1_u}):", f"{avg_t:.1f} {t1_u}")],
                [kv(f"Standard Deviation ({t1_u}):", std_text), kv(f"MKT ({t1_u}):", mkt_text)],
            ], colWidths=[95 * mm, 95 * mm])
        elif hw_profile in ("Nakshatra (Hum)", "Rajmudra (CHNL 2)"): # Nakshatra (Hum)
            observed_table = Table([
                [kv(f"Min - Max {t2_lbl} ({t2_u}):", f"{min_h:.1f} {t2_u} - {max_h:.1f} {t2_u}"), kv(f"Avg {t2_lbl} ({t2_u}):", f"{avg_h:.1f} {t2_u}")],
            ], colWidths=[95 * mm, 95 * mm])
        elif hw_profile in ("Rajmudra Pro", "Druv"):
            rpc = self.config.get("rajpro_channels", (True, True, True, True))
            rows = []
            if rpc[0]: rows.append([kv(f"Min-Max Chnl 1 ({t1_u}):", f"{min_t:.1f} {t1_u} - {max_t:.1f} {t1_u}"), kv(f"Avg Chnl 1:", f"{avg_t:.1f} {t1_u}")])
            if rpc[1]: rows.append([kv(f"Min-Max Chnl 2 ({t1_u}):", f"{min_h:.1f} {t1_u} - {max_h:.1f} {t1_u}"), kv(f"Avg Chnl 2:", f"{avg_h:.1f} {t1_u}")])
            if rpc[2]: rows.append([kv(f"Min-Max Chnl 3 ({t1_u}):", f"{min_t3:.1f} {t1_u} - {max_t3:.1f} {t1_u}"), kv(f"Avg Chnl 3:", f"{avg_t3:.1f} {t1_u}")])
            if rpc[3]: rows.append([kv(f"Min-Max Chnl 4 ({t2_u}):", f"{min_h4:.1f} {t2_u} - {max_h4:.1f} {t2_u}"), kv(f"Avg Chnl 4:", f"{avg_h4:.1f} {t2_u}")])
            observed_table = Table(rows, colWidths=[95 * mm, 95 * mm])
        elif hw_profile == "Veer":
            vc = self.config.get("veer_channels", (True,)*10)
            rows = []
            for i in range(10):
                if vc[i]:
                    c_min, c_max, c_avg = veer_stats[i]
                    rows.append([kv(f"Min-Max Chnl {i+1} ({t1_u}):", f"{c_min:.1f} {t1_u} - {c_max:.1f} {t1_u}"), kv(f"Avg Chnl {i+1}:", f"{c_avg:.1f} {t1_u}")])
            observed_table = Table(rows, colWidths=[95 * mm, 95 * mm])

        observed_table.setStyle(table_style)
        story.append(observed_table)

        # ============================================================
        # Charts - Updated with proper bounding box and text offsets
        # ============================================================
        if dt_list:
            story.append(PageBreak())
            story.append(Paragraph("Trend", ParagraphStyle("TrendTitle", parent=h_style, fontSize=16, textColor=colors.HexColor("#0f172a"), spaceBefore=10, spaceAfter=15)))

            is_separate = self.config.get("graph_layout", "Combine") == "Separate"
            
            if hw_profile in ("Rajmudra Pro", "Druv"):
                rpc = self.config.get("rajpro_channels", (True, True, True, True))
                charts_to_draw = []
                c4_unit = t1_u_text if hw_profile == "Druv" else t2_u_text
                c4_low = self.config['t_low'] if hw_profile == "Druv" else self.config['h_low']
                c4_high = self.config['t_high'] if hw_profile == "Druv" else self.config['h_high']

                if rpc[0] and rpc[1] and not is_separate:
                    comb_chart = self._make_trend_chart(
                        dt_list, temps, "Chnl 1", t1_u_text, color_hex="#5E5CE6", legend_fill="#E5E5FA",
                        low=self.config['t_low'], high=self.config['t_high'],
                        values2=hums, label2="Chnl 2", unit2=t1_u_text, color_hex2="#34C759", legend_fill2="#E6F9EC",
                        low2=self.config['t_low'], high2=self.config['t_high'],
                        title=f"Chnl 1 ({t1_u_text}) & Chnl 2 ({t1_u_text})"
                    )
                    charts_to_draw.append(("Chnl 1 & Chnl 2", comb_chart))
                else:
                    if rpc[0]:
                        c1 = self._make_trend_chart(
                            dt_list, temps, "Chnl 1", t1_u_text, color_hex="#5E5CE6", legend_fill="#E5E5FA",
                            low=self.config['t_low'], high=self.config['t_high'],
                            title=f"Chnl 1 ({t1_u_text})"
                        )
                        charts_to_draw.append(("Chnl 1", c1))
                    if rpc[1]:
                        c2 = self._make_trend_chart(
                            dt_list, hums, "Chnl 2", t1_u_text, color_hex="#34C759", legend_fill="#E6F9EC",
                            low=self.config['t_low'], high=self.config['t_high'],
                            title=f"Chnl 2 ({t1_u_text})"
                        )
                        charts_to_draw.append(("Chnl 2", c2))
                
                if rpc[2] and rpc[3] and not is_separate:
                    c34_comb = self._make_trend_chart(
                        dt_list, t3s, "Chnl 3", t1_u_text, color_hex="#FF9500", legend_fill="#FFF3E0",
                        low=self.config['t_low'], high=self.config['t_high'],
                        values2=h4s, label2="Chnl 4", unit2=c4_unit, color_hex2="#FF3B30", legend_fill2="#FFEBEE",
                        low2=c4_low, high2=c4_high,
                        title=f"Chnl 3 ({t1_u_text}) & Chnl 4 ({c4_unit})"
                    )
                    charts_to_draw.append(("Chnl 3 & Chnl 4", c34_comb))
                else:
                    if rpc[2]:
                        c3 = self._make_trend_chart(
                            dt_list, t3s, "Chnl 3", t1_u_text, color_hex="#FF9500", legend_fill="#FFF3E0",
                            low=self.config['t_low'], high=self.config['t_high'],
                            title=f"Chnl 3 ({t1_u_text})"
                        )
                        charts_to_draw.append(("Chnl 3", c3))
                    
                    if rpc[3]:
                        c4 = self._make_trend_chart(
                            dt_list, h4s, "Chnl 4", c4_unit, color_hex="#FF3B30", legend_fill="#FFEBEE",
                            low=c4_low, high=c4_high,
                            title=f"Chnl 4 ({c4_unit})"
                        )
                        charts_to_draw.append(("Chnl 4", c4))
            elif hw_profile == "Veer":
                vc = self.config.get("veer_channels", (True,)*10)
                charts_to_draw = []
                colors_list = ["#5E5CE6", "#34C759", "#FF9500", "#FF3B30", "#AF52DE", "#FF2D55", "#007AFF", "#5AC8FA", "#4CD964", "#FFCC00"]
                bg_list = ["#E5E5FA", "#E6F9EC", "#FFF3E0", "#FFEBEE", "#F4E5FA", "#FFE5EB", "#E5F0FF", "#E5F7FF", "#E6F9EA", "#FFF9E5"]
                
                for i in range(0, 10, 2):
                    if vc[i] and vc[i+1] and not is_separate:
                        comb_chart = self._make_trend_chart(
                            dt_list, veer_data[i], f"Chnl {i+1}", t1_u_text, color_hex=colors_list[i], legend_fill=bg_list[i],
                            low=self.config['t_low'], high=self.config['t_high'],
                            values2=veer_data[i+1], label2=f"Chnl {i+2}", unit2=t1_u_text, color_hex2=colors_list[i+1], legend_fill2=bg_list[i+1],
                            low2=self.config['t_low'], high2=self.config['t_high'],
                            title=f"Chnl {i+1} ({t1_u_text}) & Chnl {i+2} ({t1_u_text})"
                        )
                        charts_to_draw.append((f"Chnl {i+1} & Chnl {i+2}", comb_chart))
                    else:
                        if vc[i]:
                            c_a = self._make_trend_chart(
                                dt_list, veer_data[i], f"Chnl {i+1}", t1_u_text, color_hex=colors_list[i], legend_fill=bg_list[i],
                                low=self.config['t_low'], high=self.config['t_high'],
                                title=f"Chnl {i+1} ({t1_u_text})"
                            )
                            charts_to_draw.append((f"Chnl {i+1}", c_a))
                        if vc[i+1]:
                            c_b = self._make_trend_chart(
                                dt_list, veer_data[i+1], f"Chnl {i+2}", t1_u_text, color_hex=colors_list[i+1], legend_fill=bg_list[i+1],
                                low=self.config['t_low'], high=self.config['t_high'],
                                title=f"Chnl {i+2} ({t1_u_text})"
                            )
                            charts_to_draw.append((f"Chnl {i+2}", c_b))

                for i, (ctitle, cimg) in enumerate(charts_to_draw):
                    if i > 0 and i % 2 == 0:
                        story.append(PageBreak())
                    elif i > 0:
                        story.append(Spacer(1, 10))
                        story.append(Paragraph(f"Trend ({ctitle})", ParagraphStyle("TrendTitle", parent=h_style, fontSize=14, textColor=colors.HexColor("#0f172a"), spaceBefore=5, spaceAfter=5)))
                    
                    height = 75 * mm if len(charts_to_draw) > 1 else 85 * mm
                    story.append(Image(cimg, width=190 * mm, height=height))
            elif hw_profile in ("Nakshatra (Temp)", "Rajmudra (CHNL 1)"):
                temp_chart = self._make_trend_chart(
                    dt_list, temps, t1_lbl, t1_u_text, color_hex="#5E5CE6", legend_fill="#E5E5FA",
                    low=self.config['t_low'], high=self.config['t_high'],
                    title=f"{t1_lbl} ({t1_u_text})"
                )
                story.append(Image(temp_chart, width=190 * mm, height=85 * mm))
            elif hw_profile in ("Nakshatra (Hum)", "Rajmudra (CHNL 2)"):
                hum_chart = self._make_trend_chart(
                    dt_list, hums, t2_lbl, t2_u_text, color_hex="#34C759", legend_fill="#E6F9EC",
                    low=self.config['h_low'], high=self.config['h_high'],
                    title=f"{t2_lbl} ({t2_u_text})"
                )
                story.append(Image(hum_chart, width=190 * mm, height=85 * mm))
            else:
                if is_separate:
                    temp_chart = self._make_trend_chart(
                        dt_list, temps, t1_lbl, t1_u_text, color_hex="#5E5CE6", legend_fill="#E5E5FA",
                        low=self.config['t_low'], high=self.config['t_high'],
                        title=f"{t1_lbl} ({t1_u_text})"
                    )
                    hum_chart = self._make_trend_chart(
                        dt_list, hums, t2_lbl, t2_u_text, color_hex="#34C759", legend_fill="#E6F9EC",
                        low=self.config['h_low'], high=self.config['h_high'],
                        title=f"{t2_lbl} ({t2_u_text})"
                    )
                    # Both charts on one page, slightly squashed height
                    story.append(Image(temp_chart, width=190 * mm, height=75 * mm))
                    story.append(Spacer(1, 10))
                    story.append(Paragraph(f"Trend ({t2_lbl})", ParagraphStyle("TrendTitle", parent=h_style, fontSize=14, textColor=colors.HexColor("#0f172a"), spaceBefore=5, spaceAfter=5)))
                    story.append(Image(hum_chart, width=190 * mm, height=75 * mm))
                else:
                    # Combine Temp and Hum
                    comb_chart = self._make_trend_chart(
                        dt_list, temps, t1_lbl, t1_u_text, color_hex="#5E5CE6", legend_fill="#E5E5FA",
                        low=self.config['t_low'], high=self.config['t_high'],
                        values2=hums, label2=t2_lbl, unit2=t2_u_text, color_hex2="#34C759", legend_fill2="#E6F9EC",
                        low2=self.config['h_low'], high2=self.config['h_high'],
                        title=f"{t1_lbl} ({t1_u_text}) & {t2_lbl} ({t2_u_text})"
                    )
                    story.append(Image(comb_chart, width=190 * mm, height=85 * mm))

        # ============================================================
        # 4-COLUMN DATA TABLE
        # ============================================================
        if dt_list:
            ROWS_PER_PAGE = 55
            COLS = 4
            RECORDS_PER_PAGE = ROWS_PER_PAGE * COLS
            
            # Pre-compute formatted strings for speed
            dt_str_list = [(dt.strftime("%m/%d/%Y"), dt.strftime("%H:%M:%S")) for dt in dt_list]

            for page_start in range(0, len(self.records), RECORDS_PER_PAGE):
                story.append(PageBreak())

                title_para = Paragraph(
                    f"{t1_lbl} & {t2_lbl} Table",
                    ParagraphStyle("TableTitle", parent=h_style, alignment=TA_CENTER, fontSize=14, textColor=colors.black)
                )
                spacer = Spacer(1, 10)

                page_records = self.records[page_start : page_start + RECORDS_PER_PAGE]
                num_records_this_page = len(page_records)

                current_cols = COLS

                if hw_profile in ("Rajmudra Pro", "Druv"):
                    rpc = self.config.get("rajpro_channels", (True, True, True, True))
                    header_group = ["Date", "Time"]
                    if rpc[0]: header_group.append("Ch1")
                    if rpc[1]: header_group.append("Ch2")
                    if rpc[2]: header_group.append("Ch3")
                    if rpc[3]: header_group.append("Ch4")
                    num_cols_per_block = len(header_group)
                    # Use 2 blocks (columns) for Rajmudra Pro/Druv so it fits
                    current_cols = 2
                    # Recompute RECORDS_PER_PAGE for this page
                    page_records = self.records[page_start : page_start + (ROWS_PER_PAGE * current_cols)]
                    num_records_this_page = len(page_records)
                    ch_w = max(10, 65 / (num_cols_per_block - 2)) if num_cols_per_block > 2 else 0
                    col_widths = ([18*mm, 12*mm] + [ch_w*mm] * (num_cols_per_block - 2)) * current_cols
                elif hw_profile == "Veer":
                    vc = self.config.get("veer_channels", (True,)*10)
                    header_group = ["Date", "Time"]
                    for i in range(10):
                        if vc[i]: header_group.append(f"Ch{i+1}")
                    num_cols_per_block = len(header_group)
                    current_cols = 1
                    page_records = self.records[page_start : page_start + (ROWS_PER_PAGE * current_cols)]
                    num_records_this_page = len(page_records)
                    ch_w = max(10, 150 / (num_cols_per_block - 2)) if num_cols_per_block > 2 else 0
                    col_widths = ([18*mm, 12*mm] + [ch_w*mm] * (num_cols_per_block - 2)) * current_cols
                elif hw_profile in ("Nakshatra (Temp)", "Rajmudra (CHNL 1)"):
                    header_group = ["Date", "Time", t1_u_text]
                    num_cols_per_block = 3
                    col_widths = [18*mm, 15*mm, 14.5*mm] * current_cols
                elif hw_profile in ("Nakshatra (Hum)", "Rajmudra (CHNL 2)"):
                    header_group = ["Date", "Time", t2_u_text]
                    num_cols_per_block = 3
                    col_widths = [18*mm, 15*mm, 14.5*mm] * current_cols
                else:
                    header_group = ["Date", "Time", t1_u_text, t2_u_text]
                    num_cols_per_block = 4
                    col_widths = [15*mm, 12.5*mm, 10*mm, 10*mm] * current_cols

                rows_used = max(1, min(ROWS_PER_PAGE, math.ceil(num_records_this_page / current_cols)))
                table_data = [header_group * current_cols]

                for r in range(rows_used):
                    row = []
                    for c in range(current_cols):
                        idx = c * rows_used + r
                        if idx < num_records_this_page:
                            rec = page_records[idx]
                            dt_str_date, dt_str_time = dt_str_list[page_start + idx]
                            if hw_profile in ("Rajmudra Pro", "Druv"):
                                rpc = self.config.get("rajpro_channels", (True, True, True, True))
                                row.extend([dt_str_date, dt_str_time])
                                if rpc[0]: row.append(f"{rec['temperature']:.1f}")
                                if rpc[1]: row.append(f"{rec['humidity']:.1f}")
                                if rpc[2]: row.append(f"{rec.get('t3', 0):.1f}")
                                if rpc[3]: row.append(f"{rec.get('h4', 0):.1f}")
                            elif hw_profile == "Veer":
                                vc = self.config.get("veer_channels", (True,)*10)
                                row.extend([dt_str_date, dt_str_time])
                                t_keys = ["temperature", "humidity", "t3", "h4", "t5", "t6", "t7", "t8", "t9", "t10"]
                                for i in range(10):
                                    if vc[i]: row.append(f"{rec.get(t_keys[i], 0):.1f}")
                            elif hw_profile in ("Nakshatra (Temp)", "Rajmudra (CHNL 1)"):
                                row.extend([
                                    dt_str_date,
                                    dt_str_time,
                                    f"{rec['temperature']:.1f}"
                                ])
                            elif hw_profile in ("Nakshatra (Hum)", "Rajmudra (CHNL 2)"):
                                row.extend([
                                    dt_str_date,
                                    dt_str_time,
                                    f"{rec['humidity']:.1f}"
                                ])
                            else:
                                row.extend([
                                    dt_str_date,
                                    dt_str_time,
                                    f"{rec['temperature']:.1f}",
                                    f"{rec['humidity']:.1f}"
                                ])
                        else:
                            row.extend([""] * num_cols_per_block)

                    table_data.append(row)

                table_style_list = [
                    ('LINEBELOW', (0, 0), (-1, 0), 1, colors.black),
                    ('FONTSIZE', (0, 0), (-1, -1), 7),
                    ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                    ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                    ('TEXTCOLOR', (0, 1), (-1, -1), colors.black),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.black),
                    ('BACKGROUND', (0, 0), (-1, 0), colors.white),
                    ('BOTTOMPADDING', (0, 0), (-1, -1), 2),
                    ('TOPPADDING', (0, 0), (-1, -1), 2),
                    ('TOPPADDING', (0, 0), (-1, 0), 4),
                    ('BOTTOMPADDING', (0, 0), (-1, 0), 2 if "Rajmudra" in hw_profile else 5),
                    ('TOPPADDING', (0, 1), (-1, 1), 5),
                ]

                table_style_list.append(('BOX', (0, 0), (-1, -1), 1, colors.black))
                # Thin vertical line between all columns removed as requested
                
                # Thicker vertical line between the 4 main chunks
                for c in range(1, current_cols):
                    c_start = c * num_cols_per_block
                    table_style_list.append(('LINEBEFORE', (c_start, 0), (c_start, -1), 1, colors.black))

                page_w_pts, page_h_pts = PAGE_SIZE
                frame_h_pts = page_h_pts - (28 * mm) - (18 * mm) 

                header_overhead = 30.8 + 10.0
                safety_buffer = 12.0
                available_h = frame_h_pts - header_overhead - safety_buffer

                header_h = 30
                data_h = (available_h - header_h) / ROWS_PER_PAGE
                row_heights = [header_h] + [data_h] * rows_used

                data_table = Table(table_data, colWidths=col_widths, repeatRows=1, rowHeights=row_heights)
                data_table.setStyle(TableStyle(table_style_list))

                story.append(title_para)
                story.append(spacer)
                story.append(data_table)

        total_pages = 1
        if dt_list:
            hw_profile = self.config.get("hardware_profile", "Nakshatra")
            t1_lbl = self.config.get("t1_label", "Temperature")
            t2_lbl = self.config.get("t2_label", "Humidity")
            t1_u = self.config.get("t1_unit", "&#176;C")
            t2_u = self.config.get("t2_unit", "%RH")
            if t1_u == "°C": t1_u = "&#176;C"
            if t2_u == "°C": t2_u = "&#176;C"
            t1_u_text = self.config.get("t1_unit", "°C")
            t2_u_text = self.config.get("t2_unit", "%RH")
            # Separate graphs now fit on 1 page!
            total_pages += 1

            ROWS_PER_PAGE_T = 55
            COLS_T = 4
            RECORDS_PER_PAGE_T = ROWS_PER_PAGE_T * COLS_T
            total_pages += math.ceil(len(self.records) / RECORDS_PER_PAGE_T)

        doc = SimpleDocTemplate(path, pagesize=PAGE_SIZE, topMargin=28 * mm, bottomMargin=18 * mm, leftMargin=10 * mm, rightMargin=10 * mm, title=self.meta['report_title'])
        doc.build(story, canvasmaker=self._make_report_canvas_class(total_pages))

    def _make_report_canvas_class(self, total_pages=1):
        meta = self.meta

        class _ReportCanvas(rl_canvas.Canvas):
            def __init__(self, *args, **kwargs):
                rl_canvas.Canvas.__init__(self, *args, **kwargs)
                self._saved_states = []

            def showPage(self):
                self._saved_states.append(dict(self.__dict__))
                self._startPage()

            def save(self):
                total_pages = len(self._saved_states)
                for state in self._saved_states:
                    self.__dict__.update(state)
                    self._draw_chrome(total_pages)
                    rl_canvas.Canvas.showPage(self)
                rl_canvas.Canvas.save(self)

            def _draw_chrome(self, total_pages):
                w, h = PAGE_SIZE
                self.saveState()

                base_path = getattr(sys, '_MEIPASS', os.path.dirname(os.path.abspath(__file__)))
                logo_path = os.path.join(base_path, 'assets', 'logo.png')
                if os.path.exists(logo_path):
                    self.drawImage(logo_path, 10 * mm, h - 24 * mm, width=20*mm, height=20*mm, preserveAspectRatio=True, mask='auto', anchor='nw')
                else:
                    # VEGA logo (text-based) fallback
                    self.setFillColor(colors.HexColor("#3b2885"))
                    self.setFont("Helvetica-Bold", 32)
                    self.drawString(12 * mm, h - 16 * mm, "PRITHVI")
                    self.setFont("Helvetica", 9)
                    self.drawString(42 * mm, h - 10 * mm, "TM")

                # Center text
                self.setFillColor(colors.HexColor("#0f3b7d"))
                self.setFont("Helvetica-Bold", 16)
                self.drawCentredString(w / 2, h - 14 * mm, "Data Report")
                self.setFont("Helvetica", 10)
                self.setFillColor(colors.black)
                self.drawCentredString(w / 2, h - 20 * mm, meta["report_title"])

                self.setStrokeColor(colors.HexColor("#cccccc"))
                self.setLineWidth(0.6)
                self.line(10 * mm, h - 26 * mm, w - 10 * mm, h - 26 * mm)

                # Footer
                self.line(10 * mm, 16 * mm, w - 10 * mm, 16 * mm)
                self.setFont("Helvetica", 7)
                self.setFillColor(colors.HexColor("#666666"))
                self.drawString(10 * mm, 12 * mm, f"Report Generated by: {meta['email']} @ {meta['generated_at']}")
                self.drawString(10 * mm, 8 * mm, "This is a computer-generated report, no signature is required ***")
                self.drawRightString(w - 10 * mm, 12 * mm, f"Page {self._pageNumber} of {total_pages}")
                self.drawRightString(w - 10 * mm, 8 * mm, "Copyright © PRITHVI")
                self.restoreState()

        return _ReportCanvas