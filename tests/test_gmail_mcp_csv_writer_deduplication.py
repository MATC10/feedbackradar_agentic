"""Check that each Gmail message is written and returned at most once per batch."""

import copy
import csv

import pytest

from app.integrations.gmail_mcp.csv_writer import append_new_gmail_mcp_feedback


@pytest.mark.parametrize(
    ("message_ids", "saved_ids", "expected_indexes"),
    [
        (["one", "one"], [], [0]),
        (["one", "two", "one"], [], [0, 1]),
        (["one", "one", "two", "two"], [], [0, 2]),
        (["old", "one", "one", "two", "old"], ["old"], [1, 3]),
        (["old", "old"], ["old"], []),
        ([], [], []),
    ],
)
def test_batch_deduplication_preserves_first_message_and_order(
    tmp_path, message_ids, saved_ids, expected_indexes
):
    csv_path = tmp_path / "feedback.csv"
    previous = [
        {"id": message_id, "nombre": "Existing", "reseña": "Already stored"}
        for message_id in saved_ids
    ]
    append_new_gmail_mcp_feedback(previous, str(csv_path))
    emails = [
        {
            "id": message_id,
            "nombre": f"Sender {index}",
            "fecha": "2026-11-30",
            "reseña": f"Feedback {index}",
            "plataforma": "Email",
        }
        for index, message_id in enumerate(message_ids)
    ]
    original = copy.deepcopy(emails)
    first_messages = [emails[index] for index in expected_indexes]
    expected = [message["id"] for message in first_messages]

    count, new_emails = append_new_gmail_mcp_feedback(emails, str(csv_path))

    assert count == len(first_messages)
    assert new_emails == first_messages
    assert emails == original
    if not previous and not first_messages:
        assert not csv_path.exists()
        return

    with csv_path.open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == len(previous) + len(first_messages)
    assert [row["reseña"] for row in rows] == [
        message["reseña"] for message in previous + first_messages
    ]
    ids_path = tmp_path / "feedback.csv.ids"
    assert set(ids_path.read_text(encoding="utf-8").splitlines()) == set(saved_ids + expected)
    assert append_new_gmail_mcp_feedback(emails, str(csv_path)) == (0, [])
