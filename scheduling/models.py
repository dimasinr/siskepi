from django.db import models

from teachers.models import Teacher
from teaching_schedules.models import WEEKDAY_CHOICES, WEEKDAY_MAP


class DutyPeriod(models.Model):
    """Periode penjadwalan piket mingguan."""

    STATUS_CHOICES = [
        ('draft', 'Draft'),
        ('final', 'Final'),
    ]

    name = models.CharField(
        max_length=120,
        blank=True,
        verbose_name='Nama Periode',
    )
    start_date = models.DateField(verbose_name='Tanggal Mulai')
    end_date = models.DateField(verbose_name='Tanggal Selesai')
    selected_school_days = models.JSONField(
        default=list,
        verbose_name='Hari Sekolah Terpilih',
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='draft',
        verbose_name='Status Jadwal',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    finalized_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-start_date', '-created_at']
        verbose_name = 'Periode Piket'
        verbose_name_plural = 'Periode Piket'

    def __str__(self):
        label = self.name or f'{self.start_date:%d/%m/%Y} - {self.end_date:%d/%m/%Y}'
        return f'{label} [{self.get_status_display()}]'


class DutySlot(models.Model):
    """Slot piket harian dalam suatu periode jadwal."""

    SLOT_STATUS_CHOICES = [
        ('filled', 'Terisi'),
        ('unfilled', 'Kosong'),
        ('warning_repeat', 'Terisi (Pengulangan Mingguan)'),
    ]

    period = models.ForeignKey(
        DutyPeriod,
        on_delete=models.CASCADE,
        related_name='slots',
        verbose_name='Periode',
    )
    duty_date = models.DateField(verbose_name='Tanggal Piket')
    weekday = models.IntegerField(choices=WEEKDAY_CHOICES, verbose_name='Hari')
    required_count = models.PositiveIntegerField(default=1, verbose_name='Kebutuhan Petugas')
    assigned_teacher = models.ForeignKey(
        Teacher,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='duty_slots',
        verbose_name='Guru Bertugas',
    )
    classification_result = models.CharField(
        max_length=20,
        blank=True,
        verbose_name='Hasil Klasifikasi C4.5',
    )
    slot_status = models.CharField(
        max_length=30,
        choices=SLOT_STATUS_CHOICES,
        default='unfilled',
        verbose_name='Status Slot',
    )
    unfilled_reason = models.TextField(blank=True, verbose_name='Alasan / Catatan')
    fairness_count_snapshot = models.IntegerField(
        default=0,
        verbose_name='Jumlah Piket 4 Minggu Sebelumnya',
    )
    is_manual_override = models.BooleanField(
        default=False,
        verbose_name='Diubah Manual',
    )

    class Meta:
        ordering = ['duty_date', 'id']
        verbose_name = 'Slot Piket'
        verbose_name_plural = 'Slot Piket'

    def __str__(self):
        teacher_name = self.assigned_teacher.full_name if self.assigned_teacher else 'Belum Terisi'
        return f'{self.duty_date:%d/%m/%Y} ({WEEKDAY_MAP.get(self.weekday, "-")}) - {teacher_name}'


class FinalDutyRecord(models.Model):
    """Catatan histori piket final untuk perhitungan fairness 4 minggu."""

    SOURCE_CHOICES = [
        ('final_schedule', 'Jadwal Final'),
        ('historical_import', 'Import Historis'),
    ]

    period = models.ForeignKey(
        DutyPeriod,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='final_records',
        verbose_name='Periode',
    )
    teacher = models.ForeignKey(
        Teacher,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='final_duty_records',
        verbose_name='Guru',
    )
    teacher_name_snapshot = models.CharField(max_length=150, verbose_name='Nama Guru')
    duty_date = models.DateField(verbose_name='Tanggal Piket')
    weekday = models.IntegerField(choices=WEEKDAY_CHOICES, verbose_name='Hari')
    source = models.CharField(
        max_length=30,
        choices=SOURCE_CHOICES,
        default='final_schedule',
        verbose_name='Sumber Data',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-duty_date', 'teacher_name_snapshot']
        verbose_name = 'Riwayat Piket Final'
        verbose_name_plural = 'Riwayat Piket Final'

    def __str__(self):
        return f'{self.duty_date:%d/%m/%Y} - {self.teacher_name_snapshot}'
