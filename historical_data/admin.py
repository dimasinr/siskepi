from django.contrib import admin

from historical_data.models import TrainingDatasetRecord


@admin.register(TrainingDatasetRecord)
class TrainingDatasetRecordAdmin(admin.ModelAdmin):
    list_display = ('weekday_name', 'availability_status', 'teaching_conflict', 'duty_count_4weeks', 'teacher_active', 'target_label', 'source_file')
    list_filter = ('target_label', 'weekday_name', 'availability_status', 'teaching_conflict')
