from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render

from decision_tree.services import validate_training_dataset
from historical_data.forms import DatasetImportForm, TrainingDatasetRecordForm
from historical_data.models import TrainingDatasetRecord
from historical_data.services import import_dataset_file


@login_required
def dataset_list(request):
    label_filter = request.GET.get('label', '')
    qs = TrainingDatasetRecord.objects.all()
    if label_filter:
        qs = qs.filter(target_label=label_filter)

    validation = validate_training_dataset()

    paginator = Paginator(qs, 25)
    page_obj = paginator.get_page(request.GET.get('page'))

    return render(request, 'historical_data/list.html', {
        'page_obj': page_obj,
        'validation': validation,
        'label_filter': label_filter,
        'import_form': DatasetImportForm(),
    })


@login_required
def dataset_create(request):
    if request.method == 'POST':
        form = TrainingDatasetRecordForm(request.POST)
        if form.is_valid():
            rec = form.save(commit=False)
            rec.source_file = 'Input Manual'
            rec.save()
            messages.success(request, 'Baris dataset historis berhasil ditambahkan.')
            return redirect('historical_data:list')
    else:
        form = TrainingDatasetRecordForm()

    return render(request, 'historical_data/form.html', {
        'form': form,
        'title': 'Tambah Data Historis',
        'submit_label': 'Simpan Data',
    })


@login_required
def dataset_import(request):
    if request.method == 'POST':
        form = DatasetImportForm(request.POST, request.FILES)
        if form.is_valid():
            result = import_dataset_file(
                form.cleaned_data['file'],
                replace_existing=form.cleaned_data['replace_existing'],
            )
            if result.created_count > 0:
                messages.success(request, f'{result.created_count} baris dataset berhasil diimpor.')
            for err in result.errors:
                messages.warning(request, err)
        else:
            messages.error(request, 'File import tidak valid.')
    return redirect('historical_data:list')


@login_required
def dataset_delete(request, pk):
    rec = get_object_or_404(TrainingDatasetRecord, pk=pk)
    if request.method == 'POST':
        rec.delete()
        messages.success(request, 'Baris dataset berhasil dihapus.')
    return redirect('historical_data:list')
