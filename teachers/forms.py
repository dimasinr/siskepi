from django import forms

from teachers.models import Teacher


class TeacherForm(forms.ModelForm):
    class Meta:
        model = Teacher
        fields = [
            'teacher_code',
            'full_name',
            'nip',
            'subject_area',
            'phone',
            'status_active',
        ]
        widgets = {
            'teacher_code': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Contoh: GR-001'}),
            'full_name': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Nama lengkap beserta gelar'}),
            'nip': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Opsional'}),
            'subject_area': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Contoh: Matematika / Produktif RPL'}),
            'phone': forms.TextInput(attrs={'class': 'form-input', 'placeholder': '08xxxxxxxxxx'}),
            'status_active': forms.CheckboxInput(attrs={'class': 'h-4 w-4 rounded border-slate-300 text-indigo-600 focus:ring-indigo-500'}),
        }
