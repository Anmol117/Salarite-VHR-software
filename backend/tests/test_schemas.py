"""Unit tests for Pydantic schema validation (Task 2.2)."""

from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from schemas import InterviewCreate, TaskUpdate


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _interview_base(**overrides) -> dict:
    """Return a minimal valid InterviewCreate payload, with optional overrides."""
    base = {
        "candidate_name": "Alice Smith",
        "candidate_email": "alice@example.com",
        "mode": "voice",
        "scheduled_at": datetime(2025, 9, 1, 10, 0, 0, tzinfo=timezone.utc),
    }
    base.update(overrides)
    return base


# ---------------------------------------------------------------------------
# TaskUpdate tests
# ---------------------------------------------------------------------------

class TestTaskUpdate:
    def test_both_none_produces_all_none_fields(self):
        """
        TaskUpdate allows both fields to be None at the schema level.
        The endpoint guard (status is None and progress_note is None) is what
        should raise an error; this test confirms that the schema itself
        doesn't reject the payload so the endpoint can produce a proper 422.
        """
        update = TaskUpdate(status=None, progress_note=None)
        assert update.status is None
        assert update.progress_note is None

    def test_both_none_detected_by_guard(self):
        """Simulate the endpoint-level guard that rejects an all-None TaskUpdate."""
        update = TaskUpdate(status=None, progress_note=None)
        is_invalid = update.status is None and update.progress_note is None
        assert is_invalid, "Guard should detect both fields being None"

    def test_status_only_is_valid(self):
        update = TaskUpdate(status="in_progress", progress_note=None)
        assert update.status == "in_progress"
        assert update.progress_note is None

    def test_note_only_is_valid(self):
        update = TaskUpdate(status=None, progress_note="Working on it")
        assert update.status is None
        assert update.progress_note == "Working on it"

    def test_both_provided_is_valid(self):
        update = TaskUpdate(status="completed", progress_note="Done")
        assert update.status == "completed"
        assert update.progress_note == "Done"

    def test_invalid_status_raises(self):
        with pytest.raises(ValidationError):
            TaskUpdate(status="unknown")


# ---------------------------------------------------------------------------
# InterviewCreate — mode normalization tests
# ---------------------------------------------------------------------------

class TestInterviewModeNormalization:
    def test_voice_uppercase_normalizes(self):
        interview = InterviewCreate(**_interview_base(mode="VOICE"))
        assert interview.mode == "voice"

    def test_video_mixed_case_normalizes(self):
        interview = InterviewCreate(**_interview_base(mode="Video"))
        assert interview.mode == "video"

    def test_chat_uppercase_normalizes(self):
        interview = InterviewCreate(**_interview_base(mode="CHAT"))
        assert interview.mode == "chat"

    def test_voice_already_lowercase(self):
        interview = InterviewCreate(**_interview_base(mode="voice"))
        assert interview.mode == "voice"

    def test_video_already_lowercase(self):
        interview = InterviewCreate(**_interview_base(mode="video"))
        assert interview.mode == "video"

    def test_chat_already_lowercase(self):
        interview = InterviewCreate(**_interview_base(mode="chat"))
        assert interview.mode == "chat"

    def test_invalid_mode_raises_validation_error(self):
        with pytest.raises(ValidationError):
            InterviewCreate(**_interview_base(mode="invalid"))

    def test_empty_mode_raises_validation_error(self):
        with pytest.raises(ValidationError):
            InterviewCreate(**_interview_base(mode=""))

    def test_whitespace_mode_raises_validation_error(self):
        with pytest.raises(ValidationError):
            InterviewCreate(**_interview_base(mode="  voice  "))
