"""Automated tests for TaskFlow (run with: python -m pytest -v tests)."""
import pytest

from app import create_app


@pytest.fixture
def client(tmp_path):
    app = create_app({"DB_PATH": str(tmp_path / "test.db"), "TESTING": True,
                      "APP_VERSION": "test", "SECRET_KEY": "test-key"})
    return app.test_client()


def find_task(client, title):
    return next(t for t in client.get("/api/tasks").get_json() if t["title"] == title)


# ---------- health & pages ----------
def test_health_endpoint(client):
    res = client.get("/health")
    assert res.status_code == 200
    assert res.get_json()["status"] == "healthy"


def test_health_reports_version(client):
    assert client.get("/health").get_json()["version"] == "test"


def test_dashboard_loads(client):
    res = client.get("/")
    assert res.status_code == 200
    assert b"Dashboard" in res.data


@pytest.mark.parametrize("path", ["/tasks", "/projects", "/team"])
def test_module_pages_load(client, path):
    assert client.get(path).status_code == 200


def test_unknown_page_returns_404(client):
    res = client.get("/does-not-exist")
    assert res.status_code == 404
    assert b"Page not found" in res.data


# ---------- tasks ----------
def test_add_task(client):
    res = client.post("/tasks", data={"title": "Write report", "priority": "High",
                                      "due_date": "2030-01-15"}, follow_redirects=True)
    assert res.status_code == 200
    assert b"Write report" in res.data
    assert find_task(client, "Write report")["due_date"] == "2030-01-15"


def test_task_title_required(client):
    res = client.post("/tasks", data={"title": "", "priority": "Low"})
    assert res.status_code == 400


def test_invalid_priority_rejected(client):
    assert client.post("/tasks", data={"title": "X", "priority": "Urgent"}).status_code == 400


def test_change_task_status(client):
    client.post("/tasks", data={"title": "Deploy app", "priority": "Medium"})
    task = find_task(client, "Deploy app")
    client.post(f"/tasks/{task['id']}/status", data={"status": "Done"})
    assert find_task(client, "Deploy app")["status"] == "Done"


def test_filter_tasks_by_status(client):
    client.post("/tasks", data={"title": "Filter me", "priority": "Low"})
    assert b"Filter me" in client.get("/tasks?status=To Do").data
    assert b"Filter me" not in client.get("/tasks?status=Done").data


def test_delete_task(client):
    client.post("/tasks", data={"title": "Temp task", "priority": "Low"})
    task = find_task(client, "Temp task")
    client.post(f"/tasks/{task['id']}/delete")
    assert "Temp task" not in [t["title"] for t in client.get("/api/tasks").get_json()]


# ---------- projects ----------
def test_add_project_and_duplicate(client):
    assert client.post("/projects", data={"name": "Website", "color": "rose"}).status_code == 302
    assert client.post("/projects", data={"name": "Website"}).status_code == 400


def test_delete_project_keeps_tasks(client):
    client.post("/projects", data={"name": "Temp Project"})
    client.post("/tasks", data={"title": "Orphan task", "priority": "Low", "project_id": "4"})
    client.post("/projects/4/delete")
    assert find_task(client, "Orphan task")["project_id"] is None


# ---------- team ----------
def test_add_team_member(client):
    res = client.post("/team", data={"name": "Hamza Ali", "role": "Developer"},
                      follow_redirects=True)
    assert b"Hamza Ali" in res.data


def test_member_name_required(client):
    assert client.post("/team", data={"name": ""}).status_code == 400


def test_search_tasks(client):
    client.post("/tasks", data={"title": "Unique search item", "priority": "Low"})
    res = client.get("/tasks?q=Unique")
    assert b"Unique search item" in res.data
    assert b"Write Dockerfile" not in res.data
