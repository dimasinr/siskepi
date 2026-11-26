from django.core.exceptions import ValidationError
from django.db import models

from teachers.models import Teacher
from teaching_schedules.models import WEEKDAY_CHOICES, WEEKDAY_MAP


class TeacherAvailability(models.Model):
    """Ketersediaan guru per tanggal atau per hari mingguan."""

    STATUS_CHOICES = [
        ('available', 'Tersedia'),
        ('unavailable', 'Tidak Tersedia'),
    ]

    teacher = models.ForeignKey(
        Teacher,
        on_delete=models.CASCADE,
        related_name='availabilities',
        verbose_name='Guru',
    )
    date = models.DateField(
        null=True,
        blank=True,
        verbose_name='Tanggal Spesifik',
    )
    weekday = models.IntegerField(
        choices=WEEKDAY_CHOICES,
        null=True,
        blank=True,
        verbose_name='Hari (Pola Mingguan)',
    )
    available_status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='available',
        verbose_name='Status Ketersediaan',
    )
    notes = models.TextField(blank=True, verbose_name='Catatan')
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['teacher__full_name', 'date', 'weekday']
        verbose_name = 'Ketersediaan Guru'
        verbose_name_plural = 'Ketersediaan Guru'

    def __str__(self):
        target = self.date.strftime('%d/%m/%Y') if self.date else WEEKDAY_MAP.get(self.weekday, '-')
        return f'{self.teacher.full_name} - {target}: {self.get_available_status_display()}'

    def clean(self):
        if self.date is None and self.weekday is None:
            raise ValidationError('Pilih tanggal spesifik atau hari mingguan.')
