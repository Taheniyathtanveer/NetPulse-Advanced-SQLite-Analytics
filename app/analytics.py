from sqlalchemy import and_, case, func, or_, select
from sqlalchemy.orm import Session

from app.models import Alert, Device


def device_analytics(session: Session) -> dict:
    totals = session.execute(select(
        func.count(Device.id),
        func.count(case((Device.status == "online", 1))),
        func.count(case((Device.status == "offline", 1))),
    )).one()
    grouped = session.execute(select(
        Device.device_type,
        func.count(Device.id),
        func.count(case((and_(Device.status == "online", or_(Device.device_type == "router", Device.device_type == "switch", Device.device_type == "server")), 1))),
        func.count(case((Device.status == "offline", 1))),
    ).group_by(Device.device_type).order_by(Device.device_type)).all()
    statuses = session.execute(select(Device.status, func.count(Device.id)).group_by(Device.status).order_by(Device.status)).all()
    counts_query = select(Device.id, Device.name, Device.device_type, func.count(Alert.id).label("alert_count")).outerjoin(Alert, Alert.device_id == Device.id).group_by(Device.id, Device.name, Device.device_type)
    counts = session.execute(counts_query.order_by(Device.name)).all()
    repeated = session.execute(select(Device.id, Device.name, Device.device_type, func.count(Alert.id).label("alert_count")).join(Alert, Alert.device_id == Device.id).group_by(Device.id, Device.name, Device.device_type).having(func.count(Alert.id) > 1).order_by(func.count(Alert.id).desc(), Device.name)).all()
    ranked = select(Alert.id.label("alert_id"), func.row_number().over(partition_by=Alert.device_id, order_by=(Alert.created_at.desc(), Alert.id.desc())).label("rank")).subquery()
    latest = session.execute(select(Alert, Device.name).join(Device, Alert.device_id == Device.id).join(ranked, ranked.c.alert_id == Alert.id).where(ranked.c.rank == 1).order_by(Alert.created_at.desc(), Alert.id.desc()).limit(10)).all()
    return {
        "total_devices": totals[0], "online_devices": totals[1], "offline_devices": totals[2],
        "by_type": [{"device_type": row[0], "total": row[1], "online": row[2], "offline": row[3]} for row in grouped],
        "by_status": [{"status": row[0], "count": row[1]} for row in statuses],
        "total_alerts": session.scalar(select(func.count(Alert.id))),
        "alerts_per_device": [{"device_id": row[0], "name": row[1], "device_type": row[2], "alert_count": row[3]} for row in counts],
        "repeated_alert_devices": [{"device_id": row[0], "name": row[1], "device_type": row[2], "alert_count": row[3]} for row in repeated],
        "latest_alerts": [{"id": alert.id, "device_id": alert.device_id, "device_name": name, "severity": alert.severity, "message": alert.message, "created_at": alert.created_at.isoformat() + "Z"} for alert, name in latest],
    }