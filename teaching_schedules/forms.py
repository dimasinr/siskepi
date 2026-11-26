from django import forms

from teaching_schedules.models import TeachingSchedule


class TeachingScheduleForm(forms.ModelForm):
    class Meta:
        model = TeachingSchedule
        fields = [
            'teacher',
            'weekday',
            'specific_date',
            'start_time',
            'end_time',
            'subject',
            'classroom',
            'notes',
        ]
        widgets = {
            'teacher': forms.Select(attrs={'class': 'form-input'}),
            'weekday': forms.Select(attrs={'class': 'form-input'}),
            'specific_date': forms.DateInput(attrs={'type': 'date', 'class': 'form-input'}),
            'start_time': forms.TimeInput(attrs={'type': 'time', 'class': 'form-input'}),
            'end_time': forms.TimeInput(attrs={'type': 'time', 'class': 'form-input'}),
            'subject': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Contoh: Bahasa Indonesia'}),
            'classroom': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Contoh: XI RPL 1'}),
            'notes': forms.Textarea(attrs={'rows': 2, 'class': 'form-input'}),
        }
