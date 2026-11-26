from datetime import date, timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render

from accounts.models import SchoolSettings
from decision_tree.models import ModelTrainingRun
from scheduling.forms import GenerateScheduleForm
from scheduling.models import DutyPeriod, DutySlot
from scheduling.services import (
    finalize_duty_period,
    generate_schedule_for_period,
    get_fairness_count,
    validate_manual_slot_assignment,
)
from teachers.models import Teacher
from teaching_schedules.models import WEEKDAY_MAP


@login_required
def generate_view(request):
    latest_model = ModelTrainingRun.get_latest_valid()
    settings_obj = SchoolSettings.get_solo()

    if request.method == 'POST':
        form = GenerateScheduleForm(request.POST)
        selected_days = request.POST.getlist('school_days')
        if form.is_valid():
            start_date = form.cleaned_data['start_date']
            end_date = form.cleaned_data['end_date']

            valid_dates = []
            for d_str in selected_days:
                try:
                    d_obj = date.fromisoformat(d_str)
                except ValueError:
                    continue
                if start_date <= d_obj <= end_date:
                    valid_dates.append(d_obj.isoformat())

            if not valid_dates:
                messages.error(request, 'Pilih minimal satu hari sekolah yang berada dalam rentang periode.')
            elif not latest_model:
                messages.error(request, 'Model C4.5 belum tersedia atau tidak valid. Jalankan training terlebih dahulu.')
            else:
                name = form.cleaned_data['name'].strip() or f'Periode {start_date:%d/%m/%Y} - {end_date:%d/%m/%Y}'
                period = DutyPeriod.objects.create(
                    name=name,
                    start_date=start_date,
                    end_date=end_date,
                    selected_school_days=sorted(set(valid_dates)),
                    status='draft',
                )
                try:
                    generate_schedule_for_period(
                        period,
                        allow_repeat_fallback=form.cleaned_data['allow_repeat_fallback'],
                    )
                    dataset_rows = getattr(period, 'dataset_rows_added', 0)
                    messages.success(
                        request,
                        f'Draft jadwal piket berhasil di-generate. '
                        f'{dataset_rows} baris kandidat ditambahkan ke dataset historis.',
                    )
                    return redirect('scheduling:preview', pk=period.pk)
                except ValueError as exc:
                    period.delete()
                    messages.error(request, str(exc))
    else:
        form = GenerateScheduleForm()

    return render(request, 'scheduling/generate.html', {
        'form': form,
        'latest_model': latest_model,
        'settings_obj': settings_obj,
        'default_school_days_js': settings_obj.default_school_days or [0, 1, 2, 3, 4],
    })


