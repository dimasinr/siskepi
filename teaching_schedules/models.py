from django.core.exceptions import ValidationError
from django.db import models

from teachers.models import Teacher

WEEKDAY_CHOICES = [
    (0, 'Senin'),
    (1, 'Selasa'),
    (2, 'Rabu'),
    (3, 'Kamis'),
    (4, 'Jumat'),
    (5, 'Sabtu'),
    (6, 'Minggu'),
]

WEEKDAY_MAP = dict(WEEKDAY_CHOICES)


class TeachingSchedule(models.Model):
    """Jadwal mengajar guru untuk pengecekan bentrok piket."""

    teacher = models.ForeignKey(
        Teacher,
        on_delete=models.CASCADE,
        related_name='teaching_schedules',
        verbose_name='Guru',
    )
    weekday = models.IntegerField(
        choices=WEEKDAY_CHOICES,
        null=True,
        blank=True,
        verbose_name='Hari',
    )
    specific_date = models.DateField(
        null=True,
        blank=True,
        verbose_name='Tanggal Spesifik (Opsional)',
    )
    start_time = models.TimeField(verbose_name='Jam Mulai')
    end_time = models.TimeField(verbose_name='Jam Selesai')
    subject = models.CharField(
        max_length=120,
        blank=True,
        verbose_name='Mata Pelajaran',
    )
    classroom = models.CharField(
        max_length=80,
        blank=True,
        verbose_name='Kelas',
    )
    notes = models.TextField(blank=True, verbose_name='Catatan')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['weekday', 'specific_date', 'start_time', 'teacher__full_name']
        verbose_name = 'Jadwal Mengajar'
        verbose_name_plural = 'Jadwal Mengajar'

    def __str__(self):
        day_label = (
            self.specific_date.strftime('%d/%m/%Y')
            if self.specific_date
            else WEEKDAY_MAP.get(self.weekday, '-')
        )
        return f'{self.teacher.full_name} - {day_label} ({self.start_time:%H:%M}-{self.end_time:%H:%M})'

    def clean(self):
        if self.weekday is None and self.specific_date is None:
            raise ValidationError('Pilih hari atau tanggal spesifik untuk jadwal mengajar.')
        if self.start_time and self.end_time and self.end_time <= self.start_time:
            raise ValidationError({'end_time': 'Jam selesai harus lebih besar dari jam mulai.'})
