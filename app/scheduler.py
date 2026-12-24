from __future__ import annotations

import asyncio
import json
import logging
import re
from datetime import datetime, time, timedelta, timezone
from typing import TYPE_CHECKING, Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from .config import Settings
from .store import ALLOWED_NETWORKS, NETWORK_LABELS, Store
from .utils import now_iso

if TYPE_CHECKING:  # pragma: no cover
    from .orchestrator import Orchestrator

logger = logging.getLogger(__name__)

TIME_RE = re.compile(r"^([01]\d|2[0-3]):([0-5]\d)$")


class ScheduleError(ValueError):
    pass


def parse_time(value: str) -> time:
    match = TIME_RE.match((value or "").strip())
    if not match:
        raise ScheduleError("ساعت باید به شکل HH:MM و بین ۰۰:۰۰ تا ۲۳:۵۹ باشد.")
    return time(int(match.group(1)), int(match.group(2)))


def normalize_days(days: list[int] | list[str] | None) -> list[int]:
    resolved: set[int] = set()
    for day in days or []:
        try:
            number = int(day)
        except (TypeError, ValueError) as exc:
            raise ScheduleError("روزهای هفته باید عدد بین ۱ (دوشنبه) تا ۷ (یکشنبه) باشند.") from exc
        if number < 1 or number > 7:
            raise ScheduleError("روزهای هفته باید بین ۱ تا ۷ باشند.")
        resolved.add(number)
    return sorted(resolved)


def normalize_networks(networks: list[str] | None) -> list[str]:
    resolved: set[str] = set()
    for network in networks or []:
        value = str(network).strip().lower()
        if value not in ALLOWED_NETWORKS:
            raise ScheduleError(
                "شبکهٔ انتشار باید یکی از youtube، facebook، telegram یا googledrive باشد."
            )
        resolved.add(value)
    return sorted(resolved)


def compute_next_run(
    now: datetime,
    time_of_day: str,
    days: list[int],
    zone: ZoneInfo | timezone,
) -> datetime:
    """Return the next UTC datetime matching the local time and weekdays."""
    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
    local_now = now.astimezone(zone)
    target_time = parse_time(time_of_day)
    allowed = set(days or [])
    for offset in range(0, 9):
        local_day = (local_now + timedelta(days=offset)).date()
        candidate = datetime.combine(local_day, target_time, tzinfo=zone)
        if candidate <= local_now:
            continue
        if allowed and candidate.isoweekday() not in allowed:
            continue
        return candidate.astimezone(timezone.utc)
    return (local_now + timedelta(days=1)).astimezone(timezone.utc)


def resolve_zone(name: str) -> ZoneInfo | timezone:
    try:
        return ZoneInfo(name)
    except (ZoneInfoNotFoundError, ValueError):
        logger.warning("Unknown timezone %s; falling back to UTC", name)
        return timezone.utc


