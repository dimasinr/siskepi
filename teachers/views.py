from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render

from teachers.forms import TeacherForm
from teachers.models import Teacher


@login_required
def teacher_list(request):
    query = request.GET.get('q', '').strip()
    status_filter = request.GET.get('status', 'all')

    qs = Teacher.objects.all().order_by('full_name')
    if query:
        qs = qs.filter(
            Q(full_name__icontains=query)
            | Q(teacher_code__icontains=query)
            | Q(subject_area__icontains=query)
        )
    if status_filter == 'active':
        qs = qs.filter(status_active=True)
    elif status_filter == 'inactive':
        qs = qs.filter(status_active=False)

    paginator = Paginator(qs, 15)
    page_obj = paginator.get_page(request.GET.get('page'))

    return render(request, 'teachers/list.html', {
        'page_obj': page_obj,
        'query': query,
        'status_filter': status_filter,
        'total_count': qs.count(),
    })


@login_required
def teacher_create(request):
    if request.method == 'POST':
        form = TeacherForm(request.POST)
        if form.is_valid():
            teacher = form.save()
            messages.success(request, f'Data guru "{teacher.full_name}" berhasil ditambahkan.')
            return redirect('teachers:list')
    else:
        form = TeacherForm()

    return render(request, 'teachers/form.html', {
        'form': form,
        'title': 'Tambah Data Guru',
        'submit_label': 'Simpan Guru',
    })


@login_required
def teacher_detail(request, pk):
    teacher = get_object_or_404(Teacher, pk=pk)
    teaching_schedules = teacher.teaching_schedules.all()
    availabilities = teacher.availabilities.all()
    duty_history = teacher.final_duty_records.all()[:20]

    return render(request, 'teachers/detail.html', {
        'teacher': teacher,
        'teaching_schedules': teaching_schedules,
        'availabilities': availabilities,
        'duty_history': duty_history,
    })


@login_required
def teacher_edit(request, pk):
    teacher = get_object_or_404(Teacher, pk=pk)
    if request.method == 'POST':
        form = TeacherForm(request.POST, instance=teacher)
        if form.is_valid():
            form.save()
            messages.success(request, f'Data guru "{teacher.full_name}" berhasil diperbarui.')
            return redirect('teachers:list')
    else:
        form = TeacherForm(instance=teacher)

    return render(request, 'teachers/form.html', {
        'form': form,
        'teacher': teacher,
        'title': f'Ubah Data Guru: {teacher.full_name}',
        'submit_label': 'Simpan Perubahan',
    })


@login_required
def teacher_toggle_active(request, pk):
    teacher = get_object_or_404(Teacher, pk=pk)
    if request.method == 'POST':
        teacher.status_active = not teacher.status_active
        teacher.save(update_fields=['status_active', 'updated_at'])
        status_label = 'diaktifkan' if teacher.status_active else 'dinonaktifkan'
        messages.success(request, f'Guru "{teacher.full_name}" berhasil {status_label}.')
    return redirect('teachers:list')
