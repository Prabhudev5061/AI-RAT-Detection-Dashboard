"""
Report Generator for exporting Security & Telemetry Reports in PDF and CSV format.
Uses ReportLab to build high-quality forensic PDF audit summaries.
"""
import io
import csv
import sys
import socket
import datetime
from xml.sax.saxutils import escape
from typing import Dict, List, Any
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable

def generate_pdf_report(system_metrics: Dict[str, Any],
                        behavior_analysis: Dict[str, Any],
                        events: List[Dict[str, Any]],
                        suspicious_ports: List[Dict[str, Any]],
                        logged_user: Dict[str, Any]) -> bytes:
    """Generate a cyber security audit report in PDF format."""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        rightMargin=36,
        leftMargin=36,
        topMargin=36,
        bottomMargin=36
    )

    styles = getSampleStyleSheet()
    
    # Custom styles
    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Heading1'],
        fontSize=20,
        textColor=colors.HexColor("#0f172a"),
        spaceAfter=6,
        alignment=0
    )
    subtitle_style = ParagraphStyle(
        'DocSubtitle',
        parent=styles['Normal'],
        fontSize=10,
        textColor=colors.HexColor("#64748b"),
        spaceAfter=14
    )
    h2_style = ParagraphStyle(
        'H2',
        parent=styles['Heading2'],
        fontSize=13,
        textColor=colors.HexColor("#1e293b"),
        spaceBefore=12,
        spaceAfter=6
    )
    body_style = ParagraphStyle(
        'Body',
        parent=styles['Normal'],
        fontSize=9,
        textColor=colors.HexColor("#334155"),
        leading=12
    )

    story = []

    # Title & Metadata Banner
    story.append(Paragraph("CYBER SECURITY AUDIT & SYSTEM REPORT", title_style))
    story.append(Paragraph(f"AI RAT Detection Engine — Generated on {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", subtitle_style))
    story.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor("#6366f1"), spaceAfter=12))

    # Host & Status Overview Table
    hostname = escape(socket.gethostname())
    risk_score = behavior_analysis.get("risk_score", 0)
    username = escape(str(logged_user.get("username", "Unknown")))
    health_label = escape(str(behavior_analysis.get("overall_health", "Optimal")))
    threat_level = escape(str(behavior_analysis.get("threat_level", "Normal")))
    ai_pred = escape(str(behavior_analysis.get("ai_prediction_text", "System Safe")))

    status_data = [
        [Paragraph("<b>Hostname:</b>", body_style), Paragraph(hostname, body_style),
         Paragraph("<b>Overall Health:</b>", body_style), Paragraph(f"<b>{health_label}</b>", body_style)],
        [Paragraph("<b>Logged-in User:</b>", body_style), Paragraph(username, body_style),
         Paragraph("<b>Risk Score:</b>", body_style), Paragraph(f"<b>{risk_score}% ({threat_level})</b>", body_style)],
        [Paragraph("<b>AI Prediction:</b>", body_style), Paragraph(ai_pred, body_style),
         Paragraph("<b>Active Processes:</b>", body_style), Paragraph(str(system_metrics.get("total_processes", 0)), body_style)]
    ]
    
    t_status = Table(status_data, colWidths=[100, 170, 110, 160])
    t_status.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor("#f8fafc")),
        ('BOX', (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
        ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#e2e8f0")),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('PADDING', (0, 0), (-1, -1), 5),
    ]))
    story.append(t_status)
    story.append(Spacer(1, 10))

    # Section 1: Resource Telemetry
    story.append(Paragraph("1. Hardware Resource Telemetry", h2_style))
    resource_data = [
        ["Resource Metric", "Observed Usage", "Capacity / Baseline", "Status"],
        ["CPU Utilization", f"{system_metrics.get('cpu_percent', 0.0)}%", f"{len(system_metrics.get('per_cpu', []))} Logical Cores", "Monitored"],
        ["RAM Memory", f"{system_metrics.get('ram_percent', 0.0)}%", f"{system_metrics.get('ram_used_gb', 0.0)} GB / {system_metrics.get('ram_total_gb', 0.0)} GB", "Optimal" if system_metrics.get('ram_percent', 0) < 85 else "High"],
        ["Primary Storage (C:)" if sys.platform == "win32" else "Primary Storage (/)", f"{system_metrics.get('disk_percent', 0.0)}%", f"{system_metrics.get('disk_used_gb', 0.0)} GB / {system_metrics.get('disk_total_gb', 0.0)} GB", "Healthy"],
        ["Total Running Tasks", f"{system_metrics.get('total_processes', 0)}", "Background + Foreground", "Active"]
    ]
    t_res = Table(resource_data, colWidths=[140, 120, 160, 120])
    t_res.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#0f172a")),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 8),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor("#f1f5f9")]),
        ('PADDING', (0, 0), (-1, -1), 4),
    ]))
    story.append(t_res)
    story.append(Spacer(1, 10))

    # Section 2: Suspicious Port & Network Threats
    story.append(Paragraph("2. Port Security & Network Threat Inspection", h2_style))
    if suspicious_ports:
        port_rows = [["Port", "Process Name", "PID", "Identified Threat Signature", "Risk Level"]]
        for sp in suspicious_ports[:8]:
            port_rows.append([
                str(sp["port"]),
                sp["process"],
                str(sp["pid"]),
                sp["threat"],
                sp["risk_level"]
            ])
        t_port = Table(port_rows, colWidths=[50, 110, 50, 250, 80])
        t_port.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#dc2626")),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 8),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#fca5a5")),
            ('PADDING', (0, 0), (-1, -1), 4),
        ]))
        story.append(t_port)
    else:
        story.append(Paragraph("<b>No suspicious C2/RAT ports actively communicating. Network perimeter clean.</b>", body_style))
    
    story.append(Spacer(1, 10))

    # Section 3: Event Audit Trail
    story.append(Paragraph("3. Recent Security Events Audit Trail", h2_style))
    event_rows = [["Timestamp", "Type", "Severity", "Process", "Details"]]
    for ev in events[:10]:
        event_rows.append([
            ev.get("timestamp", "")[-8:],
            ev.get("event_type", ""),
            ev.get("severity", ""),
            ev.get("process_name", "") or "-",
            (ev.get("description", "") or "")[:50]
        ])
    t_ev = Table(event_rows, colWidths=[65, 95, 60, 90, 230])
    t_ev.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#1e293b")),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 7.5),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#e2e8f0")),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
        ('PADDING', (0, 0), (-1, -1), 4),
    ]))
    story.append(t_ev)

    # Build Document
    doc.build(story)
    pdf_bytes = buffer.getvalue()
    buffer.close()
    return pdf_bytes

def export_processes_csv(processes: List[Dict[str, Any]]) -> str:
    """Generate CSV string of running processes."""
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["PID", "Name", "CPU (%)", "Memory (%)", "Executable Path", "Status", "User"])
    for p in processes:
        writer.writerow([
            p.get("pid"),
            p.get("name"),
            p.get("cpu_percent"),
            p.get("memory_percent"),
            p.get("exe"),
            p.get("status"),
            p.get("user")
        ])
    return output.getvalue()

def export_connections_csv(connections: List[Dict[str, Any]]) -> str:
    """Generate CSV string of active network sockets."""
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["PID", "Process", "Protocol", "Local Address", "Remote Address", "Status", "Suspicious", "Threat"])
    for c in connections:
        writer.writerow([
            c.get("pid"),
            c.get("process_name"),
            c.get("protocol"),
            c.get("local_address"),
            c.get("remote_address"),
            c.get("status"),
            c.get("is_suspicious"),
            c.get("threat_label")
        ])
    return output.getvalue()
