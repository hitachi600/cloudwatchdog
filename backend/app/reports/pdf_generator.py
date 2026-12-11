"""Pure-Python PDF reliability report generator using fpdf2."""

from __future__ import annotations

from typing import Any

from fpdf import FPDF
from fpdf.enums import XPos, YPos


def _safe_ascii(text: str) -> str:
    """Sanitize string to Latin-1 compatible characters for built-in PDF fonts."""
    return text.encode("latin-1", errors="replace").decode("latin-1")


def generate_reliability_pdf(customer: dict[str, Any], report: dict[str, Any]) -> bytes:
    """Render a structured reliability PDF report and return raw PDF bytes."""
    pdf = FPDF(orientation="P", unit="mm", format="A4")
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()

    # Header banner
    pdf.set_fill_color(15, 23, 42)  # Slate 900
    pdf.rect(0, 0, 210, 32, style="F")
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 18)
    pdf.set_xy(12, 8)
    pdf.cell(0, 8, "CloudWatchdog Reliability Report", new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    pdf.set_font("Helvetica", "", 10)
    pdf.set_xy(12, 18)
    company = customer.get("company_name") or customer.get("full_name") or customer.get("email")
    period_label = report["period"].capitalize()
    pdf.cell(
        0,
        6,
        _safe_ascii(f"Account: {company} | Scope: {period_label} Summary"),
        new_x=XPos.LMARGIN,
        new_y=YPos.NEXT,
    )

    pdf.set_y(38)
    pdf.set_text_color(71, 85, 105)
    pdf.set_font("Helvetica", "", 9)
    pdf.cell(
        0,
        5,
        _safe_ascii(f"Window: {report['period_start'][:19]}Z  to  {report['period_end'][:19]}Z"),
        new_x=XPos.LMARGIN,
        new_y=YPos.NEXT,
    )
    pdf.cell(
        0,
        5,
        _safe_ascii(f"Generated: {report['generated_at'][:19]}Z"),
        new_x=XPos.LMARGIN,
        new_y=YPos.NEXT,
    )
    pdf.ln(5)

    # KPI Summary Grid
    kpis = [
        ("Overall Uptime", f"{report['overall_uptime_percentage']:.2f}%"),
        ("Avg Response", f"{report['average_response_time_ms']:.1f} ms"),
        ("Incidents", str(report["total_incidents"])),
        ("Total Downtime", f"{report['total_downtime_seconds']} s"),
    ]
    box_w = 44
    start_x = 12
    y_pos = pdf.get_y()
    for idx, (label, val) in enumerate(kpis):
        x = start_x + idx * (box_w + 3)
        pdf.set_fill_color(241, 245, 249)
        pdf.set_draw_color(203, 213, 225)
        pdf.rect(x, y_pos, box_w, 18, style="DF")
        pdf.set_xy(x + 3, y_pos + 3)
        pdf.set_font("Helvetica", "", 8)
        pdf.set_text_color(100, 116, 139)
        pdf.cell(box_w - 6, 4, label)
        pdf.set_xy(x + 3, y_pos + 8)
        pdf.set_font("Helvetica", "B", 12)
        pdf.set_text_color(15, 23, 42)
        pdf.cell(box_w - 6, 6, val)

    pdf.set_y(y_pos + 25)
    pdf.set_font("Helvetica", "B", 12)
    pdf.set_text_color(15, 23, 42)
    pdf.cell(0, 8, "Monitored Services Breakdown", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.ln(2)

    monitors = report.get("monitors", [])
    if not monitors:
        pdf.set_font("Helvetica", "I", 10)
        pdf.set_text_color(100, 116, 139)
        pdf.cell(
            0,
            8,
            "No active monitors recorded during this reporting window.",
            new_x=XPos.LMARGIN,
            new_y=YPos.NEXT,
        )
    else:
        col_widths = [44, 18, 22, 22, 24, 20, 20, 16]
        headers = ["Monitor", "Type", "Uptime", "Checks", "Avg ms", "Inc.", "Down(s)", "SSL(d)"]
        pdf.set_fill_color(30, 41, 59)
        pdf.set_text_color(255, 255, 255)
        pdf.set_font("Helvetica", "B", 8)
        for w, h in zip(col_widths, headers, strict=True):
            pdf.cell(w, 8, h, border=1, fill=True, align="C")
        pdf.ln()

        pdf.set_font("Helvetica", "", 8)
        pdf.set_text_color(15, 23, 42)
        for idx, row in enumerate(monitors):
            fill = idx % 2 == 1
            pdf.set_fill_color(248, 250, 252)
            ssl_val = str(row["ssl_days_remaining"]) if row.get("ssl_days_remaining") is not None else "N/A"
            values = [
                _safe_ascii(row["name"][:22]),
                row["monitor_type"].upper(),
                f"{row['uptime_percentage']:.2f}%",
                str(row["total_checks"]),
                f"{row['avg_response_time_ms']:.1f}",
                str(row["incidents_count"]),
                str(row["downtime_seconds"]),
                ssl_val,
            ]
            for w, val in zip(col_widths, values, strict=True):
                pdf.cell(w, 7, val, border=1, fill=fill, align="C")
            pdf.ln()

    pdf.ln(8)
    pdf.set_font("Helvetica", "", 8)
    pdf.set_text_color(100, 116, 139)
    pdf.cell(
        0,
        5,
        "CloudWatchdog - Small Business Website & API Reliability Monitoring Platform",
        new_x=XPos.LMARGIN,
        new_y=YPos.NEXT,
    )

    return bytes(pdf.output())
