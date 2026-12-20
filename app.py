"""TaskFlow - Team Task Management System.

Cloud Computing course project (DevOps + Microsoft Azure).

Modules
  1. Dashboard  - KPIs, progress, status/priority breakdown, upcoming deadlines
  2. Tasks      - create, filter, change status, delete; due dates and overdue flags
  3. Projects   - group tasks, per-project progress, colour labels
  4. Team       - members, roles, workload
Operational endpoints
  /health       - JSON health status (used by CI/CD verification and Azure Health check)
  /api/tasks    - JSON list of tasks
"""
import os
import secrets
import sqlite3
import tempfile
from datetime import date, datetime, timedelta, timezone

from flask import (Flask, flash, g, jsonify, redirect, render_template, request,
                   url_for)

STATUSES = ["To Do", "In Progress", "Done"]
PRIORITIES = ["Low", "Medium", "High"]
PROJECT_COLORS = ["indigo", "emerald", "amber", "rose", "sky", "violet"]

SCHEMA = """
CREATE TABLE IF NOT EXISTS projects (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    description TEXT DEFAULT '',
    color TEXT NOT NULL DEFAULT 'indigo'
);
CREATE TABLE IF NOT EXISTS members (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    role TEXT DEFAULT '',
    email TEXT DEFAULT ''
);
CREATE TABLE IF NOT EXISTS tasks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    description TEXT DEFAULT '',
    status TEXT NOT NULL DEFAULT 'To Do',
    priority TEXT NOT NULL DEFAULT 'Medium',
    due_date TEXT,
    project_id INTEGER REFERENCES projects(id) ON DELETE SET NULL,
    member_id INTEGER REFERENCES members(id) ON DELETE SET NULL,
    created_at TEXT NOT NULL
);
"""

DEMO_PROJECTS = [
    ("Cloud Migration", "Move the platform to Microsoft Azure", "indigo"),
    ("Website Redesign", "New responsive UI for customers", "emerald"),
    ("Mobile App", "Android and iOS client", "amber"),
]
DEMO_MEMBERS = [
    ("Zia Ur Rehman", "Team Lead / DevOps", "zia@taskflow.dev"),
    ("Ayesha Khan", "Backend Developer", "ayesha@taskflow.dev"),
    ("Ali Raza", "Frontend Developer", "ali@taskflow.dev"),
    ("Sara Ahmed", "QA Engineer", "sara@taskflow.dev"),
]
DEMO_TASKS = [
    # title, description, status, priority, due (days from today), project, member
    ("Write Dockerfile", "Containerise the Flask app", "Done", "High", -2, 1, 1),
    ("Configure Jenkins pipeline", "Checkout, test, build, push, deploy", "In Progress", "High", 2, 1, 1),
    ("Set up GitHub Actions", "CI on PRs, CD on main", "In Progress", "High", 3, 1, 2),
    ("Azure Monitor dashboard", "Metrics, log stream and health check", "To Do", "Medium", 6, 1, 4),
    ("Design landing page", "Hero section and pricing table", "Done", "Medium", -5, 2, 3),
    ("Accessibility review", "Contrast and keyboard navigation", "To Do", "Low", -1, 2, 4),
    ("Login screen", "Email and password sign-in", "To Do", "Medium", 10, 3, 3),
    ("REST API for tasks", "JSON endpoints for mobile client", "Done", "High", -3, 3, 2),
]


