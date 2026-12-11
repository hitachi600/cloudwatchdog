"""Aggregate check history and incidents into daily/weekly summaries and dashboard trends."""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timedelta, timezone
from typing import Any, Literal

from app.db.repository import utc_now, utc_now_iso


def _bucket_label(dt: datetime, hourly: bool) -> tuple[str, str]:
    if hourly:
        bucket = dt.replace(minute=0, second=0, microsecond=0)
        return bucket.isoformat(), bucket.strftime("%H:%M")
    bucket = dt.replace(hour=0, minute=0, second=0, microsecond=0)
    return bucket.isoformat(), bucket.strftime("%b %d")


def compute_dashboard_summary(customer_id: str, repo: Any) -> dict[str, Any]:
    """Build real-time dashboard KPIs, recent incidents, activity, and availability trends."""
    monitors = repo.list_monitors(customer_id)
    incidents = repo.list_incidents(customer_id, limit=50)

    total_websites = sum(1 for m in monitors if m.get("monitor_type") == "website")
    total_apis = sum(1 for m in monitors if m.get("monitor_type") == "api")
    healthy = sum(1 for m in monitors if m.get("status") == "UP")
    down = sum(1 for m in monitors if m.get("status") == "DOWN")
    unknown = sum(1 for m in monitors if m.get("status", "UNKNOWN") == "UNKNOWN")

    latencies = [float(m["last_response_time_ms"]) for m in monitors if m.get("last_response_time_ms") is not None]
    avg_latency = round(sum(latencies) / len(latencies), 2) if latencies else 0.0

    uptimes = [float(m.get("uptime_percentage", 100.0)) for m in monitors if int(m.get("total_checks", 0)) > 0]
    overall_uptime = round(sum(uptimes) / len(uptimes), 2) if uptimes else 100.0

    open_incidents = sum(1 for inc in incidents if inc.get("status") == "OPEN")
    ssl_expiring = sum(
        1
        for m in monitors
        if m.get("ssl_info", {}).get("days_remaining") is not None
        and int(m["ssl_info"]["days_remaining"]) <= 30
    )

    since_24h = (utc_now() - timedelta(hours=24)).isoformat()
    all_checks: list[dict[str, Any]] = []
    hourly_buckets: dict[str, dict[str, Any]] = defaultdict(
        lambda: {"label": "", "total": 0, "up": 0, "latencies": []}
    )

    for mon in monitors:
        checks = repo.list_monitor_checks(mon["monitor_id"], limit=150, since_iso=since_24h)
        for chk in checks:
            enriched = dict(chk)
            enriched["monitor_name"] = mon["name"]
            enriched["monitor_type"] = mon["monitor_type"]
            all_checks.append(enriched)
            try:
                dt = datetime.fromisoformat(chk["checked_at"]).astimezone(timezone.utc)
                bkey, blabel = _bucket_label(dt, hourly=True)
                bucket = hourly_buckets[bkey]
                bucket["label"] = blabel
                bucket["total"] += 1
                if chk.get("is_up"):
                    bucket["up"] += 1
                if chk.get("response_time_ms") is not None:
                    bucket["latencies"].append(float(chk["response_time_ms"]))
            except ValueError:
                continue

    all_checks.sort(key=lambda x: x.get("checked_at", ""), reverse=True)

    trends: list[dict[str, Any]] = []
    for bkey in sorted(hourly_buckets.keys()):
        b = hourly_buckets[bkey]
        uptime_pct = round((b["up"] / b["total"]) * 100.0, 2) if b["total"] else 100.0
        avg_ms = round(sum(b["latencies"]) / len(b["latencies"]), 2) if b["latencies"] else 0.0
        trends.append(
            {
                "timestamp": bkey,
                "label": b["label"],
                "uptime_pct": uptime_pct,
                "avg_response_ms": avg_ms,
                "checks_count": b["total"],
            }
        )

    return {
        "total_websites": total_websites,
        "total_apis": total_apis,
        "total_monitors": len(monitors),
        "healthy_services": healthy,
        "down_services": down,
        "unknown_services": unknown,
        "average_response_time_ms": avg_latency,
        "overall_uptime_percentage": overall_uptime,
        "open_incidents_count": open_incidents,
        "ssl_expiring_soon_count": ssl_expiring,
        "recent_incidents": incidents[:10],
        "recent_checks": all_checks[:15],
        "availability_trends": trends,
    }


