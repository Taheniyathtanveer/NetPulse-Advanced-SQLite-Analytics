import pytest
import sqlite3
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session

from app.analytics import device_analytics
from app.database import Base
from app.demo_alerts import cleanup, main, seed
from app.models import Alert, Device


def test_seed_repeatability_and_scoped_cleanup():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        device = Device(name="RTR-103", ip_address="10.0.0.1", device_type="router", status="offline")
        session.add(device)
        session.flush()
        session.add(Alert(device_id=device.id, severity="warning", message="Real alert"))
        session.commit()
        first = seed(session)
        assert len(first) == 4
        assert seed(session) == first
        result = device_analytics(session)
        assert result["total_alerts"] == 5
        assert result["repeated_alert_devices"][0]["alert_count"] == 5
        assert len(result["latest_alerts"]) == 1
        assert cleanup(session) == 4
        assert session.scalar(select(func.count(Alert.id))) == 1
        assert session.scalar(select(Alert.message)) == "Real alert"
        assert session.scalar(select(func.count(Device.id))) == 1
    engine.dispose()


def test_seed_without_devices_is_rejected():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as session, pytest.raises(ValueError, match="Register at least one device"):
        seed(session)
    engine.dispose()


def test_cli_backs_up_before_seeding(tmp_path, monkeypatch):
    path = tmp_path / "netpulse.db"
    engine = create_engine(f"sqlite:///{path}")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        session.add(Device(name="RTR-103", ip_address="10.0.0.1", device_type="router", status="online"))
        session.commit()
    monkeypatch.setattr("sys.argv", ["demo_alerts", "seed", "--database", str(path)])
    main()
    backups = list(tmp_path.glob("netpulse.backup-*.db"))
    assert len(backups) == 1
    with sqlite3.connect(backups[0]) as backup:
        assert backup.execute("SELECT COUNT(*) FROM devices").fetchone()[0] == 1
        assert backup.execute("SELECT COUNT(*) FROM alerts").fetchone()[0] == 0
        assert backup.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
    with Session(engine) as session:
        assert session.scalar(select(func.count(Alert.id))) == 4
    engine.dispose()