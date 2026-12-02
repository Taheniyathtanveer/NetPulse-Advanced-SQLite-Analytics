import argparse
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path

from sqlalchemy import create_engine, delete, select
from sqlalchemy.orm import Session

from app.database import database_path
from app.models import Alert, Device

PREFIX = "demo:netpulse7:"


def seed(session: Session) -> list[int]:
    devices = session.scalars(select(Device).order_by(Device.name)).all()
    if not devices:
        raise ValueError("Register at least one device before seeding demo alerts.")
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    messages = [
        ("warning", "DEMO: Interface utilization above threshold"),
        ("critical", "DEMO: Device connectivity interrupted"),
        ("warning", "DEMO: Elevated device temperature"),
        ("warning", "DEMO: Packet loss detected"),
    ]
    for index, (severity, message) in enumerate(messages):
        key = f"{PREFIX}{index + 1}"
        if session.scalar(select(Alert.id).where(Alert.demo_key == key)) is None:
            device = devices[0 if index < 2 else (index - 1) % len(devices)]
            session.add(Alert(device_id=device.id, severity=severity, message=message, created_at=now - timedelta(minutes=15 * (3 - index)), demo_key=key))
    session.commit()
    return list(session.scalars(select(Alert.id).where(Alert.demo_key.startswith(PREFIX, autoescape=True)).order_by(Alert.id)))


def cleanup(session: Session) -> int:
    result = session.execute(delete(Alert).where(Alert.demo_key.startswith(PREFIX, autoescape=True)))
    session.commit()
    return result.rowcount


def main() -> None:
    parser = argparse.ArgumentParser(description="Back up SQLite and seed or remove NetPulse demo alerts.")
    parser.add_argument("action", choices=["seed", "cleanup"])
    parser.add_argument("--database", type=Path, default=database_path)
    args = parser.parse_args()
    path = args.database.resolve()
    if not path.is_file():
        parser.error(f"Database does not exist: {path}")
    engine = create_engine(f"sqlite:///{path}")
    with Session(engine) as session:
        try:
            session.execute(select(Device.id).limit(1))
            session.execute(select(Alert.id, Alert.demo_key).limit(1))
            if args.action == "seed" and session.scalar(select(Device.id).limit(1)) is None:
                parser.error("Register at least one device before seeding demo alerts.")
        except Exception as exc:
            parser.error(f"Database is missing the required NetPulse schema: {exc}")
    backup = path.with_name(f"{path.stem}.backup-{datetime.now(timezone.utc):%Y%m%dT%H%M%S%fZ}.db")
    with sqlite3.connect(f"file:{path}?mode=ro", uri=True) as source, sqlite3.connect(backup) as destination:
        source.backup(destination)
    print(f"Backup: {backup}")
    with Session(engine) as session:
        if args.action == "seed":
            print(f"Demo alert IDs: {seed(session)}")
        else:
            print(f"Demo alerts removed: {cleanup(session)}")
    engine.dispose()


if __name__ == "__main__":
    main()