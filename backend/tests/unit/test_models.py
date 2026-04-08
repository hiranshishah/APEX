"""
Unit Tests — Models
===================
Tests for Pydantic model validation and business logic.
"""

import pytest
from datetime import datetime

from app.models.schedule import CalendarEvent, EventStatus
from app.models.task import Task, TaskPriority, TaskStatus, Commitment, CommitmentSource
from app.models.blueprint import WeekBlueprint, BlueprintStatus, ProposedFix


class TestCalendarEvent:
    def test_duration_minutes_calculated_correctly(self):
        event = CalendarEvent(
            event_id="1",
            title="Meeting",
            start=datetime(2024, 1, 15, 9, 0),
            end=datetime(2024, 1, 15, 10, 30),
            status=EventStatus.CONFIRMED,
        )
        assert event.duration_minutes == 90

    def test_all_day_event(self):
        event = CalendarEvent(
            event_id="2",
            title="Holiday",
            start=datetime(2024, 1, 15),
            end=datetime(2024, 1, 16),
            status=EventStatus.CONFIRMED,
            is_all_day=True,
        )
        assert event.is_all_day is True

    def test_default_status_is_confirmed(self):
        event = CalendarEvent(
            event_id="3",
            title="Test",
            start=datetime(2024, 1, 15, 9, 0),
            end=datetime(2024, 1, 15, 10, 0),
        )
        assert event.status == EventStatus.CONFIRMED

    def test_attendees_defaults_to_empty_list(self):
        event = CalendarEvent(
            event_id="4",
            title="Solo",
            start=datetime(2024, 1, 15, 9, 0),
            end=datetime(2024, 1, 15, 10, 0),
        )
        assert event.attendees == []


class TestTask:
    def test_task_created_with_defaults(self):
        task = Task(title="Do something")
        assert task.priority == TaskPriority.MEDIUM
        assert task.status == TaskStatus.PENDING
        assert task.estimated_minutes == 30
        assert task.roi_score == 5.0

    def test_task_id_auto_generated(self):
        task1 = Task(title="Task 1")
        task2 = Task(title="Task 2")
        assert task1.task_id != task2.task_id
        assert len(task1.task_id) == 32  # uuid4 hex

    def test_task_with_all_fields(self):
        task = Task(
            title="Write report",
            description="Q4 financial report",
            priority=TaskPriority.HIGH,
            status=TaskStatus.IN_PROGRESS,
            estimated_minutes=120,
            tags=["finance", "quarterly"],
        )
        assert task.priority == TaskPriority.HIGH
        assert "finance" in task.tags

    def test_invalid_priority_raises_error(self):
        with pytest.raises(Exception):
            Task(title="Bad task", priority="invalid_priority")


class TestCommitment:
    def test_commitment_created(self):
        c = Commitment(
            raw_text="I'll send the report by Friday",
            extracted_task="Send the report",
            source=CommitmentSource.EMAIL,
            source_reference="Re: Q4 Report",
        )
        assert c.commitment_id is not None
        assert c.source == CommitmentSource.EMAIL
        assert c.task_id is None  # not yet linked


class TestWeekBlueprint:
    def test_blueprint_defaults(self):
        bp = WeekBlueprint(
            user_id="user_1",
            week_start=datetime(2024, 1, 15),
            week_end=datetime(2024, 1, 22),
        )
        assert bp.status == BlueprintStatus.SIMULATING
        assert bp.deviations_detected == 0
        assert bp.conflicts_found == []

    def test_blueprint_id_auto_generated(self):
        bp1 = WeekBlueprint(
            user_id="u1",
            week_start=datetime(2024, 1, 15),
            week_end=datetime(2024, 1, 22),
        )
        bp2 = WeekBlueprint(
            user_id="u1",
            week_start=datetime(2024, 1, 22),
            week_end=datetime(2024, 1, 29),
        )
        assert bp1.blueprint_id != bp2.blueprint_id

    def test_proposed_fix_defaults(self):
        fix = ProposedFix(
            conflict_id="conf_001",
            description="Move meeting earlier",
            action_type="reschedule",
        )
        assert fix.approved is None  # pending
        assert fix.applied_at is None
