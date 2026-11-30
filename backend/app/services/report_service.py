"""CSV and PDF Security Incident Report Generation."""

import csv
import io
from datetime import datetime
from typing import List
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.models.entities import DetectionEvent


def generate_events_csv(events: List[DetectionEvent]) -> bytes:
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(
        [
            "Event UID",
            "Timestamp (UTC)",
            "Event Type",
            "Category",
            "Severity",
            "Label",
            "Confidence",
            "Person",
            "Zone",
            "Camera ID",
            "Status",
            "Description",
        ]
    )
    for ev in events:
        writer.writerow(
            [
                ev.event_uid,
                ev.created_at.isoformat() if ev.created_at else "",
                ev.event_type,
                ev.category,
                ev.severity,
                ev.label,
                f"{ev.confidence * 100:.1f}%",
                ev.person_name or ("Known" if ev.is_known_person else "Unknown"),
                ev.zone_name or "-",
                ev.camera_id or "-",
                ev.status,
                ev.description,
            ]
        )
    return output.getvalue().encode("utf-8")


def generate_events_pdf(events: List[DetectionEvent], title: str = "SENTINEL AI — Security Incident Report") -> bytes:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter, rightMargin=32, leftMargin=32, topMargin=36, bottomMargin=36)
    styles = getSampleStyleSheet()
    elements = []

    elements.append(Paragraph(f"<b>{title}</b>", styles["Title"]))
    elements.append(
        Paragraph(
            f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | Total Incidents: {len(events)}",
            styles["Normal"],
        )
    )
    elements.append(Spacer(1, 14))

    data = [["UID", "Time", "Type", "Severity", "Label", "Conf.", "Status"]]
    for ev in events[:150]:
        ts = ev.created_at.strftime("%m-%d %H:%M:%S") if ev.created_at else "-"
        data.append(
            [
                ev.event_uid,
                ts,
                ev.event_type[:18],
                ev.severity,
                ev.label[:26],
                f"{ev.confidence * 100:.0f}%",
                ev.status,
            ]
        )

    table = Table(data, repeatRows=1)
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f172a")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#22d3ee")),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#334155")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("PADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    elements.append(table)
    doc.build(elements)
    pdf_bytes = buffer.getvalue()
    buffer.close()
    return pdf_bytes
