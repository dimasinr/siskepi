import io

import openpyxl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from teaching_schedules.models import WEEKDAY_MAP


def generate_schedule_pdf(period, settings_obj) -> bytes:
    """Bangun file PDF jadwal piket guru menggunakan ReportLab."""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=1.8 * cm,
        leftMargin=1.8 * cm,
        topMargin=1.8 * cm,
        bottomMargin=1.8 * cm,
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'TitleCenter',
        parent=styles['Heading1'],
        alignment=1,
        fontSize=14,
        spaceAfter=4,
    )
    subtitle_style = ParagraphStyle(
        'SubCenter',
        parent=styles['Normal'],
        alignment=1,
        fontSize=10,
        textColor=colors.HexColor('#334155'),
        spaceAfter=12,
    )
    normal_style = styles['Normal']

    elements = [
        Paragraph(settings_obj.school_name.upper(), title_style),
        Paragraph(settings_obj.school_address or '', subtitle_style),
        Paragraph('<b>JADWAL PIKET GURU MINGGUAN</b>', ParagraphStyle('H2', parent=styles['Heading2'], alignment=1, spaceAfter=4)),
        Paragraph(
            f'Periode: {period.name or ""} ({period.start_date:%d/%m/%Y} - {period.end_date:%d/%m/%Y}) | '
            f'Jam Piket: {settings_obj.duty_start_time:%H:%M} - {settings_obj.duty_end_time:%H:%M} WIB | '
            f'Status: {period.get_status_display()}',
            subtitle_style,
        ),
        Spacer(1, 8),
    ]

    table_data = [['No', 'Hari', 'Tanggal', 'Guru Bertugas', 'Kode', 'Status / Catatan']]
    slots = period.slots.select_related('assigned_teacher').all()
    for idx, slot in enumerate(slots, start=1):
        teacher_name = slot.assigned_teacher.full_name if slot.assigned_teacher else 'Belum Terisi'
        teacher_code = (slot.assigned_teacher.teacher_code or '-') if slot.assigned_teacher else '-'
        note = slot.get_slot_status_display()
        if slot.unfilled_reason:
            note = f'{note}: {slot.unfilled_reason}'
        table_data.append([
            str(idx),
            WEEKDAY_MAP.get(slot.weekday, '-'),
            slot.duty_date.strftime('%d/%m/%Y'),
            teacher_name,
            teacher_code,
            note,
        ])

    table = Table(table_data, colWidths=[1.0 * cm, 2.3 * cm, 2.6 * cm, 5.2 * cm, 2.0 * cm, 4.3 * cm])
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1e293b')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 9),
        ('ALIGN', (0, 0), (0, -1), 'CENTER'),
        ('ALIGN', (2, 0), (2, -1), 'CENTER'),
        ('ALIGN', (4, 0), (4, -1), 'CENTER'),
        ('FONTSIZE', (0, 1), (-1, -1), 9),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f8fafc')]),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#cbd5e1')),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
    ]))
    elements.append(table)
    elements.append(Spacer(1, 24))
    elements.append(Paragraph(f'Jakarta, {period.end_date:%d/%m/%Y}', normal_style))
    elements.append(Paragraph('Mengetahui, Koordinator Piket / Waka Kurikulum', normal_style))
    elements.append(Spacer(1, 36))
    elements.append(Paragraph('______________________________', normal_style))

    doc.build(elements)
    buffer.seek(0)
    return buffer.getvalue()


def generate_schedule_excel(period, settings_obj) -> bytes:
    """Bangun file Excel (.xlsx) jadwal piket guru menggunakan OpenPyXL."""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = 'Jadwal Piket'

    header_font = Font(bold=True, size=13, color='1E293B')
    sub_font = Font(size=10, color='475569')
    th_font = Font(bold=True, size=10, color='FFFFFF')
    th_fill = PatternFill(start_color='1E293B', end_color='1E293B', fill_type='solid')
    thin_border = Border(
        left=Side(style='thin', color='CBD5E1'),
        right=Side(style='thin', color='CBD5E1'),
        top=Side(style='thin', color='CBD5E1'),
        bottom=Side(style='thin', color='CBD5E1'),
    )

    ws['A1'] = settings_obj.school_name
    ws['A1'].font = header_font
    ws['A2'] = f'Jadwal Piket Guru Mingguan - {period.name}'
    ws['A2'].font = Font(bold=True, size=11)
    ws['A3'] = (
        f'Periode: {period.start_date:%d/%m/%Y} s/d {period.end_date:%d/%m/%Y} | '
        f'Jam Piket: {settings_obj.duty_start_time:%H:%M}-{settings_obj.duty_end_time:%H:%M} | '
        f'Status: {period.get_status_display()}'
    )
    ws['A3'].font = sub_font

    headers = ['No', 'Hari', 'Tanggal', 'Nama Guru Bertugas', 'Kode Guru', 'Klasifikasi C4.5', 'Status Slot', 'Catatan']
    row_idx = 5
    for col_idx, h in enumerate(headers, start=1):
        cell = ws.cell(row=row_idx, column=col_idx, value=h)
        cell.font = th_font
        cell.fill = th_fill
        cell.alignment = Alignment(horizontal='center', vertical='center')
        cell.border = thin_border

    slots = period.slots.select_related('assigned_teacher').all()
    for idx, slot in enumerate(slots, start=1):
        row_idx += 1
        values = [
            idx,
            WEEKDAY_MAP.get(slot.weekday, '-'),
            slot.duty_date.strftime('%d/%m/%Y'),
            slot.assigned_teacher.full_name if slot.assigned_teacher else 'Belum Terisi',
            (slot.assigned_teacher.teacher_code or '-') if slot.assigned_teacher else '-',
            slot.classification_result or '-',
            slot.get_slot_status_display(),
            slot.unfilled_reason or '-',
        ]
        for col_idx, val in enumerate(values, start=1):
            cell = ws.cell(row=row_idx, column=col_idx, value=val)
            cell.border = thin_border
            cell.alignment = Alignment(
                horizontal='center' if col_idx in {1, 3, 5, 6} else 'left',
                vertical='center',
            )

    widths = [6, 12, 14, 30, 14, 18, 22, 36]
    for col_idx, width in enumerate(widths, start=1):
        col_letter = openpyxl.utils.get_column_letter(col_idx)
        ws.column_dimensions[col_letter].width = width

    output = io.BytesIO()
    wb.save(output)
    output.seek(0)
    return output.getvalue()
