# NetPulse Django (Hands-on 8)

Independent Django version of the NetPulse device-monitoring scenario. It does not
share code or the SQLite database with the FastAPI project.

## Setup (Windows PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Database and migrations

```powershell
python manage.py check
python manage.py makemigrations devices
python manage.py migrate
python manage.py makemigrations --check --dry-run
python manage.py showmigrations devices
```

## Admin

Create your own superuser interactively (do not commit credentials):

```powershell
python manage.py createsuperuser
python manage.py runserver 127.0.0.1:8085
```

Open http://127.0.0.1:8085/admin/ and manage the Devices model.

## Seed data

```powershell
python manage.py seed_devices
python manage.py seed_devices
```

The first run creates 15 devices (5 Router, 5 Switch, 5 Server; 11 Online, 4 Offline;
5 locations). The second run creates 0 and leaves existing records unchanged.

## Pages

| URL | Purpose |
| --- | --- |
| `/` | Dashboard: total, online, offline and location counts from the ORM |
| `/devices/` | Inventory with `q`, `device_type` and `status` GET filters |
| `/admin/` | Django Admin CRUD |

## ORM examples

```python
from devices.models import Device
Device.objects.all()
Device.objects.count()
Device.objects.filter(status='Offline')
Device.objects.filter(device_type='Switch')
Device.objects.filter(location='Chennai')
Device.objects.filter(device_name__icontains='router')
```

These map to SQL such as `SELECT ... FROM devices_device WHERE status = 'Offline'`.

## Request flow (MTV)

Browser -> URL (`urls.py`) -> view (`views.py`) -> model/ORM (`models.py`) -> SQLite -> template (`templates/`) -> browser.

## Tests

```powershell
python manage.py test devices
```

## Screenshot checklist

- Admin: Devices list with Add and Change actions
- Dashboard: 15 / 11 / 4 / 5 on a fresh seeded database
- Inventory: search and status/type filter results
- Add Device link opens the admin add page
