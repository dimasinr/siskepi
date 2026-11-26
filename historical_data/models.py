from django.db import models


class TrainingDatasetRecord(models.Model):
    """Dataset historis berlabel untuk training dan evaluasi Decision Tree C4.5."""

    LABEL_CHOICES = [
        ('Layak', 'Layak'),
        ('Tidak Layak', 'Tidak Layak'),
    ]

    weekday_name = models.CharField(
        max_length=20,
        verbose_name='Hari',
    )
    availability_status = models.CharField(
        max_length=30,
        verbose_name='Ketersediaan',
    )
    teaching_conflict = models.CharField(
        max_length=30,
        verbose_name='Bentrok Mengajar',
    )
    duty_count_4weeks = models.IntegerField(
        verbose_name='Jumlah Piket 4 Minggu',
    )
    teacher_active = models.CharField(
        max_length=20,
        verbose_name='Status Aktif',
    )
    target_label = models.CharField(
        max_length=20,
        choices=LABEL_CHOICES,
        verbose_name='Label Kelayakan',
    )
    source_file = models.CharField(
        max_length=255,
        blank=True,
        verbose_name='Sumber File',
    )
    imported_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-imported_at', 'id']
        verbose_name = 'Data Training Historis'
        verbose_name_plural = 'Dataset Historis'

    def __str__(self):
        return (
            f'{self.weekday_name} | {self.availability_status} | '
            f'{self.teaching_conflict} | Piket={self.duty_count_4weeks} -> {self.target_label}'
        )
