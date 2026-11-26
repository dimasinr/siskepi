from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render

from teachers.models import Teacher
from teaching_schedules.forms import TeachingScheduleForm
from teaching_schedules.models import WEEKDAY_CHOICES, TeachingSchedule


@login_required
def schedule_list(request):
    teacher_id = request.GET.get('teacher', '')
    weekday = request.GET.get('weekday', '')

    qs = TeachingSchedule.objects.select_related('teacher').all()
    if teacher_id:
        qs = qs.filter(teacher_id=teacher_id)
    if weekday != '':
        qs = qs.filter(weekday=int(weekday))

    paginator = Paginator(qs, 20)
    page_obj = paginator.get_page(request.GET.get('page'))

    return render(request, 'teaching_schedules/list.html', {
        'page_obj': page_obj,
        'teachers': Teacher.objects.order_by('full_name'),
        'weekdays': WEEKDAY_CHOICES,
        'selected_teacher': teacher_id,
        'selected_weekday': weekday,
    })


@login_required
def schedule_create(request):
    if request.method == 'POST':
        form = TeachingScheduleForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Jadwal mengajar berhasil ditambahkan.')
            return redirect('teaching_schedules:list')
    else:
        form = TeachingScheduleForm()

    return render(request, 'teaching_schedules/form.html', {
        'form': form,
        'title': 'Tambah Jadwal Mengajar',
        'submit_label': 'Simpan Jadwal',
    })


@login_required
def schedule_edit(request, pk):
    obj = get_object_or_404(TeachingSchedule, pk=pk)
    if request.method == 'POST':
        form = TeachingScheduleForm(request.POST, instance=obj)
        if form.is_valid():
            form.save()
            messages.success(request, 'Jadwal mengajar berhasil diperbarui.')
            return redirect('teaching_schedules:list')
    else:
        form = TeachingScheduleForm(instance=obj)

    return render(request, 'teaching_schedules/form.html', {
        'form': form,
        'title': 'Ubah Jadwal Mengajar',
        'submit_label': 'Simpan Perubahan',
    })


@login_required
def schedule_delete(request, pk):
    obj = get_object_or_404(TeachingSchedule, pk=pk)
    if request.method == 'POST':
        obj.delete()
        messages.success(request, 'Jadwal mengajar berhasil dihapus.')
    return redirect('teaching_schedules:list')
