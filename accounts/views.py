from datetime import timedelta

from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q
from django.shortcuts import redirect, render
from django.utils import timezone

from accounts.forms import AdminLoginForm, SchoolSettingsForm
from accounts.models import SchoolSettings
from decision_tree.models import ModelTrainingRun
from historical_data.models import TrainingDatasetRecord
from scheduling.models import DutyPeriod, FinalDutyRecord
from teachers.models import Teacher


def login_view(request):
    if request.user.is_authenticated:
        return redirect('accounts:dashboard')

    if request.method == 'POST':
        form = AdminLoginForm(request, data=request.POST)
        if form.is_valid():
            login(request, form.get_user())
            messages.success(request, 'Berhasil masuk ke sistem SISKEPI.')
            next_url = request.GET.get('next') or 'accounts:dashboard'
            return redirect(next_url)
    else:
        form = AdminLoginForm()

    return render(request, 'accounts/login.html', {'form': form})


@login_required
def logout_view(request):
    if request.method == 'POST':
        logout(request)
        messages.info(request, 'Anda telah keluar dari sistem.')
    return redirect('accounts:login')


@login_required
def dashboard_view(request):
    settings_obj = SchoolSettings.get_solo()
    active_teachers_count = Teacher.objects.filter(status_active=True).count()
    total_teachers_count = Teacher.objects.count()
    latest_model = ModelTrainingRun.get_latest_valid()
    dataset_count = TrainingDatasetRecord.objects.count()

    latest_final_period = DutyPeriod.objects.filter(status='final').prefetch_related('slots__assigned_teacher').first()
    latest_draft_period = DutyPeriod.objects.filter(status='draft').prefetch_related('slots__assigned_teacher').first()

    today = timezone.localdate()
    window_start = today - timedelta(weeks=settings_obj.fairness_window_weeks)
    fairness_summary = (
        Teacher.objects.filter(status_active=True)
        .annotate(
            duty_count=Count(
                'final_duty_records',
                filter=Q(
                    final_duty_records__duty_date__gte=window_start,
                    final_duty_records__duty_date__lte=today,
                ),
            )
        )
        .order_by('-duty_count', 'full_name')[:8]
    )

    display_period = latest_final_period or latest_draft_period
    filled_slots = 0
    total_slots = 0
    if display_period:
        slots = list(display_period.slots.all())
        total_slots = len(slots)
        filled_slots = sum(1 for s in slots if s.assigned_teacher_id is not None)

    context = {
        'settings_obj': settings_obj,
        'active_teachers_count': active_teachers_count,
        'total_teachers_count': total_teachers_count,
        'latest_model': latest_model,
        'dataset_count': dataset_count,
        'latest_final_period': latest_final_period,
        'latest_draft_period': latest_draft_period,
        'display_period': display_period,
        'filled_slots': filled_slots,
        'total_slots': total_slots,
        'fairness_summary': fairness_summary,
    }
    return render(request, 'accounts/dashboard.html', context)


@login_required
def settings_view(request):
    settings_obj = SchoolSettings.get_solo()
    if request.method == 'POST':
        form = SchoolSettingsForm(request.POST, instance=settings_obj)
        if form.is_valid():
            form.save()
            messages.success(request, 'Pengaturan sekolah dan scheduler berhasil disimpan.')
            return redirect('accounts:settings')
    else:
        form = SchoolSettingsForm(instance=settings_obj)

    return render(request, 'accounts/settings.html', {'form': form, 'settings_obj': settings_obj})