@login_required
def preview_view(request, pk):
    period = get_object_or_404(DutyPeriod, pk=pk)
    settings_obj = SchoolSettings.get_solo()

    if request.method == 'POST':
        action = request.POST.get('action')

        if action == 'regenerate':
            if period.status == 'final':
                messages.error(request, 'Jadwal Final tidak dapat di-generate ulang tanpa membuat draft baru.')
            else:
                try:
                    allow_repeat = request.POST.get('allow_repeat_fallback') == '1'
                    generate_schedule_for_period(period, allow_repeat_fallback=allow_repeat)
                    dataset_rows = getattr(period, 'dataset_rows_added', 0)
                    messages.success(
                        request,
                        f'Draft jadwal berhasil di-generate ulang. '
                        f'{dataset_rows} baris dataset periode ini diperbarui.',
                    )
                except ValueError as exc:
                    messages.error(request, str(exc))
            return redirect('scheduling:preview', pk=period.pk)

        if action == 'update_slot':
            if period.status == 'final':
                messages.error(request, 'Jadwal Final tidak dapat diubah.')
                return redirect('scheduling:detail', pk=period.pk)

            slot = get_object_or_404(DutySlot, pk=request.POST.get('slot_id'), period=period)
            teacher_id = request.POST.get('teacher_id')
            teacher = Teacher.objects.filter(pk=teacher_id).first() if teacher_id else None
            force_override = request.POST.get('force_override') == '1'

            is_valid, warnings_list, evaluation = validate_manual_slot_assignment(slot, teacher)
            if not is_valid and not force_override:
                messages.error(
                    request,
                    f'Pilihan manual untuk {slot.duty_date:%d/%m/%Y} ditolak: ' + ' '.join(warnings_list),
                )
            else:
                slot.assigned_teacher = teacher
                slot.is_manual_override = True
                if teacher is None:
                    slot.slot_status = 'unfilled'
                    slot.classification_result = ''
                    slot.unfilled_reason = 'Dikosongkan manual oleh admin.'
                    slot.fairness_count_snapshot = 0
                else:
                    slot.classification_result = evaluation.c45_label if evaluation else ''
                    slot.fairness_count_snapshot = (
                        evaluation.fairness_count
                        if evaluation
                        else get_fairness_count(teacher, slot.duty_date, settings_obj.fairness_window_weeks)
                    )
                    if warnings_list:
                        slot.slot_status = 'warning_repeat'
                        slot.unfilled_reason = ' '.join(warnings_list)
                        messages.warning(request, f'Slot {slot.duty_date:%d/%m/%Y} diperbarui dengan peringatan: ' + ' '.join(warnings_list))
                    else:
                        slot.slot_status = 'filled'
                        slot.unfilled_reason = ''
                        messages.success(request, f'Slot {slot.duty_date:%d/%m/%Y} berhasil diubah ke {teacher.full_name}.')
                slot.save()
            return redirect('scheduling:preview', pk=period.pk)

        if action == 'finalize':
            try:
                finalize_duty_period(period)
                messages.success(request, 'Jadwal piket berhasil disimpan sebagai Jadwal Final dan dicatat ke histori.')
                return redirect('scheduling:detail', pk=period.pk)
            except ValueError as exc:
                messages.error(request, str(exc))
                return redirect('scheduling:preview', pk=period.pk)

    slots = list(period.slots.select_related('assigned_teacher').all())
    active_teachers = list(Teacher.objects.filter(status_active=True).order_by('full_name'))

    fairness_rows = []
    assigned_this_week = {}
    for s in slots:
        if s.assigned_teacher_id:
            assigned_this_week[s.assigned_teacher_id] = assigned_this_week.get(s.assigned_teacher_id, 0) + 1

    for t in active_teachers:
        hist_count = get_fairness_count(t, period.start_date, settings_obj.fairness_window_weeks)
        fairness_rows.append({
            'teacher': t,
            'hist_count': hist_count,
            'week_count': assigned_this_week.get(t.id, 0),
            'total_after': hist_count + assigned_this_week.get(t.id, 0),
        })
    fairness_rows.sort(key=lambda r: (r['total_after'], r['teacher'].full_name))

    return render(request, 'scheduling/preview.html', {
        'period': period,
        'slots': slots,
        'active_teachers': active_teachers,
        'fairness_rows': fairness_rows,
        'settings_obj': settings_obj,
        'weekday_map': WEEKDAY_MAP,
    })


@login_required
def history_view(request):
    status_filter = request.GET.get('status', '')
    date_from = request.GET.get('date_from', '')
    date_to = request.GET.get('date_to', '')

    qs = DutyPeriod.objects.prefetch_related('slots').all()
    if status_filter in {'draft', 'final'}:
        qs = qs.filter(status=status_filter)
    if date_from:
        qs = qs.filter(start_date__gte=date_from)
    if date_to:
        qs = qs.filter(end_date__lte=date_to)

    paginator = Paginator(qs, 15)
    page_obj = paginator.get_page(request.GET.get('page'))

    return render(request, 'scheduling/history.html', {
        'page_obj': page_obj,
        'status_filter': status_filter,
        'date_from': date_from,
        'date_to': date_to,
    })


@login_required
def detail_view(request, pk):
    period = get_object_or_404(DutyPeriod, pk=pk)
    slots = period.slots.select_related('assigned_teacher').all()
    settings_obj = SchoolSettings.get_solo()
    return render(request, 'scheduling/detail.html', {
        'period': period,
        'slots': slots,
        'settings_obj': settings_obj,
    })
