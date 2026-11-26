from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, render

from accounts.models import SchoolSettings
from reports.services import generate_schedule_excel, generate_schedule_pdf
from scheduling.models import DutyPeriod


@login_required
def report_index(request):
    final_periods = DutyPeriod.objects.filter(status='final').prefetch_related('slots__assigned_teacher')
    return render(request, 'reports/index.html', {
        'final_periods': final_periods,
    })


@login_required
def export_pdf(request, period_id):
    period = get_object_or_404(DutyPeriod, pk=period_id)
    settings_obj = SchoolSettings.get_solo()
    pdf_bytes = generate_schedule_pdf(period, settings_obj)

    filename = f'jadwal_piket_{period.start_date:%Y%m%d}_{period.end_date:%Y%m%d}.pdf'
    response = HttpResponse(pdf_bytes, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    return response


@login_required
def export_excel(request, period_id):
    period = get_object_or_404(DutyPeriod, pk=period_id)
    settings_obj = SchoolSettings.get_solo()
    xlsx_bytes = generate_schedule_excel(period, settings_obj)

    filename = f'jadwal_piket_{period.start_date:%Y%m%d}_{period.end_date:%Y%m%d}.xlsx'
    response = HttpResponse(
        xlsx_bytes,
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    )
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    return response
