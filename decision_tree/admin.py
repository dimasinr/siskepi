from django.contrib import admin

from decision_tree.models import ModelTrainingRun


@admin.register(ModelTrainingRun)
class ModelTrainingRunAdmin(admin.ModelAdmin):
    list_display = ('version', 'model_status', 'dataset_size', 'accuracy', 'precision', 'recall', 'f1_score', 'trained_at')
    list_filter = ('model_status',)
    readonly_fields = ('trained_at',)
