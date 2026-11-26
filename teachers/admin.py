from django.contrib import admin

from teachers.models import Teacher


@admin.register(Teacher)
class TeacherAdmin(admin.ModelAdmin):
    list_display = ('teacher_code', 'full_name', 'subject_area', 'status_active', 'updated_at')
    list_filter = ('status_active',)
    search_fields = ('full_name', 'teacher_code', 'nip', 'subject_area')
    ordering = ('full_name',)
