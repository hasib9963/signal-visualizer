from django import forms
from .models import SignalRecord


class SignalUploadForm(forms.ModelForm):
    class Meta:
        model = SignalRecord
        fields = ['title', 'file']
        widgets = {
            'title': forms.TextInput(attrs={
                'placeholder': 'e.g., EMG recording, music clip, sensor data…',
                'class': (
                    'w-full px-4 py-3 rounded-xl bg-slate-800 border border-slate-700 '
                    'text-slate-100 placeholder-slate-500 focus:outline-none '
                    'focus:ring-2 focus:ring-cyan-500 transition'
                ),
            }),
            # ─────────────────────────────────────────────────────────────
            # FILE INPUT — invisible overlay covering the whole drop zone.
            # • x-ref          : exposes it to Alpine as $refs.fileInput
            # • opacity-0      : invisible but still receives clicks + drops
            # • absolute inset-0: covers the parent (drop zone) fully
            # • @change        : keeps the display name in sync when picked
            # ─────────────────────────────────────────────────────────────
            'file': forms.FileInput(attrs={
            'class': 'absolute inset-0 w-full h-full opacity-0 cursor-pointer',
            'id': 'signal-file-input',
            'x-ref': 'fileInput',
            'accept': '.wav,.mp3,.flac,.ogg,.npy,.csv',
            '@change': "fileName = $event.target.files.length ? $event.target.files[0].name : ''",
        }),
        }

    def clean_file(self):
        file = self.cleaned_data.get('file')
        if file:
            if file.size > 50 * 1024 * 1024:
                raise forms.ValidationError("File too large. Maximum size is 50 MB.")
            allowed = ('.wav', '.mp3', '.flac', '.ogg', '.npy', '.csv')
            if not file.name.lower().endswith(allowed):
                raise forms.ValidationError(
                    f"Unsupported file type. Allowed: {', '.join(allowed)}"
                )
        return file