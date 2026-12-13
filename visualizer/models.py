from django.db import models
from django.utils import timezone

class SignalRecord(models.Model):
    """Stores an uploaded signal file and its processing metadata."""
    title = models.CharField(max_length=200, blank=True)
    file = models.FileField(upload_to='signals/%Y/%m/%d/')
    uploaded_at = models.DateTimeField(default=timezone.now)
    duration = models.FloatField(null=True, blank=True, help_text="Duration in seconds")
    sample_rate = models.IntegerField(null=True, blank=True, help_text="Sampling rate (Hz)")
    num_samples = models.IntegerField(null=True, blank=True)
    processing_error = models.TextField(blank=True)

    class Meta:
        ordering = ['-uploaded_at']

    def __str__(self):
        return self.title or f"Signal #{self.pk} — {self.uploaded_at.strftime('%Y-%m-%d %H:%M')}"

    @property
    def filename(self):
        return self.file.name.split('/')[-1] if self.file else ''