from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from functools import wraps
from pathlib import Path

from flask import (
    Flask,
    current_app,
    g,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash


DEFAULT_USERNAME = "erik"
DEFAULT_PASSWORD = "erik123"


def get_db() -> sqlite3.Connection:
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
    return g.db


def close_db(_: object | None = None) -> None:
    db = g.pop("db", None)
    if db is not None:
        db.close()


def login_required(api: bool = False):
    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if "user_id" not in session:
                if api:
                    return jsonify({"error": "authentication required"}), 401
                return redirect(url_for("login"))
            return view(*args, **kwargs)

        return wrapped

    return decorator


def init_db(database_path: str) -> None:
    connection = sqlite3.connect(database_path)
    try:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS projects (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                created_at TEXT NOT NULL
            )
            """
        )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS saved_places (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                project_id INTEGER,
                place_name TEXT NOT NULL,
                latitude REAL NOT NULL,
                longitude REAL NOT NULL,
                note TEXT,
                created_at TEXT NOT NULL,
                FOREIGN KEY (project_id) REFERENCES projects (id)
            )
            """
        )
        columns = {
            row[1] for row in connection.execute("PRAGMA table_info(saved_places)").fetchall()
        }
        if "project_id" not in columns:
            connection.execute("ALTER TABLE saved_places ADD COLUMN project_id INTEGER")

        connection.execute(
            "CREATE INDEX IF NOT EXISTS idx_saved_places_project_id ON saved_places (project_id)"
        )

        connection.execute(
            "INSERT OR IGNORE INTO users (username, password_hash, created_at) VALUES (?, ?, ?)",
            (
                DEFAULT_USERNAME,
                generate_password_hash(DEFAULT_PASSWORD),
                datetime.now(timezone.utc).isoformat(timespec="seconds"),
            ),
        )

        connection.commit()
    finally:
        connection.close()


