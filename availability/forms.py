from django import forms

from availability.models import TeacherAvailability


class TeacherAvailabilityForm(forms.ModelForm):
    class Meta:
        model = TeacherAvailability
        fields = [
            'teacher',
            'date',
            'weekday',
            'available_status',
            'notes',
        ]
        widgets = {
            'teacher': forms.Select(attrs={'class': 'form-input'}),
            'date': forms.DateInput(attrs={'type': 'date', 'class': 'form-input'}),
            'weekday': forms.Select(attrs={'class': 'form-input'}),
            'available_status': forms.Select(attrs={'class': 'form-input'}),
            'notes': forms.Textarea(attrs={'rows': 2, 'class': 'form-input', 'placeholder': 'Alasan izin / dinas luar (opsional)'}),
        }