def initials(name):
    parts = [p for p in (name or "").split() if p]
    return "".join(p[0] for p in parts[:2]).upper() or "?"


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.update(
        # All settings come from environment variables (12-factor app).
        SECRET_KEY=os.environ.get("SECRET_KEY") or secrets.token_hex(16),
        DB_PATH=os.environ.get("DB_PATH", os.path.join(tempfile.gettempdir(), "taskflow.db")),
        APP_ENV=os.environ.get("APP_ENV", "development"),
        APP_VERSION=os.environ.get("APP_VERSION", "local"),
        SEED_DEMO_DATA=os.environ.get("SEED_DEMO_DATA", "true").lower() == "true",
    )
    if test_config:
        app.config.update(test_config)

    # ---------- database helpers ----------
    def get_db():
        if "db" not in g:
            g.db = sqlite3.connect(app.config["DB_PATH"])
            g.db.row_factory = sqlite3.Row
            g.db.execute("PRAGMA foreign_keys = ON")
        return g.db

    @app.teardown_appcontext
    def close_db(_exc):
        db = g.pop("db", None)
        if db is not None:
            db.close()

    def init_db():
        db = sqlite3.connect(app.config["DB_PATH"])
        db.executescript(SCHEMA)
        empty = db.execute("SELECT COUNT(*) FROM projects").fetchone()[0] == 0
        if app.config["SEED_DEMO_DATA"] and empty:
            now = datetime.now(timezone.utc).isoformat(timespec="seconds")
            db.executemany("INSERT INTO projects (name, description, color) VALUES (?, ?, ?)",
                           DEMO_PROJECTS)
            db.executemany("INSERT INTO members (name, role, email) VALUES (?, ?, ?)", DEMO_MEMBERS)
            db.executemany(
                "INSERT INTO tasks (title, description, status, priority, due_date, project_id, "
                "member_id, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                [(title, desc, status, prio, (date.today() + timedelta(days=days)).isoformat(),
                  project, member, now)
                 for title, desc, status, prio, days, project, member in DEMO_TASKS])
        db.commit()
        db.close()

    init_db()

    TASK_QUERY = (
        "SELECT t.*, p.name AS project, p.color AS project_color, m.name AS member "
        "FROM tasks t LEFT JOIN projects p ON p.id = t.project_id "
        "LEFT JOIN members m ON m.id = t.member_id")

    def is_overdue(task):
        return bool(task["due_date"]) and task["status"] != "Done" \
            and task["due_date"] < date.today().isoformat()

    @app.context_processor
    def inject_globals():
        return {"app_env": app.config["APP_ENV"], "app_version": app.config["APP_VERSION"],
                "initials": initials, "is_overdue": is_overdue, "today": date.today()}

    @app.template_filter("nice_date")
    def nice_date(value):
        if not value:
            return "-"
        try:
            return datetime.strptime(value, "%Y-%m-%d").strftime("%d %b %Y")
        except ValueError:
            return value

    # ---------- Module 1: Dashboard ----------
    @app.route("/")
    def dashboard():
        db = get_db()
        counts = {s: 0 for s in STATUSES}
        for row in db.execute("SELECT status, COUNT(*) AS n FROM tasks GROUP BY status"):
            counts[row["status"]] = row["n"]
        priorities = {p: 0 for p in PRIORITIES}
        for row in db.execute("SELECT priority, COUNT(*) AS n FROM tasks "
                              "WHERE status != 'Done' GROUP BY priority"):
            priorities[row["priority"]] = row["n"]
        total = sum(counts.values())
        all_tasks = db.execute(TASK_QUERY).fetchall()
        stats = {
            "total": total,
            "counts": counts,
            "priorities": priorities,
            "open": total - counts["Done"],
            "progress": round(counts["Done"] * 100 / total) if total else 0,
            "overdue": sum(1 for t in all_tasks if is_overdue(t)),
            "projects": db.execute("SELECT COUNT(*) FROM projects").fetchone()[0],
            "members": db.execute("SELECT COUNT(*) FROM members").fetchone()[0],
        }
        upcoming = db.execute(
            TASK_QUERY + " WHERE t.status != 'Done' AND t.due_date IS NOT NULL "
            "ORDER BY t.due_date LIMIT 5").fetchall()
        recent = db.execute(TASK_QUERY + " ORDER BY t.id DESC LIMIT 6").fetchall()
        return render_template("dashboard.html", stats=stats, upcoming=upcoming, recent=recent,
                               active="dashboard")

    # ---------- Module 2: Tasks ----------
    @app.route("/tasks", methods=["GET", "POST"])
    def tasks():
        db = get_db()
        if request.method == "POST":
            title = request.form.get("title", "").strip()
            priority = request.form.get("priority", "Medium")
            if not title:
                flash("Task title is required.", "error")
            elif priority not in PRIORITIES:
                flash("Invalid priority.", "error")
            else:
                db.execute(
                    "INSERT INTO tasks (title, description, priority, due_date, project_id, "
                    "member_id, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (title, request.form.get("description", "").strip(), priority,
                     request.form.get("due_date") or None,
                     request.form.get("project_id") or None,
                     request.form.get("member_id") or None,
                     datetime.now(timezone.utc).isoformat(timespec="seconds")))
                db.commit()
                flash(f'Task "{title}" created.', "success")
                return redirect(url_for("tasks"))
            return render_tasks(db), 400
        return render_tasks(db)

    def render_tasks(db):
        status_filter = request.args.get("status")
        search = request.args.get("q", "").strip()
        query = TASK_QUERY
        params = ()
        if status_filter in STATUSES:
            query += " WHERE t.status = ?"
            params = (status_filter,)
        if search:
            query += (" AND" if params else " WHERE") + " t.title LIKE ?"
            params = params + (f"%{search}%",)
        rows = db.execute(query + " ORDER BY t.id DESC", params).fetchall()
        counts = {s: 0 for s in STATUSES}
        for row in db.execute("SELECT status, COUNT(*) AS n FROM tasks GROUP BY status"):
            counts[row["status"]] = row["n"]
        return render_template(
            "tasks.html", tasks=rows, statuses=STATUSES, priorities=PRIORITIES,
            status_filter=status_filter, counts=counts, total=sum(counts.values()),
            projects=db.execute("SELECT * FROM projects ORDER BY name").fetchall(),
            members=db.execute("SELECT * FROM members ORDER BY name").fetchall(),
            active="tasks")

    @app.post("/tasks/<int:task_id>/status")
    def update_status(task_id):
        status = request.form.get("status")
        if status in STATUSES:
            db = get_db()
            db.execute("UPDATE tasks SET status = ? WHERE id = ?", (status, task_id))
            db.commit()
            flash(f"Task moved to {status}.", "success")
        return redirect(request.referrer or url_for("tasks"))

    @app.post("/tasks/<int:task_id>/delete")
    def delete_task(task_id):
        db = get_db()
        db.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
        db.commit()
        flash("Task deleted.", "success")
        return redirect(url_for("tasks"))

    # ---------- Module 3: Projects ----------
    @app.route("/projects", methods=["GET", "POST"])
    def projects():
        db = get_db()
        status_code = 200
        if request.method == "POST":
            name = request.form.get("name", "").strip()
            color = request.form.get("color", "indigo")
            if not name:
                flash("Project name is required.", "error")
                status_code = 400
            else:
                try:
                    db.execute("INSERT INTO projects (name, description, color) VALUES (?, ?, ?)",
                               (name, request.form.get("description", "").strip(),
                                color if color in PROJECT_COLORS else "indigo"))
                    db.commit()
                    flash(f'Project "{name}" created.', "success")
                    return redirect(url_for("projects"))
                except sqlite3.IntegrityError:
                    flash("A project with this name already exists.", "error")
                    status_code = 400
        rows = db.execute(
            "SELECT p.*, COUNT(t.id) AS task_count, "
            "SUM(CASE WHEN t.status = 'Done' THEN 1 ELSE 0 END) AS done_count "
            "FROM projects p LEFT JOIN tasks t ON t.project_id = p.id "
            "GROUP BY p.id ORDER BY p.name").fetchall()
        return render_template("projects.html", projects=rows, colors=PROJECT_COLORS,
                               active="projects"), status_code

    @app.post("/projects/<int:project_id>/delete")
    def delete_project(project_id):
        db = get_db()
        db.execute("DELETE FROM projects WHERE id = ?", (project_id,))
        db.commit()
        flash("Project deleted. Its tasks were kept without a project.", "success")
        return redirect(url_for("projects"))

    # ---------- Module 4: Team ----------
    @app.route("/team", methods=["GET", "POST"])
    def team():
        db = get_db()
        status_code = 200
        if request.method == "POST":
            name = request.form.get("name", "").strip()
            if not name:
                flash("Member name is required.", "error")
                status_code = 400
            else:
                db.execute("INSERT INTO members (name, role, email) VALUES (?, ?, ?)",
                           (name, request.form.get("role", "").strip(),
                            request.form.get("email", "").strip()))
                db.commit()
                flash(f"{name} joined the team.", "success")
                return redirect(url_for("team"))
        rows = db.execute(
            "SELECT m.*, COUNT(t.id) AS task_count, "
            "SUM(CASE WHEN t.status != 'Done' THEN 1 ELSE 0 END) AS open_count "
            "FROM members m LEFT JOIN tasks t ON t.member_id = m.id "
            "GROUP BY m.id ORDER BY m.name").fetchall()
        return render_template("team.html", members=rows, active="team"), status_code

    @app.post("/team/<int:member_id>/delete")
    def delete_member(member_id):
        db = get_db()
        db.execute("DELETE FROM members WHERE id = ?", (member_id,))
        db.commit()
        flash("Member removed. Their tasks are now unassigned.", "success")
        return redirect(url_for("team"))

    # ---------- API + health ----------
    @app.get("/api/tasks")
    def api_tasks():
        rows = get_db().execute("SELECT * FROM tasks ORDER BY id").fetchall()
        return jsonify([dict(r) for r in rows])

    @app.get("/health")
    def health():
        get_db().execute("SELECT 1")
        return jsonify(status="healthy", version=app.config["APP_VERSION"],
                       environment=app.config["APP_ENV"])

    @app.errorhandler(404)
    def not_found(_err):
        return render_template("404.html", active=None), 404

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=True)
