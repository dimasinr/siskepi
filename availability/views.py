from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render

from availability.forms import TeacherAvailabilityForm
from availability.models import TeacherAvailability
from teachers.models import Teacher


@login_required
def availability_list(request):
    teacher_id = request.GET.get('teacher', '')
    status = request.GET.get('status', '')

    qs = TeacherAvailability.objects.select_related('teacher').all()
    if teacher_id:
        qs = qs.filter(teacher_id=teacher_id)
    if status:
        qs = qs.filter(available_status=status)

    paginator = Paginator(qs, 20)
    page_obj = paginator.get_page(request.GET.get('page'))

    return render(request, 'availability/list.html', {
        'page_obj': page_obj,
        'teachers': Teacher.objects.order_by('full_name'),
        'selected_teacher': teacher_id,
        'selected_status': status,
    })


@login_required
def availability_create(request):
    if request.method == 'POST':
        form = TeacherAvailabilityForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Data ketersediaan guru berhasil disimpan.')
            return redirect('availability:list')
    else:
        form = TeacherAvailabilityForm()

    return render(request, 'availability/form.html', {
        'form': form,
        'title': 'Tambah Ketersediaan Guru',
        'submit_label': 'Simpan Ketersediaan',
    })


@login_required
def availability_edit(request, pk):
    obj = get_object_or_404(TeacherAvailability, pk=pk)
    if request.method == 'POST':
        form = TeacherAvailabilityForm(request.POST, instance=obj)
        if form.is_valid():
            form.save()
            messages.success(request, 'Data ketersediaan guru berhasil diperbarui.')
            return redirect('availability:list')
    else:
        form = TeacherAvailabilityForm(instance=obj)

    return render(request, 'availability/form.html', {
        'form': form,
        'title': 'Ubah Ketersediaan Guru',
        'submit_label': 'Simpan Perubahan',
    })


@login_required
def availability_delete(request, pk):
    obj = get_object_or_404(TeacherAvailability, pk=pk)
    if request.method == 'POST':
        obj.delete()
        messages.success(request, 'Data ketersediaan berhasil dihapus.')
    return redirect('availability:list')
