import json
from django.shortcuts import render, redirect, get_object_or_404
from django.http import HttpResponse
from django.template.loader import render_to_string
from django.views.decorators.http import require_http_methods

from .forms import SignalUploadForm
from .models import SignalRecord
from . import signal_processing as sp


def dashboard(request):
    records = SignalRecord.objects.all()[:10]
    form = SignalUploadForm()
    return render(request, 'visualizer/dashboard.html', {
        'form': form,
        'records': records,
    })


import os
import json
from django.shortcuts import render, redirect, get_object_or_404
from django.http import HttpResponse
from django.template.loader import render_to_string
from django.views.decorators.http import require_http_methods

from .forms import SignalUploadForm
from .models import SignalRecord
from . import signal_processing as sp


@require_http_methods(["POST"])
def upload_signal(request):
    form = SignalUploadForm(request.POST, request.FILES)

    if form.is_valid():
        record = form.save(commit=False)
        if not record.title:
            record.title = record.file.name
        record.save()

        # ── Verify the file actually hit the disk ─────────────────────
        file_path = str(record.file.path)
        if not os.path.isfile(file_path):
            record.processing_error = (
                f"Upload succeeded but file is missing on disk.\n"
                f"Expected: {file_path}\n"
                f"MEDIA_ROOT = {record.file.storage.location}"
            )
            record.save()
        else:
            try:
                samples, sr = sp.load_signal(file_path)
                record.sample_rate = sr
                record.num_samples = len(samples)
                record.duration = len(samples) / sr if sr else 0
                record.processing_error = ''
                record.save()
            except Exception as exc:
                record.processing_error = str(exc)
                record.save()

        fresh_form = SignalUploadForm()
        records = SignalRecord.objects.all()[:10]
        html = render_to_string(
            'visualizer/partials/upload_response.html',
            {'form': fresh_form, 'records': records},
            request=request,
        )
        return HttpResponse(html)

    html = render_to_string(
        'visualizer/partials/upload_form.html',
        {'form': form},
        request=request,
    )
    return HttpResponse(html, status=422)

def record_detail(request, pk):
    record = get_object_or_404(SignalRecord, pk=pk)

    if record.processing_error:
        return render(request, 'visualizer/record_detail.html', {
            'record': record, 'error': record.processing_error,
        })

    try:
        samples, sr = sp.load_signal(record.file.path)
    except Exception as exc:
        return render(request, 'visualizer/record_detail.html', {
            'record': record, 'error': f"Could not load signal: {exc}",
        })

    waveform   = sp.waveform_data(samples, sr)
    spectrum   = sp.fft_spectrum(samples, sr)
    spectrogram = sp.spectrogram_data(samples, sr)

    return render(request, 'visualizer/record_detail.html', {
        'record': record,
        'waveform_json':    json.dumps(waveform),
        'spectrum_json':    json.dumps(spectrum),
        'spectrogram_json': json.dumps(spectrogram),
    })


def delete_record(request, pk):
    record = get_object_or_404(SignalRecord, pk=pk)
    if record.file:
        record.file.delete(save=False)
    record.delete()
    # Always redirect — HTMX follows the 302, fetches the dashboard,
    # and swaps it into <body> (thanks to hx-target="body" + hx-push-url).
    return redirect('dashboard')