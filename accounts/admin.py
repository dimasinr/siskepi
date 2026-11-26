from django.contrib import admin

from accounts.models import SchoolSettings


@admin.register(SchoolSettings)
class SchoolSettingsAdmin(admin.ModelAdmin):
    list_display = ('school_name', 'duty_start_time', 'duty_end_time', 'default_required_count', 'fairness_window_weeks')
