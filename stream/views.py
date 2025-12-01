from django.shortcuts import render
from django.conf import settings
from django.utils.timezone import now

# Create your views here.
def stream(request):
    return render(render, 'stream/index.html', {})