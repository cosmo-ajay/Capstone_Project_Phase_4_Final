from io import StringIO

from django.contrib.admin.sites import site
from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse

from .models import Device


def make_device(**overrides):
    data = {
        'device_id': 'TEST-001',
        'device_name': 'Test Router',
        'device_type': Device.DeviceType.ROUTER,
        'ip_address': '10.0.0.1',
        'location': 'Chennai',
    }
    data.update(overrides)
    return Device.objects.create(**data)


class DeviceModelTests(TestCase):
    def test_default_status_is_online(self):
        self.assertEqual(make_device().status, Device.Status.ONLINE)

    def test_device_id_must_be_unique(self):
        make_device()
        with self.assertRaises(IntegrityError), transaction.atomic():
            make_device(device_name='Duplicate')

    def test_str_shows_id_and_name(self):
        self.assertEqual(str(make_device()), 'TEST-001 - Test Router')

    def test_device_is_registered_in_admin(self):
        self.assertIn(Device, site._registry)


class DashboardAndInventoryTests(TestCase):
    def setUp(self):
        make_device(device_id='R-1', device_name='Alpha Core', device_type='Router', ip_address='10.1.1.1', location='Chennai')
        make_device(device_id='S-1', device_name='Beta Switch', device_type='Switch', ip_address='10.1.1.2', status='Offline', location='Mumbai')
        make_device(device_id='V-1', device_name='Gamma Server', device_type='Server', ip_address='10.1.1.3', location='Chennai')

    def test_dashboard_counts_come_from_database(self):
        response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.context['total_devices'], 3)
        self.assertEqual(response.context['online_devices'], 2)
        self.assertEqual(response.context['offline_devices'], 1)
        self.assertEqual(response.context['locations'], 2)

    def test_inventory_lists_all_devices(self):
        response = self.client.get(reverse('device_list'))
        self.assertEqual(len(response.context['devices']), 3)

    def test_search_matches_name_id_ip_and_location(self):
        for term in ['Alpha', 'S-1', '10.1.1.3', 'mumbai']:
            with self.subTest(term=term):
                response = self.client.get(reverse('device_list'), {'q': term})
                self.assertEqual(len(response.context['devices']), 1)

    def test_type_and_status_filters_combine(self):
        response = self.client.get(reverse('device_list'), {'device_type': 'Switch', 'status': 'Offline'})
        self.assertEqual([d.device_id for d in response.context['devices']], ['S-1'])

    def test_invalid_filter_values_are_ignored(self):
        response = self.client.get(reverse('device_list'), {'device_type': 'Bogus', 'status': 'Bogus'})
        self.assertEqual(len(response.context['devices']), 3)

    def test_empty_state_when_no_devices(self):
        Device.objects.all().delete()
        response = self.client.get(reverse('device_list'))
        self.assertContains(response, 'No devices yet')


class SeedDevicesCommandTests(TestCase):
    def run_seed(self):
        out = StringIO()
        call_command('seed_devices', stdout=out)
        return out.getvalue()

    def test_seed_creates_15_devices_with_expected_breakdown(self):
        self.run_seed()
        self.assertEqual(Device.objects.count(), 15)
        self.assertEqual(Device.objects.filter(device_type='Router').count(), 5)
        self.assertEqual(Device.objects.filter(device_type='Switch').count(), 5)
        self.assertEqual(Device.objects.filter(device_type='Server').count(), 5)
        self.assertEqual(Device.objects.filter(status='Online').count(), 11)
        self.assertEqual(Device.objects.filter(status='Offline').count(), 4)
        self.assertEqual(Device.objects.values('location').distinct().count(), 5)

    def test_seed_is_idempotent(self):
        self.run_seed()
        output = self.run_seed()
        self.assertIn('Created: 0', output)
        self.assertIn('Existing: 15', output)
        self.assertEqual(Device.objects.count(), 15)

    def test_seed_preserves_existing_learner_records(self):
        learner = make_device(device_id='RTR-001', device_name='My Custom Name', ip_address='192.168.9.9')
        self.run_seed()
        learner.refresh_from_db()
        self.assertEqual(learner.device_name, 'My Custom Name')
        self.assertEqual(learner.ip_address, '192.168.9.9')
        self.assertEqual(Device.objects.count(), 15)
