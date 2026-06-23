from datetime import datetime
import unittest

from routine_core import DEFAULT_SCHEDULE_TEXT, format_duration, get_active_state, parse_schedule


class RoutineCoreTest(unittest.TestCase):
    def test_parse_default_schedule(self) -> None:
        schedule = parse_schedule(DEFAULT_SCHEDULE_TEXT)

        self.assertEqual(len(schedule[0]), 4)
        self.assertEqual(schedule[0][0].title, "健身")
        self.assertEqual(schedule[4][1].end.strftime("%H:%M"), "11:30")

    def test_active_state_during_event(self) -> None:
        schedule = parse_schedule(DEFAULT_SCHEDULE_TEXT)
        state = get_active_state(schedule, datetime(2026, 6, 22, 10, 30))

        self.assertEqual(state.kind, "active")
        self.assertEqual(state.item.title, "Web3")
        self.assertEqual(format_duration(state.remaining), "01:30:00")

    def test_idle_state_finds_next_event(self) -> None:
        schedule = parse_schedule(DEFAULT_SCHEDULE_TEXT)
        state = get_active_state(schedule, datetime(2026, 6, 22, 9, 0))

        self.assertEqual(state.kind, "idle")
        self.assertEqual(state.next_item.title, "Web3")
        self.assertEqual(format_duration(state.until_next), "01:00:00")


if __name__ == "__main__":
    unittest.main()
