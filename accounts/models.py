from datetime import time

from django.db import models


def _default_school_days():
    return [0, 1, 2, 3, 4]  # Senin s/d Jumat


class SchoolSettings(models.Model):
    """Konfigurasi dasar sekolah dan parameter scheduler."""

    TIE_BREAKER_CHOICES = [
        ('full_name', 'Alfabetis Nama Guru (A-Z)'),
        ('teacher_code', 'Kode Guru'),
        ('random_seeded', 'Acak Deterministik (Seeded)'),
    ]

    school_name = models.CharField(
        max_length=200,
        default='SMK Mahadhika 4 Jakarta',
        verbose_name='Nama Sekolah',
    )
    school_address = models.CharField(
        max_length=255,
        default='Jl. Raya Bogor Km. 24, Jakarta Timur',
        blank=True,
        verbose_name='Alamat Sekolah',
    )
    duty_start_time = models.TimeField(
        default=time(7, 0),
        verbose_name='Jam Mulai Piket',
    )
    duty_end_time = models.TimeField(
        default=time(15, 0),
        verbose_name='Jam Selesai Piket',
    )
    default_required_count = models.PositiveIntegerField(
        default=1,
        verbose_name='Jumlah Petugas per Hari',
    )
    fairness_window_weeks = models.PositiveIntegerField(
        default=4,
        verbose_name='Jendela Pemerataan (Minggu)',
    )
    allow_weekly_repeat_fallback = models.BooleanField(
        default=False,
        verbose_name='Izinkan Pengulangan Mingguan sebagai Fallback',
    )
    default_school_days = models.JSONField(
        default=_default_school_days,
        verbose_name='Hari Sekolah Default',
        help_text='Daftar hari sekolah (0=Senin … 5=Sabtu) yang otomatis dipilih saat generate jadwal.',
    )
    tie_breaker_rule = models.CharField(
        max_length=30,
        choices=TIE_BREAKER_CHOICES,
        default='full_name',
        verbose_name='Aturan Tie-Breaker',
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Pengaturan Sekolah'
        verbose_name_plural = 'Pengaturan Sekolah'

    def __str__(self):
        return self.school_name

    @classmethod
    def get_solo(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj
