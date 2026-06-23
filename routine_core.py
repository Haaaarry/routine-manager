from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
import re


WEEKDAY_LABELS = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]
WEEKDAY_ALIASES = {
    "周一": 0,
    "星期一": 0,
    "礼拜一": 0,
    "周二": 1,
    "星期二": 1,
    "礼拜二": 1,
    "周三": 2,
    "星期三": 2,
    "礼拜三": 2,
    "周四": 3,
    "星期四": 3,
    "礼拜四": 3,
    "周五": 4,
    "星期五": 4,
    "礼拜五": 4,
    "周六": 5,
    "星期六": 5,
    "礼拜六": 5,
    "周日": 6,
    "周天": 6,
    "星期日": 6,
    "星期天": 6,
    "礼拜日": 6,
    "礼拜天": 6,
}


DEFAULT_SCHEDULE_TEXT = """周一：
07:30-08:30 健身
10:00-12:00 Web3
14:00-16:00 Agent开发
16:30-17:30 自媒体

周二：
07:30-08:30 健身
10:00-12:00 Agent开发
14:00-16:00 量化投资
16:30-17:30 VibeCoding

周三：
07:30-08:30 健身
10:00-12:00 Web3
14:00-16:00 VibeCoding
16:30-17:30 自媒体

周四：
07:30-08:30 健身
10:00-12:00 Agent开发
14:00-16:00 量化投资
16:30-17:30 VibeCoding

周五：
07:30-08:30 健身
10:00-11:30 Web3
14:00-16:30 VibeCoding
16:45-17:45 自媒体
"""


@dataclass(frozen=True)
class ScheduleItem:
    weekday: int
    start: time
    end: time
    title: str


@dataclass(frozen=True)
class ActiveState:
    kind: str
    item: ScheduleItem | None
    next_item: ScheduleItem | None
    remaining: timedelta | None
    until_next: timedelta | None


class ScheduleParseError(ValueError):
    pass


HEADER_RE = re.compile(r"^\s*(周[一二三四五六日天]|星期[一二三四五六日天]|礼拜[一二三四五六日天])\s*[：:]\s*$")
ITEM_RE = re.compile(r"^\s*(\d{1,2}):(\d{2})\s*[-－—]\s*(\d{1,2}):(\d{2})\s+(.+?)\s*$")


def parse_schedule(text: str) -> dict[int, list[ScheduleItem]]:
    schedule: dict[int, list[ScheduleItem]] = {index: [] for index in range(7)}
    current_weekday: int | None = None
    errors: list[str] = []

    for line_no, raw_line in enumerate(text.splitlines(), start=1):
        line = raw_line.strip()
        if not line:
            continue

        header_match = HEADER_RE.match(line)
        if header_match:
            current_weekday = WEEKDAY_ALIASES[header_match.group(1)]
            continue

        item_match = ITEM_RE.match(line)
        if not item_match:
            errors.append(f"第 {line_no} 行格式无法识别：{raw_line}")
            continue

        if current_weekday is None:
            errors.append(f"第 {line_no} 行缺少星期标题：{raw_line}")
            continue

        start_hour, start_minute, end_hour, end_minute, title = item_match.groups()
        try:
            start = time(int(start_hour), int(start_minute))
            end = time(int(end_hour), int(end_minute))
        except ValueError:
            errors.append(f"第 {line_no} 行时间无效：{raw_line}")
            continue

        if end <= start:
            errors.append(f"第 {line_no} 行结束时间必须晚于开始时间：{raw_line}")
            continue

        schedule[current_weekday].append(
            ScheduleItem(weekday=current_weekday, start=start, end=end, title=title.strip())
        )

    if errors:
        raise ScheduleParseError("\n".join(errors))

    for weekday in schedule:
        schedule[weekday].sort(key=lambda item: item.start)
    return schedule


def item_start_datetime(base_date: date, item: ScheduleItem) -> datetime:
    return datetime.combine(base_date, item.start)


def item_end_datetime(base_date: date, item: ScheduleItem) -> datetime:
    return datetime.combine(base_date, item.end)


def get_active_state(schedule: dict[int, list[ScheduleItem]], now: datetime | None = None) -> ActiveState:
    now = now or datetime.now()
    today_items = schedule.get(now.weekday(), [])

    for item in today_items:
        start_dt = item_start_datetime(now.date(), item)
        end_dt = item_end_datetime(now.date(), item)
        if start_dt <= now < end_dt:
            return ActiveState("active", item, _find_next_item(schedule, now), end_dt - now, None)

    next_item, next_dt = _find_next_item_with_datetime(schedule, now)
    if next_item is None or next_dt is None:
        return ActiveState("empty", None, None, None, None)

    return ActiveState("idle", None, next_item, None, next_dt - now)


def today_items(schedule: dict[int, list[ScheduleItem]], now: datetime | None = None) -> list[ScheduleItem]:
    now = now or datetime.now()
    return schedule.get(now.weekday(), [])


def format_duration(value: timedelta | None) -> str:
    if value is None:
        return "--:--:--"

    total_seconds = max(0, int(value.total_seconds()))
    hours, remainder = divmod(total_seconds, 3600)
    minutes, seconds = divmod(remainder, 60)
    return f"{hours:02d}:{minutes:02d}:{seconds:02d}"


def _find_next_item(schedule: dict[int, list[ScheduleItem]], now: datetime) -> ScheduleItem | None:
    item, _ = _find_next_item_with_datetime(schedule, now)
    return item


def _find_next_item_with_datetime(
    schedule: dict[int, list[ScheduleItem]], now: datetime
) -> tuple[ScheduleItem | None, datetime | None]:
    for day_offset in range(8):
        check_date = now.date() + timedelta(days=day_offset)
        weekday = check_date.weekday()
        for item in schedule.get(weekday, []):
            start_dt = item_start_datetime(check_date, item)
            if start_dt > now:
                return item, start_dt
    return None, None
