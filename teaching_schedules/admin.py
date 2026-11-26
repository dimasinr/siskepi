from django.contrib import admin

from teaching_schedules.models import TeachingSchedule


@admin.register(TeachingSchedule)
class TeachingScheduleAdmin(admin.ModelAdmin):
    list_display = ('teacher', 'weekday', 'specific_date', 'start_time', 'end_time', 'subject', 'classroom')
    list_filter = ('weekday', 'teacher')
    search_fields = ('teacher__full_name', 'subject', 'classroom')
