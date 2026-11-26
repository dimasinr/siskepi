from django.contrib import admin

from scheduling.models import DutyPeriod, DutySlot, FinalDutyRecord


@admin.register(DutyPeriod)
class DutyPeriodAdmin(admin.ModelAdmin):
    list_display = ('name', 'start_date', 'end_date', 'status', 'created_at', 'finalized_at')
    list_filter = ('status',)


@admin.register(DutySlot)
class DutySlotAdmin(admin.ModelAdmin):
    list_display = ('period', 'duty_date', 'weekday', 'assigned_teacher', 'classification_result', 'slot_status')
    list_filter = ('slot_status', 'weekday')


@admin.register(FinalDutyRecord)
class FinalDutyRecordAdmin(admin.ModelAdmin):
    list_display = ('duty_date', 'weekday', 'teacher_name_snapshot', 'source', 'period')
    list_filter = ('source', 'weekday')
    search_fields = ('teacher_name_snapshot',)
