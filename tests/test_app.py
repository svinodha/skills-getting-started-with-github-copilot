"""
FastAPI tests for the Mergington High School API.

These tests follow the AAA pattern:
- Arrange: set up request data and expectations
- Act: call the API via TestClient
- Assert: verify response status, payload, and server state
"""
from __future__ import annotations

import copy
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from app import activities, app  # noqa: E402


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)


@pytest.fixture(autouse=True)
def reset_activities() -> None:
    original_activities = copy.deepcopy(activities)
    yield
    activities.clear()
    activities.update(copy.deepcopy(original_activities))


class TestGetActivities:
    def test_get_activities_returns_all_activities(self, client: TestClient) -> None:
        # Arrange
        expected_activity_names = {
            "Chess Club",
            "Programming Class",
            "Gym Class",
            "Soccer Team",
            "Swimming Club",
            "Drama Society",
            "Art Club",
            "Math League",
            "Science Club",
        }

        # Act
        response = client.get("/activities")

        # Assert
        assert response.status_code == 200
        data = response.json()
        assert set(data.keys()) == expected_activity_names
        assert data["Chess Club"]["participants"] == [
            "michael@mergington.edu",
            "daniel@mergington.edu",
        ]

    def test_get_activities_includes_required_fields(self, client: TestClient) -> None:
        # Arrange
        required_fields = {"description", "schedule", "max_participants", "participants"}

        # Act
        response = client.get("/activities")

        # Assert
        assert response.status_code == 200
        chess_club = response.json()["Chess Club"]
        assert required_fields.issubset(chess_club.keys())
        assert isinstance(chess_club["participants"], list)


class TestSignup:
    def test_signup_successful(self, client: TestClient) -> None:
        # Arrange
        activity_name = "Chess Club"
        email = "newstudent@mergington.edu"

        # Act
        response = client.post(
            f"/activities/{activity_name}/signup",
            params={"email": email},
        )

        # Assert
        assert response.status_code == 200
        assert response.json() == {"message": f"Signed up {email} for {activity_name}"}

        participants = client.get("/activities").json()[activity_name]["participants"]
        assert email in participants

    def test_signup_duplicate_fails(self, client: TestClient) -> None:
        # Arrange
        activity_name = "Chess Club"
        email = "michael@mergington.edu"

        # Act
        response = client.post(
            f"/activities/{activity_name}/signup",
            params={"email": email},
        )

        # Assert
        assert response.status_code == 400
        assert response.json() == {"detail": "Student already signed up"}

    def test_signup_nonexistent_activity_fails(self, client: TestClient) -> None:
        # Arrange
        activity_name = "Nonexistent Activity"
        email = "student@mergington.edu"

        # Act
        response = client.post(
            f"/activities/{activity_name}/signup",
            params={"email": email},
        )

        # Assert
        assert response.status_code == 404
        assert response.json() == {"detail": "Activity not found"}


class TestRemoveParticipant:
    def test_remove_participant_successful(self, client: TestClient) -> None:
        # Arrange
        activity_name = "Chess Club"
        email = "michael@mergington.edu"
        before_participants = client.get("/activities").json()[activity_name]["participants"]

        # Act
        response = client.delete(
            f"/activities/{activity_name}/participants",
            params={"email": email},
        )

        # Assert
        assert response.status_code == 200
        assert response.json() == {"message": f"Removed {email} from {activity_name}"}

        after_participants = client.get("/activities").json()[activity_name]["participants"]
        assert email not in after_participants
        assert len(after_participants) == len(before_participants) - 1

    def test_remove_missing_participant_fails(self, client: TestClient) -> None:
        # Arrange
        activity_name = "Chess Club"
        email = "nonexistent@mergington.edu"

        # Act
        response = client.delete(
            f"/activities/{activity_name}/participants",
            params={"email": email},
        )

        # Assert
        assert response.status_code == 404
        assert response.json() == {"detail": "Participant not found"}

    def test_remove_from_nonexistent_activity_fails(self, client: TestClient) -> None:
        # Arrange
        activity_name = "Nonexistent Activity"
        email = "student@mergington.edu"

        # Act
        response = client.delete(
            f"/activities/{activity_name}/participants",
            params={"email": email},
        )

        # Assert
        assert response.status_code == 404
        assert response.json() == {"detail": "Activity not found"}