def build_reliability_report(
    customer_id: str,
    period: Literal["daily", "weekly"],
    repo: Any,
) -> dict[str, Any]:
    """Generate a daily (24h) or weekly (7d) reliability report from real check & incident history."""
    now = utc_now()
    delta = timedelta(days=1) if period == "daily" else timedelta(days=7)
    period_start = (now - delta).isoformat()
    period_end = now.isoformat()

    monitors = repo.list_monitors(customer_id)
    incidents = repo.list_incidents(customer_id, limit=200)
    period_incidents = [i for i in incidents if i.get("started_at", "") >= period_start]

    hourly_mode = period == "daily"
    trend_buckets: dict[str, dict[str, Any]] = defaultdict(
        lambda: {"label": "", "total": 0, "up": 0, "latencies": []}
    )
    monitor_rows: list[dict[str, Any]] = []
    all_latencies: list[float] = []
    total_checks_all = 0
    up_checks_all = 0
    total_downtime_all = 0

    for mon in monitors:
        checks = repo.list_monitor_checks(mon["monitor_id"], limit=500, since_iso=period_start)
        mon_total = len(checks)
        mon_up = sum(1 for c in checks if c.get("is_up"))
        mon_failed = mon_total - mon_up
        mon_latencies = [float(c["response_time_ms"]) for c in checks if c.get("response_time_ms") is not None]
        all_latencies.extend(mon_latencies)

        total_checks_all += mon_total
        up_checks_all += mon_up

        mon_incidents = [i for i in period_incidents if i.get("monitor_id") == mon["monitor_id"]]
        mon_downtime = 0
        for inc in mon_incidents:
            if inc.get("duration_seconds") is not None:
                mon_downtime += int(inc["duration_seconds"])
            elif inc.get("status") == "OPEN":
                try:
                    started = datetime.fromisoformat(inc["started_at"])
                    mon_downtime += max(0, int((now - started).total_seconds()))
                except ValueError:
                    pass
        total_downtime_all += mon_downtime

        for chk in checks:
            try:
                dt = datetime.fromisoformat(chk["checked_at"]).astimezone(timezone.utc)
                bkey, blabel = _bucket_label(dt, hourly=hourly_mode)
                bucket = trend_buckets[bkey]
                bucket["label"] = blabel
                bucket["total"] += 1
                if chk.get("is_up"):
                    bucket["up"] += 1
                if chk.get("response_time_ms") is not None:
                    bucket["latencies"].append(float(chk["response_time_ms"]))
            except ValueError:
                continue

        mon_uptime = round((mon_up / mon_total) * 100.0, 2) if mon_total else float(mon.get("uptime_percentage", 100.0))
        mon_avg_ms = round(sum(mon_latencies) / len(mon_latencies), 2) if mon_latencies else 0.0

        monitor_rows.append(
            {
                "monitor_id": mon["monitor_id"],
                "name": mon["name"],
                "monitor_type": mon["monitor_type"],
                "url": mon["url"],
                "uptime_percentage": mon_uptime,
                "total_checks": mon_total,
                "failed_checks": mon_failed,
                "avg_response_time_ms": mon_avg_ms,
                "incidents_count": len(mon_incidents),
                "downtime_seconds": mon_downtime,
                "ssl_days_remaining": mon.get("ssl_info", {}).get("days_remaining"),
            }
        )

    overall_uptime = round((up_checks_all / total_checks_all) * 100.0, 2) if total_checks_all else 100.0
    avg_ms_all = round(sum(all_latencies) / len(all_latencies), 2) if all_latencies else 0.0

    trends = []
    for bkey in sorted(trend_buckets.keys()):
        b = trend_buckets[bkey]
        trends.append(
            {
                "timestamp": bkey,
                "label": b["label"],
                "uptime_pct": round((b["up"] / b["total"]) * 100.0, 2) if b["total"] else 100.0,
                "avg_response_ms": round(sum(b["latencies"]) / len(b["latencies"]), 2) if b["latencies"] else 0.0,
                "checks_count": b["total"],
            }
        )

    return {
        "period": period,
        "generated_at": utc_now_iso(),
        "period_start": period_start,
        "period_end": period_end,
        "overall_uptime_percentage": overall_uptime,
        "average_response_time_ms": avg_ms_all,
        "total_incidents": len(period_incidents),
        "total_downtime_seconds": total_downtime_all,
        "monitors": monitor_rows,
        "daily_trends": trends,
    }
