from django.contrib import admin

from availability.models import TeacherAvailability


@admin.register(TeacherAvailability)
class TeacherAvailabilityAdmin(admin.ModelAdmin):
    list_display = ('teacher', 'date', 'weekday', 'available_status', 'updated_at')
    list_filter = ('available_status', 'weekday')
    search_fields = ('teacher__full_name', 'notes')
