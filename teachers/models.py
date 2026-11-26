from django.core.exceptions import ValidationError
from django.db import models


class Teacher(models.Model):
    """Master data guru untuk penjadwalan piket."""

    teacher_code = models.CharField(
        max_length=30,
        unique=True,
        blank=True,
        null=True,
        verbose_name='Kode Guru',
    )
    full_name = models.CharField(
        max_length=150,
        verbose_name='Nama Lengkap',
    )
    nip = models.CharField(
        max_length=50,
        blank=True,
        verbose_name='NIP / NUPTK',
    )
    subject_area = models.CharField(
        max_length=100,
        blank=True,
        verbose_name='Mata Pelajaran',
    )
    phone = models.CharField(
        max_length=30,
        blank=True,
        verbose_name='No. Telepon',
    )
    status_active = models.BooleanField(
        default=True,
        verbose_name='Status Aktif',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['full_name']
        verbose_name = 'Guru'
        verbose_name_plural = 'Data Guru'

    def __str__(self):
        if self.teacher_code:
            return f'{self.full_name} ({self.teacher_code})'
        return self.full_name

    def clean(self):
        if self.teacher_code == '':
            self.teacher_code = None
        if self.full_name:
            self.full_name = self.full_name.strip()
            qs = Teacher.objects.filter(full_name__iexact=self.full_name)
            if self.pk:
                qs = qs.exclude(pk=self.pk)
            if qs.exists():
                raise ValidationError({'full_name': 'Guru dengan nama tersebut sudah terdaftar.'})
