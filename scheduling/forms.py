from datetime import date, timedelta

from django import forms

from accounts.models import SchoolSettings


class GenerateScheduleForm(forms.Form):
    name = forms.CharField(
        required=False,
        label='Nama Periode (Opsional)',
        widget=forms.TextInput(attrs={
            'class': 'form-input',
            'placeholder': 'Contoh: Piket Minggu Ke-1 Desember 2026',
        }),
    )
    start_date = forms.DateField(
        label='Tanggal Mulai Periode',
        widget=forms.DateInput(attrs={'type': 'date', 'class': 'form-input', 'id': 'id_start_date'}),
    )
    end_date = forms.DateField(
        label='Tanggal Selesai Periode',
        widget=forms.DateInput(attrs={'type': 'date', 'class': 'form-input', 'id': 'id_end_date'}),
    )
    allow_repeat_fallback = forms.BooleanField(
        required=False,
        label='Izinkan pengulangan guru dalam minggu yang sama jika kandidat tidak mencukupi',
        widget=forms.CheckboxInput(attrs={'class': 'h-4 w-4 rounded border-slate-300 text-indigo-600 focus:ring-indigo-500'}),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if not self.is_bound:
            today = date.today()
            next_monday = today + timedelta(days=(7 - today.weekday()))
            next_friday = next_monday + timedelta(days=4)
            self.fields['start_date'].initial = next_monday
            self.fields['end_date'].initial = next_friday
            self.fields['allow_repeat_fallback'].initial = SchoolSettings.get_solo().allow_weekly_repeat_fallback

    def clean(self):
        cleaned = super().clean()
        start = cleaned.get('start_date')
        end = cleaned.get('end_date')
        if start and end:
            if end < start:
                raise forms.ValidationError('Tanggal selesai harus sama dengan atau setelah tanggal mulai.')
            if (end - start).days > 14:
                raise forms.ValidationError('Rentang periode maksimal 14 hari.')
        return cleaned
