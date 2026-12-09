from dataclasses import replace

from fastapi.testclient import TestClient

from app.api.v1 import cron
from app.db.session import get_db
from app.main import app


def test_cron_requires_configured_secret(monkeypatch):
    settings = cron.get_settings()
    path = "/api/v1/cron/overdue-task-reminders"
    headers = {"Authorization": "Bearer test-cron-secret"}
    with TestClient(app) as client:
        monkeypatch.setattr(cron, "get_settings", lambda: replace(settings, cron_secret=None))
        assert client.get(path, headers=headers).status_code == 401

        monkeypatch.setattr(
            cron, "get_settings", lambda: replace(settings, cron_secret="test-cron-secret")
        )
        assert client.get(path).status_code == 401
        assert client.get(path, headers={"Authorization": "Bearer wrong"}).status_code == 401

        db = object()
        monkeypatch.setitem(app.dependency_overrides, get_db, lambda: db)

        def send_reminders(session):
            assert session is db
            return 2

        monkeypatch.setattr(cron, "send_overdue_task_reminders", send_reminders)
        response = client.get(path, headers=headers)
        assert response.status_code == 200
        assert response.json() == {"created": 2}
