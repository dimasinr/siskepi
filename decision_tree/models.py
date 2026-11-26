from django.db import models


class ModelTrainingRun(models.Model):
    """Metadata dan hasil evaluasi model Decision Tree C4.5."""

    STATUS_CHOICES = [
        ('valid', 'Valid'),
        ('invalid', 'Tidak Valid'),
    ]

    version = models.CharField(max_length=50, verbose_name='Versi Model')
    trained_at = models.DateTimeField(auto_now_add=True, verbose_name='Tanggal Training')
    dataset_size = models.PositiveIntegerField(verbose_name='Jumlah Dataset')
    train_size = models.PositiveIntegerField(default=0, verbose_name='Jumlah Data Latih')
    test_size = models.PositiveIntegerField(default=0, verbose_name='Jumlah Data Uji')
    evaluation_method = models.CharField(
        max_length=80,
        default='Holdout 80/20 Stratified',
        verbose_name='Metode Evaluasi',
    )
    accuracy = models.FloatField(default=0.0, verbose_name='Accuracy')
    precision = models.FloatField(default=0.0, verbose_name='Precision')
    recall = models.FloatField(default=0.0, verbose_name='Recall')
    f1_score = models.FloatField(default=0.0, verbose_name='F1-Score')
    confusion_matrix_json = models.JSONField(default=dict, verbose_name='Confusion Matrix')
    tree_json = models.JSONField(default=dict, verbose_name='Struktur Pohon C4.5')
    rules_text = models.TextField(blank=True, verbose_name='Aturan Pohon Keputusan')
    feature_importances_json = models.JSONField(default=dict, verbose_name='Gain Ratio Fitur')
    model_status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='valid',
        verbose_name='Status Model',
    )
    notes = models.TextField(blank=True, verbose_name='Catatan')

    class Meta:
        ordering = ['-trained_at', '-id']
        verbose_name = 'Hasil Training C4.5'
        verbose_name_plural = 'Riwayat Training C4.5'

    def __str__(self):
        return f'{self.version} ({self.get_model_status_display()}) - Acc {self.accuracy:.2%}'

    @classmethod
    def get_latest_valid(cls):
        return cls.objects.filter(model_status='valid').order_by('-trained_at', '-id').first()
