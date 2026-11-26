from django import forms
from django.contrib.auth.forms import AuthenticationForm

from accounts.models import SchoolSettings


class AdminLoginForm(AuthenticationForm):
    username = forms.CharField(
        label='Username',
        widget=forms.TextInput(attrs={
            'class': 'w-full rounded-lg border border-slate-300 px-3.5 py-2.5 text-sm focus:border-indigo-500 focus:ring-2 focus:ring-indigo-200 outline-none',
            'placeholder': 'Masukkan username admin',
            'autofocus': True,
        }),
    )
    password = forms.CharField(
        label='Password',
        widget=forms.PasswordInput(attrs={
            'class': 'w-full rounded-lg border border-slate-300 px-3.5 py-2.5 text-sm focus:border-indigo-500 focus:ring-2 focus:ring-indigo-200 outline-none',
            'placeholder': 'Masukkan password',
        }),
    )


WEEKDAY_FORM_CHOICES = [
    ('0', 'Senin'),
    ('1', 'Selasa'),
    ('2', 'Rabu'),
    ('3', 'Kamis'),
    ('4', 'Jumat'),
    ('5', 'Sabtu'),
]


class SchoolSettingsForm(forms.ModelForm):
    default_school_days_field = forms.MultipleChoiceField(
        choices=WEEKDAY_FORM_CHOICES,
        widget=forms.CheckboxSelectMultiple,
        required=False,
        label='Hari Sekolah Default',
        help_text='Hari yang otomatis dipilih saat Generate jadwal (jumlah slot = jumlah hari terpilih).',
    )

    class Meta:
        model = SchoolSettings
        fields = [
            'school_name',
            'school_address',
            'duty_start_time',
            'duty_end_time',
            'default_required_count',
            'fairness_window_weeks',
            'allow_weekly_repeat_fallback',
            'tie_breaker_rule',
        ]
        widgets = {
            'school_name': forms.TextInput(attrs={'class': 'form-input'}),
            'school_address': forms.TextInput(attrs={'class': 'form-input'}),
            'duty_start_time': forms.TimeInput(format='%H:%M', attrs={'type': 'time', 'class': 'form-input'}),
            'duty_end_time': forms.TimeInput(format='%H:%M', attrs={'type': 'time', 'class': 'form-input'}),
            'default_required_count': forms.NumberInput(attrs={'min': 1, 'max': 10, 'class': 'form-input'}),
            'fairness_window_weeks': forms.NumberInput(attrs={'min': 1, 'max': 12, 'class': 'form-input'}),
            'allow_weekly_repeat_fallback': forms.CheckboxInput(attrs={'class': 'h-4 w-4 rounded border-slate-300 text-indigo-600 focus:ring-indigo-500'}),
            'tie_breaker_rule': forms.Select(attrs={'class': 'form-input'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk:
            self.fields['default_school_days_field'].initial = [
                str(d) for d in (self.instance.default_school_days or [])
            ]

    def save(self, commit=True):
        instance = super().save(commit=False)
        instance.default_school_days = sorted(
            int(d) for d in self.cleaned_data.get('default_school_days_field', [])
        )
        if commit:
            instance.save()
        return instance
