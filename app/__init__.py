from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from flask import Flask, current_app, g, jsonify, render_template, request


def get_db() -> sqlite3.Connection:
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
    return g.db


def close_db(_: object | None = None) -> None:
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db(database_path: str) -> None:
    connection = sqlite3.connect(database_path)
    try:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS saved_places (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                place_name TEXT NOT NULL,
                latitude REAL NOT NULL,
                longitude REAL NOT NULL,
                note TEXT,
                created_at TEXT NOT NULL
            )
            """
        )
        connection.commit()
    finally:
        connection.close()


def create_app() -> Flask:
    app = Flask(__name__)
    app.config["DATABASE"] = str(Path(app.instance_path) / "myplacses.sqlite")

    Path(app.instance_path).mkdir(parents=True, exist_ok=True)
    init_db(app.config["DATABASE"])
    app.teardown_appcontext(close_db)

    @app.get("/")
    def index() -> str:
        return render_template("index.html")

    @app.get("/api/location")
    def latest_location() -> tuple[str, int] | tuple[dict[str, object], int]:
        db = get_db()
        row = db.execute(
            """
            SELECT place_name, latitude, longitude, note, created_at
            FROM saved_places
            ORDER BY id DESC
            LIMIT 1
            """
        ).fetchone()
        if row is None:
            return jsonify(None), 200
        return jsonify(dict(row)), 200

    @app.get("/api/locations")
    def list_locations() -> tuple[dict[str, object], int]:
        db = get_db()
        rows = db.execute(
            """
            SELECT place_name, latitude, longitude, note, created_at
            FROM saved_places
            ORDER BY id DESC
            LIMIT 20
            """
        ).fetchall()
        return jsonify([dict(row) for row in rows]), 200

    @app.post("/api/location")
    def save_location() -> tuple[dict[str, object], int]:
        payload = request.get_json(silent=True) or {}
        place_name = str(payload.get("place_name", "")).strip()
        note = str(payload.get("note", "")).strip()
        latitude = payload.get("latitude")
        longitude = payload.get("longitude")

        if not place_name:
            return jsonify({"error": "place_name is required"}), 400

        try:
            lat_value = float(latitude)
            lng_value = float(longitude)
        except (TypeError, ValueError):
            return jsonify({"error": "latitude and longitude must be numeric"}), 400

        created_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
        db = get_db()
        db.execute(
            """
            INSERT INTO saved_places (place_name, latitude, longitude, note, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (place_name, lat_value, lng_value, note, created_at),
        )
        db.commit()

        return (
            jsonify(
                {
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
