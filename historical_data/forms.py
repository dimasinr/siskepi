from django import forms

from historical_data.models import TrainingDatasetRecord


class TrainingDatasetRecordForm(forms.ModelForm):
    WEEKDAY_OPTIONS = [
        ('Senin', 'Senin'),
        ('Selasa', 'Selasa'),
        ('Rabu', 'Rabu'),
        ('Kamis', 'Kamis'),
        ('Jumat', 'Jumat'),
        ('Sabtu', 'Sabtu'),
    ]
    AVAIL_OPTIONS = [
        ('Tersedia', 'Tersedia'),
        ('Tidak Tersedia', 'Tidak Tersedia'),
    ]
    CONFLICT_OPTIONS = [
        ('Tidak Bentrok', 'Tidak Bentrok'),
        ('Bentrok', 'Bentrok'),
    ]
    ACTIVE_OPTIONS = [
        ('Aktif', 'Aktif'),
        ('Nonaktif', 'Nonaktif'),
    ]

    weekday_name = forms.ChoiceField(choices=WEEKDAY_OPTIONS, label='Hari', widget=forms.Select(attrs={'class': 'form-input'}))
    availability_status = forms.ChoiceField(choices=AVAIL_OPTIONS, label='Ketersediaan', widget=forms.Select(attrs={'class': 'form-input'}))
    teaching_conflict = forms.ChoiceField(choices=CONFLICT_OPTIONS, label='Bentrok Mengajar', widget=forms.Select(attrs={'class': 'form-input'}))
    teacher_active = forms.ChoiceField(choices=ACTIVE_OPTIONS, label='Status Aktif', widget=forms.Select(attrs={'class': 'form-input'}))

    class Meta:
        model = TrainingDatasetRecord
        fields = [
            'weekday_name',
            'availability_status',
            'teaching_conflict',
            'duty_count_4weeks',
            'teacher_active',
            'target_label',
        ]
        widgets = {
            'duty_count_4weeks': forms.NumberInput(attrs={'min': 0, 'max': 20, 'class': 'form-input'}),
            'target_label': forms.Select(attrs={'class': 'form-input'}),
        }


class DatasetImportForm(forms.Form):
    file = forms.FileField(
        label='File Dataset (.csv atau .xlsx)',
        widget=forms.FileInput(attrs={'accept': '.csv,.xlsx', 'class': 'form-input'}),
    )
    replace_existing = forms.BooleanField(
        required=False,
        label='Ganti seluruh dataset lama',
        widget=forms.CheckboxInput(attrs={'class': 'h-4 w-4 rounded border-slate-300 text-indigo-600 focus:ring-indigo-500'}),
    )
