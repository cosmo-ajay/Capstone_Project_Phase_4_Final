from django.db.models import Q
from django.shortcuts import render

from .models import Device


def dashboard(request):
    context = {
        'total_devices': Device.objects.count(),
        'online_devices': Device.objects.filter(status=Device.Status.ONLINE).count(),
        'offline_devices': Device.objects.filter(status=Device.Status.OFFLINE).count(),
        'locations': Device.objects.values('location').distinct().count(),
    }
    return render(request, 'devices/dashboard.html', context)


def device_list(request):
    query = request.GET.get('q', '').strip()
    device_type = request.GET.get('device_type', '')
    status = request.GET.get('status', '')

    devices = Device.objects.all()
    if query:
        devices = devices.filter(
            Q(device_name__icontains=query)
            | Q(device_id__icontains=query)
            | Q(ip_address__icontains=query)
            | Q(location__icontains=query)
        )
    if device_type in Device.DeviceType.values:
        devices = devices.filter(device_type=device_type)
    if status in Device.Status.values:
        devices = devices.filter(status=status)

    context = {
        'devices': devices,
        'query': query,
        'selected_type': device_type,
        'selected_status': status,
        'device_types': Device.DeviceType.choices,
        'statuses': Device.Status.choices,
        'total_count': Device.objects.count(),
    }
    return render(request, 'devices/device_list.html', context)
