from django.contrib import admin
from .models import SignalRecord

@admin.register(SignalRecord)
class SignalRecordAdmin(admin.ModelAdmin):
    list_display = ('id', 'title', 'uploaded_at', 'duration', 'sample_rate', 'num_samples')
    list_filter = ('uploaded_at',)
    search_fields = ('title',)
    readonly_fields = ('duration', 'sample_rate', 'num_samples', 'processing_error')