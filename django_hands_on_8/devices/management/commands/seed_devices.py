from django.core.management.base import BaseCommand

from devices.models import Device

SEED_DEVICES = [
    {'device_id': 'RTR-001', 'device_name': 'Chennai Core Router', 'device_type': 'Router', 'ip_address': '10.10.1.1', 'status': 'Online', 'location': 'Chennai'},
    {'device_id': 'RTR-002', 'device_name': 'Bengaluru Edge Router', 'device_type': 'Router', 'ip_address': '10.20.1.1', 'status': 'Online', 'location': 'Bengaluru'},
    {'device_id': 'RTR-003', 'device_name': 'Hyderabad WAN Router', 'device_type': 'Router', 'ip_address': '10.30.1.1', 'status': 'Offline', 'location': 'Hyderabad'},
    {'device_id': 'RTR-004', 'device_name': 'Coimbatore Branch Router', 'device_type': 'Router', 'ip_address': '10.40.1.1', 'status': 'Online', 'location': 'Coimbatore'},
    {'device_id': 'RTR-005', 'device_name': 'Mumbai Gateway Router', 'device_type': 'Router', 'ip_address': '10.50.1.1', 'status': 'Online', 'location': 'Mumbai'},
    {'device_id': 'SW-001', 'device_name': 'Chennai Access Switch', 'device_type': 'Switch', 'ip_address': '10.10.2.1', 'status': 'Online', 'location': 'Chennai'},
    {'device_id': 'SW-002', 'device_name': 'Bengaluru Distribution Switch', 'device_type': 'Switch', 'ip_address': '10.20.2.1', 'status': 'Online', 'location': 'Bengaluru'},
    {'device_id': 'SW-003', 'device_name': 'Hyderabad Floor Switch', 'device_type': 'Switch', 'ip_address': '10.30.2.1', 'status': 'Offline', 'location': 'Hyderabad'},
    {'device_id': 'SW-004', 'device_name': 'Coimbatore Lab Switch', 'device_type': 'Switch', 'ip_address': '10.40.2.1', 'status': 'Offline', 'location': 'Coimbatore'},
    {'device_id': 'SW-005', 'device_name': 'Mumbai Core Switch', 'device_type': 'Switch', 'ip_address': '10.50.2.1', 'status': 'Online', 'location': 'Mumbai'},
    {'device_id': 'SRV-001', 'device_name': 'Chennai App Server', 'device_type': 'Server', 'ip_address': '10.10.3.10', 'status': 'Online', 'location': 'Chennai'},
    {'device_id': 'SRV-002', 'device_name': 'Bengaluru Database Server', 'device_type': 'Server', 'ip_address': '10.20.3.10', 'status': 'Online', 'location': 'Bengaluru'},
    {'device_id': 'SRV-003', 'device_name': 'Hyderabad Backup Server', 'device_type': 'Server', 'ip_address': '10.30.3.10', 'status': 'Online', 'location': 'Hyderabad'},
    {'device_id': 'SRV-004', 'device_name': 'Coimbatore File Server', 'device_type': 'Server', 'ip_address': '10.40.3.10', 'status': 'Online', 'location': 'Coimbatore'},
    {'device_id': 'SRV-005', 'device_name': 'Mumbai Monitoring Server', 'device_type': 'Server', 'ip_address': '10.50.3.10', 'status': 'Offline', 'location': 'Mumbai'},
]


class Command(BaseCommand):
    help = 'Seed 15 demo network devices. Existing records are never modified.'

    def handle(self, *args, **options):
        created = 0
        existing = 0
        for data in SEED_DEVICES:
            _, was_created = Device.objects.get_or_create(
                device_id=data['device_id'],
                defaults={k: v for k, v in data.items() if k != 'device_id'},
            )
            if was_created:
                created += 1
            else:
                existing += 1

        self.stdout.write(f'Created: {created}')
        self.stdout.write(f'Existing: {existing}')
        self.stdout.write(f'Total devices: {Device.objects.count()}')
        self.stdout.write(f'Online: {Device.objects.filter(status=Device.Status.ONLINE).count()}')
        self.stdout.write(f'Offline: {Device.objects.filter(status=Device.Status.OFFLINE).count()}')
        self.stdout.write(f'Locations: {Device.objects.values("location").distinct().count()}')