def create_app(test_config: dict[str, object] | None = None) -> Flask:
    app = Flask(__name__)
    app.config["SECRET_KEY"] = "dev-secret-key-change-me"
    app.config["DATABASE"] = str(Path(app.instance_path) / "myplacses.sqlite")

    if test_config:
        app.config.update(test_config)

    Path(app.instance_path).mkdir(parents=True, exist_ok=True)
    init_db(app.config["DATABASE"])
    app.teardown_appcontext(close_db)

    @app.route("/login", methods=["GET", "POST"])
    def login() -> str:
        if request.method == "GET":
            if "user_id" in session:
                return redirect(url_for("index"))
            return render_template("login.html", error=None)

        username = str(request.form.get("username", "")).strip()
        password = str(request.form.get("password", ""))

        db = get_db()
        user = db.execute(
            "SELECT id, username, password_hash FROM users WHERE username = ?",
            (username,),
        ).fetchone()

        if user is None or not check_password_hash(user["password_hash"], password):
            return render_template("login.html", error="Fel användarnamn eller lösenord.")

        session.clear()
        session["user_id"] = user["id"]
        session["username"] = user["username"]
        return redirect(url_for("index"))

    @app.post("/logout")
    def logout() -> str:
        session.clear()
        return redirect(url_for("login"))

    @app.get("/")
    @login_required()
    def index() -> str:
        return render_template("index.html", username=session.get("username", ""))

    @app.get("/api/projects")
    @login_required(api=True)
    def list_projects() -> tuple[dict[str, object], int]:
        db = get_db()
        rows = db.execute(
            """
            SELECT id, name, created_at
            FROM projects
            ORDER BY name ASC
            """
        ).fetchall()
        return jsonify([dict(row) for row in rows]), 200

    @app.post("/api/projects")
    @login_required(api=True)
    def create_project() -> tuple[dict[str, object], int]:
        payload = request.get_json(silent=True) or {}
        name = str(payload.get("name", "")).strip()
        if not name:
            return jsonify({"error": "name is required"}), 400

        created_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
        db = get_db()
        try:
            cursor = db.execute(
                "INSERT INTO projects (name, created_at) VALUES (?, ?)",
                (name, created_at),
            )
            db.commit()
        except sqlite3.IntegrityError:
            return jsonify({"error": "project name already exists"}), 409

        return jsonify({"id": cursor.lastrowid, "name": name, "created_at": created_at}), 201

    @app.get("/api/location")
    @login_required(api=True)
    def latest_location() -> tuple[str, int] | tuple[dict[str, object], int]:
        project_id = request.args.get("project_id", type=int)
        db = get_db()
        if project_id is not None:
            row = db.execute(
                """
                SELECT sp.project_id, p.name AS project_name, sp.place_name, sp.latitude, sp.longitude, sp.note, sp.created_at
                FROM saved_places AS sp
                LEFT JOIN projects AS p ON p.id = sp.project_id
                WHERE sp.project_id = ?
                ORDER BY sp.id DESC
                LIMIT 1
                """,
                (project_id,),
            ).fetchone()
        else:
            row = db.execute(
                """
                SELECT sp.project_id, p.name AS project_name, sp.place_name, sp.latitude, sp.longitude, sp.note, sp.created_at
                FROM saved_places AS sp
                LEFT JOIN projects AS p ON p.id = sp.project_id
                ORDER BY sp.id DESC
                LIMIT 1
                """
            ).fetchone()
        if row is None:
            return jsonify(None), 200
        return jsonify(dict(row)), 200

    @app.get("/api/locations")
    @login_required(api=True)
    def list_locations() -> tuple[dict[str, object], int]:
        project_id = request.args.get("project_id", type=int)
        db = get_db()
        if project_id is not None:
            rows = db.execute(
                """
                SELECT sp.project_id, p.name AS project_name, sp.place_name, sp.latitude, sp.longitude, sp.note, sp.created_at
                FROM saved_places AS sp
                LEFT JOIN projects AS p ON p.id = sp.project_id
                WHERE sp.project_id = ?
                ORDER BY sp.id DESC
                LIMIT 20
                """,
                (project_id,),
            ).fetchall()
        else:
            rows = db.execute(
                """
                SELECT sp.project_id, p.name AS project_name, sp.place_name, sp.latitude, sp.longitude, sp.note, sp.created_at
                FROM saved_places AS sp
                LEFT JOIN projects AS p ON p.id = sp.project_id
                ORDER BY sp.id DESC
                LIMIT 20
                """
            ).fetchall()
        return jsonify([dict(row) for row in rows]), 200

    @app.post("/api/location")
    @login_required(api=True)
    def save_location() -> tuple[dict[str, object], int]:
        payload = request.get_json(silent=True) or {}
        place_name = str(payload.get("place_name", "")).strip()
        note = str(payload.get("note", "")).strip()
        latitude = payload.get("latitude")
        longitude = payload.get("longitude")
        project_id = payload.get("project_id")

        if not place_name:
            return jsonify({"error": "place_name is required"}), 400

        try:
            lat_value = float(latitude)
            lng_value = float(longitude)
        except (TypeError, ValueError):
            return jsonify({"error": "latitude and longitude must be numeric"}), 400

        try:
            project_id_value = int(project_id)
        except (TypeError, ValueError):
            return jsonify({"error": "project_id is required and must be numeric"}), 400

        created_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
        db = get_db()
        project_exists = db.execute(
            "SELECT id FROM projects WHERE id = ?",
            (project_id_value,),
        ).fetchone()
        if project_exists is None:
            return jsonify({"error": "project not found"}), 404

        db.execute(
            """
            INSERT INTO saved_places (project_id, place_name, latitude, longitude, note, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (project_id_value, place_name, lat_value, lng_value, note, created_at),
        )
        db.commit()

        return (
            jsonify(
                {
                    "project_id": project_id_value,
                    "place_name": place_name,
                    "latitude": lat_value,
                    "longitude": lng_value,
                    "note": note,
                    "created_at": created_at,
                }
            ),
            201,
        )

    return app