class Scheduler:
    def __init__(
        self,
        *,
        store: Store,
        orchestrator: "Orchestrator",
        settings: Settings,
        interval: float = 20.0,
        healer: Any | None = None,
    ):
        self.store = store
        self.orchestrator = orchestrator
        self.settings = settings
        self.timezone_name = settings.schedule_timezone or "Asia/Tehran"
        self.zone = resolve_zone(self.timezone_name)
        self.interval = interval
        self.healer = healer
        self._task: asyncio.Task | None = None
        self.last_tick_at = ""

    async def start(self) -> None:
        if self._task and not self._task.done():
            return
        self._task = asyncio.create_task(self._loop())
        logger.info("Scheduler started | timezone=%s interval=%ss", self.timezone_name, self.interval)

    async def stop(self) -> None:
        if self._task:
            self._task.cancel()
            await asyncio.gather(self._task, return_exceptions=True)
            self._task = None

    @property
    def running(self) -> bool:
        return bool(self._task and not self._task.done())

    async def _loop(self) -> None:
        while True:
            try:
                await self.tick()
            except asyncio.CancelledError:
                raise
            except Exception as exc:  # noqa: BLE001 - scheduler must keep running
                logger.exception("Scheduler tick failed")
                if self.healer:
                    self.healer.record_issue(
                        title="خطای حلقهٔ زمان‌بند",
                        error=str(exc),
                        kind="system",
                        source="scheduler",
                        severity="high",
                        context={"timezone": self.timezone_name},
                    )
            await asyncio.sleep(self.interval)

    def create_schedule(
        self,
        *,
        name: str,
        prompt: str,
        time_of_day: str,
        days: list[int] | None = None,
        networks: list[str] | None = None,
        enabled: bool = True,
        now: datetime | None = None,
    ) -> dict[str, Any]:
        name = (name or "").strip()
        prompt = (prompt or "").strip()
        if len(name) < 2:
            raise ScheduleError("نام زمان‌بندی باید حداقل ۲ نویسه باشد.")
        if len(prompt) < 5:
            raise ScheduleError("متن دستور زمان‌بندی باید حداقل ۵ نویسه باشد.")
        if len(prompt) > 4000:
            raise ScheduleError("متن دستور زمان‌بندی بیش از حد بلند است.")
        parse_time(time_of_day)
        clean_days = normalize_days(days)
        clean_networks = normalize_networks(networks)
        current = now or datetime.now(timezone.utc)
        next_run = compute_next_run(current, time_of_day, clean_days, self.zone)
        return self.store.create_schedule(
            name=name,
            prompt=prompt,
            time_of_day=time_of_day.strip(),
            days=clean_days,
            networks=clean_networks,
            timezone=self.timezone_name,
            enabled=enabled,
            next_run_at=next_run.isoformat(timespec="seconds"),
        )

    def update_schedule(
        self,
        schedule_id: str,
        *,
        name: str | None = None,
        prompt: str | None = None,
        time_of_day: str | None = None,
        days: list[int] | None = None,
        networks: list[str] | None = None,
        enabled: bool | None = None,
        now: datetime | None = None,
    ) -> dict[str, Any]:
        schedule = self.store.get_schedule(schedule_id)
        if not schedule:
            raise ScheduleError("این زمان‌بندی پیدا نشد.")
        fields: dict[str, Any] = {"updated_at": now_iso()}
        if name is not None:
            cleaned = name.strip()
            if len(cleaned) < 2:
                raise ScheduleError("نام زمان‌بندی باید حداقل ۲ نویسه باشد.")
            fields["name"] = cleaned
        if prompt is not None:
            cleaned = prompt.strip()
            if len(cleaned) < 5:
                raise ScheduleError("متن دستور زمان‌بندی باید حداقل ۵ نویسه باشد.")
            fields["prompt"] = cleaned
        time_changed = time_of_day is not None and time_of_day.strip() != schedule["time_of_day"]
        days_changed = days is not None and normalize_days(days) != schedule["days"]
        if time_of_day is not None:
            parse_time(time_of_day)
            fields["time_of_day"] = time_of_day.strip()
        if days is not None:
            clean_days = normalize_days(days)
            fields["days_json"] = json.dumps(clean_days)
        if networks is not None:
            fields["networks_json"] = json.dumps(normalize_networks(networks))
        if enabled is not None:
            fields["enabled"] = 1 if enabled else 0
        if time_changed or days_changed or enabled:
            current = now or datetime.now(timezone.utc)
            resolved_time = (time_of_day or schedule["time_of_day"]).strip()
            resolved_days = normalize_days(days) if days is not None else schedule["days"]
            next_run = compute_next_run(current, resolved_time, resolved_days, self.zone)
            fields["next_run_at"] = next_run.isoformat(timespec="seconds")
        self.store.update_schedule(schedule_id, **fields)
        updated = self.store.get_schedule(schedule_id)
        if not updated:
            raise ScheduleError("این زمان‌بندی پیدا نشد.")
        return updated

    def delete_schedule(self, schedule_id: str) -> bool:
        return self.store.delete_schedule(schedule_id)

    def run_now(self, schedule_id: str, now: datetime | None = None) -> dict[str, Any]:
        schedule = self.store.get_schedule(schedule_id)
        if not schedule:
            raise ScheduleError("این زمان‌بندی پیدا نشد.")
        return self._launch(schedule, now or datetime.now(timezone.utc))

    async def tick(self, now: datetime | None = None) -> list[dict[str, Any]]:
        current = now or datetime.now(timezone.utc)
        current_iso = current.isoformat(timespec="seconds")
        launched: list[dict[str, Any]] = []
        for schedule in self.store.due_schedules(current_iso):
            try:
                task = self._launch(schedule, current, update_next=True)
                launched.append(task)
            except Exception as exc:  # noqa: BLE001 - one bad schedule must not stop others
                logger.exception("Could not launch schedule %s", schedule["id"])
                self.store.add_schedule_run(schedule["id"], "", "failed")
                if self.healer:
                    self.healer.record_issue(
                        title=f"خطای اجرای زمان‌بندی {schedule.get('name', '')}",
                        error=str(exc),
                        kind="system",
                        source="scheduler",
                        severity="high",
                        context={"schedule_id": schedule.get("id", "")},
                    )
        self.last_tick_at = now_iso()
        return launched

    def _launch(
        self,
        schedule: dict[str, Any],
        now: datetime,
        *,
        update_next: bool = False,
    ) -> dict[str, Any]:
        prompt = self._render_prompt(schedule["prompt"], now, schedule)
        task = self.orchestrator.start(prompt)
        timestamp = now.isoformat(timespec="seconds")
        fields: dict[str, Any] = {
            "last_run_at": timestamp,
            "last_task_id": task["id"],
            "updated_at": now_iso(),
        }
        if update_next:
            next_run = compute_next_run(
                now, schedule["time_of_day"], schedule["days"], self.zone
            )
            fields["next_run_at"] = next_run.isoformat(timespec="seconds")
        self.store.update_schedule(schedule["id"], **fields)
        self.store.add_schedule_run(schedule["id"], task["id"], "started")
        bus = getattr(self.orchestrator, "bus", None)
        if bus:
            bus.publish(
                task["id"],
                "schedule.triggered",
                {"schedule_id": schedule["id"], "name": schedule["name"], "task_id": task["id"]},
            )
        return task

    def _render_prompt(
        self, template: str, now: datetime, schedule: dict[str, Any]
    ) -> str:
        local = now.astimezone(self.zone)
        networks = schedule.get("networks") or []
        network_labels = "، ".join(
            NETWORK_LABELS[network] for network in networks if network in NETWORK_LABELS
        )
        values = {
            "{{date}}": local.strftime("%Y-%m-%d"),
            "{{time}}": local.strftime("%H:%M"),
            "{{schedule}}": schedule["name"],
            "{{networks}}": network_labels or "کانال‌های متصل",
        }
        rendered = template
        for key, value in values.items():
            rendered = rendered.replace(key, value)
        if networks and "{{networks}}" not in template:
            rendered += f"\n\nشبکه‌های انتشار: {network_labels}"
        return rendered

    def public_schedule(self, schedule: dict[str, Any]) -> dict[str, Any]:
        enriched = dict(schedule)
        next_at = _parse_iso(schedule.get("next_run_at"))
        last_at = _parse_iso(schedule.get("last_run_at"))
        enriched["next_run_local"] = (
            next_at.astimezone(self.zone).isoformat(timespec="seconds") if next_at else ""
        )
        enriched["last_run_local"] = (
            last_at.astimezone(self.zone).isoformat(timespec="seconds") if last_at else ""
        )
        enriched["networks"] = [
            network
            for network in schedule.get("networks", [])
            if network in ALLOWED_NETWORKS
        ]
        enriched["runs"] = self.store.list_schedule_runs(schedule["id"], limit=5)
        return enriched

    def status(self) -> dict[str, Any]:
        schedules = self.store.list_schedules()
        enabled = [item for item in schedules if item["enabled"]]
        next_candidates = [
            item["next_run_at"] for item in enabled if item.get("next_run_at")
        ]
        next_run = min(next_candidates) if next_candidates else ""
        next_local = ""
        parsed = _parse_iso(next_run)
        if parsed:
            next_local = parsed.astimezone(self.zone).isoformat(timespec="seconds")
        return {
            "running": self.running,
            "timezone": self.timezone_name,
            "jobs": len(schedules),
            "enabled_jobs": len(enabled),
            "next_run_at": next_run,
            "next_run_local": next_local,
            "last_tick_at": self.last_tick_at,
            "interval_seconds": self.interval,
            "independent_of_client": True,
            "note": "زمان‌بندی در سرور اجرا می‌شود و به روشن بودن گوشی یا اتصال مرورگر وابسته نیست.",
        }


def _parse_iso(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed
