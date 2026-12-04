"""QA-04: date, time-zone, and daylight-saving edge-case tests."""

import unittest
from datetime import date, datetime, timezone

from backend.care_workflow.reminders import evaluate_state, medication_occurrences
from backend.care_workflow.timeutil import (
    get_zone,
    local_instant,
    parse_datetime,
    utc_iso,
)

NOW = datetime(2026, 12, 4, 12, 0, tzinfo=timezone.utc)


class SerializationTests(unittest.TestCase):
    def test_z_suffix_parses_as_utc(self):
        self.assertEqual(
            parse_datetime("2026-12-04T12:00:00Z"),
            datetime(2026, 12, 4, 12, 0, tzinfo=timezone.utc),
        )

    def test_explicit_offset_is_converted_to_utc(self):
        self.assertEqual(
            parse_datetime("2026-12-04T17:30:00+05:30"),
            datetime(2026, 12, 4, 12, 0, tzinfo=timezone.utc),
        )

    def test_naive_datetime_is_treated_as_utc(self):
        self.assertEqual(
            parse_datetime(datetime(2026, 12, 4, 12, 0)),
            datetime(2026, 12, 4, 12, 0, tzinfo=timezone.utc),
        )

    def test_utc_serialization_uses_z_suffix(self):
        self.assertEqual(utc_iso(NOW), "2026-12-04T12:00:00Z")

    def test_unknown_time_zone_is_rejected(self):
        with self.assertRaises(ValueError):
            get_zone("Not/AZone")

    def test_missing_time_zone_is_rejected(self):
        with self.assertRaises(ValueError):
            get_zone("")


class BoundaryTests(unittest.TestCase):
    def test_one_microsecond_before_schedule_is_upcoming(self):
        self.assertEqual(
            evaluate_state("2026-12-04T12:00:00.000001Z", NOW), "upcoming"
        )

    def test_one_microsecond_after_grace_is_overdue(self):
        self.assertEqual(
            evaluate_state("2026-12-04T10:59:59.999999Z", NOW), "overdue"
        )

    def test_schedule_with_offset_is_compared_in_utc(self):
        self.assertEqual(
            evaluate_state("2026-12-04T17:30:00.000001+05:30", NOW), "upcoming"
        )


class DaylightSavingTests(unittest.TestCase):
    def test_spring_forward_local_time_converts_with_new_offset(self):
        instant = local_instant(date(2026, 3, 8), "08:00", "America/New_York")
        self.assertEqual(
            instant.astimezone(timezone.utc),
            datetime(2026, 3, 8, 12, 0, tzinfo=timezone.utc),
        )

    def test_nonexistent_gap_time_shifts_forward_one_hour(self):
        instant = local_instant(date(2026, 3, 8), "02:30", "America/New_York")
        self.assertEqual(instant.hour, 3)
        self.assertEqual(instant.minute, 30)
        self.assertEqual(
            instant.astimezone(timezone.utc),
            datetime(2026, 3, 8, 7, 30, tzinfo=timezone.utc),
        )

    def test_fall_back_uses_first_occurrence(self):
        instant = local_instant(date(2026, 11, 1), "01:30", "America/New_York")
        self.assertEqual(
            instant.astimezone(timezone.utc),
            datetime(2026, 11, 1, 5, 30, tzinfo=timezone.utc),
        )

    def test_medication_occurrence_crosses_dst_in_local_zone(self):
        medication = {
            "_id": "med_dst_001",
            "name": "Synthetic DST Tablet",
            "schedule_times": ["08:00"],
            "start_date": "2026-03-01",
            "timezone": "America/New_York",
            "status": "active",
        }
        occurrences = medication_occurrences(
            medication, datetime(2026, 3, 8, 12, 0, tzinfo=timezone.utc)
        )
        self.assertEqual(
            occurrences[0], datetime(2026, 3, 8, 12, 0, tzinfo=timezone.utc)
        )


if __name__ == "__main__":
    unittest.main()
