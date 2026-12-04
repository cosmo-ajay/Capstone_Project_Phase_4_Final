"""Idempotently seed the 15 fixed demo devices and demo alerts."""
from sqlalchemy import select

from app.database import AlertRow, DeviceRow, init_db, session_scope

DEVICES = [
    ("RTR-001", "Core-Router-01", "router", "192.168.60.1", "online", "Chennai"),
    ("RTR-002", "Core-Router-02", "router", "192.168.60.2", "online", "Bengaluru"),
    ("RTR-003", "Edge-Router-03", "router", "192.168.60.3", "online", "Hyderabad"),
    ("RTR-004", "Branch-Router-02", "router", "192.168.60.4", "offline", "Coimbatore"),
    ("RTR-005", "Lab-Router-05", "router", "192.168.60.5", "offline", "Mumbai"),
    ("SW-001", "Access-Switch-01", "switch", "10.20.60.21", "online", "Chennai"),
    ("SW-002", "Access-Switch-02", "switch", "10.20.60.22", "online", "Bengaluru"),
    ("SW-003", "Branch-Switch-03", "switch", "10.20.60.23", "offline", "Hyderabad"),
    ("SW-004", "Dist-Switch-04", "switch", "10.20.60.24", "online", "Coimbatore"),
    ("SW-005", "Dist-Switch-05", "switch", "10.20.60.25", "online", "Mumbai"),
    ("SRV-001", "App-Server-01", "server", "172.16.60.31", "online", "Chennai"),
    ("SRV-002", "DB-Server-02", "server", "172.16.60.32", "online", "Bengaluru"),
    ("SRV-003", "Backup-Server-03", "server", "172.16.60.33", "offline", "Hyderabad"),
    ("SRV-004", "Web-Server-04", "server", "172.16.60.34", "online", "Coimbatore"),
    ("SRV-005", "Monitor-Server-05", "server", "172.16.60.35", "online", "Mumbai"),
]


def seed() -> tuple[int, int]:
    init_db()
    created = 0
    with session_scope() as session:
        for device_id, name, dtype, ip, status, location in DEVICES:
            if session.scalar(select(DeviceRow).where(DeviceRow.device_id == device_id)) is None:
                session.add(DeviceRow(device_id=device_id, device_name=name, device_type=dtype,
                                      ip_address=ip, status=status, location=location))
                created += 1
    with session_scope() as session:
        for device in session.scalars(select(DeviceRow).where(DeviceRow.status == "offline")):
            exists = session.scalar(select(AlertRow).where(AlertRow.device_id == device.id))
            if exists is None:
                session.add(AlertRow(device_id=device.id, message="Device offline", severity="critical"))
    with session_scope() as session:
        total = len(session.scalars(select(DeviceRow)).all())
    return created, total


if __name__ == "__main__":
    created, total = seed()
    print(f"created={created} total={total}")
