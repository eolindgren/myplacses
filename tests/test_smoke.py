from app import create_app


def login(client) -> None:
    response = client.post(
        "/login",
        data={"username": "erik", "password": "erik123"},
        follow_redirects=False,
    )
    assert response.status_code == 302


def test_index_requires_login(tmp_path) -> None:
    database_path = tmp_path / "test-auth.sqlite"
    app = create_app(
        test_config={
            "TESTING": True,
            "DATABASE": str(database_path),
        }
    )
    client = app.test_client()

    response = client.get("/")

    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_login_page_returns_200(tmp_path) -> None:
    database_path = tmp_path / "test-login-page.sqlite"
    app = create_app(
        test_config={
            "TESTING": True,
            "DATABASE": str(database_path),
        }
    )
    client = app.test_client()

    response = client.get("/login")

    assert response.status_code == 200
    assert b"Logga in" in response.data


def test_can_save_and_fetch_latest_place(tmp_path) -> None:
    database_path = tmp_path / "test.sqlite"
    app = create_app(
        test_config={
            "TESTING": True,
            "DATABASE": str(database_path),
        }
    )
    client = app.test_client()
    login(client)

    project_response = client.post("/api/projects", json={"name": "Projekt A"})
    assert project_response.status_code == 201
    project_id = project_response.get_json()["id"]

    second_project_response = client.post("/api/projects", json={"name": "Projekt B"})
    assert second_project_response.status_code == 201
    second_project_id = second_project_response.get_json()["id"]

    post_response = client.post(
        "/api/location",
        json={
            "project_id": project_id,
            "place_name": "Kontoret",
            "latitude": 57.70887,
            "longitude": 11.97456,
            "note": "Mote med teamet",
        },
    )

    assert post_response.status_code == 201

    second_post_response = client.post(
        "/api/location",
        json={
            "project_id": second_project_id,
            "place_name": "Lager",
            "latitude": 59.3293,
            "longitude": 18.0686,
            "note": "Inventering",
        },
    )

    assert second_post_response.status_code == 201

    latest_response = client.get(f"/api/location?project_id={project_id}")
    assert latest_response.status_code == 200
    latest_payload = latest_response.get_json()
    assert latest_payload["place_name"] == "Kontoret"
    assert latest_payload["note"] == "Mote med teamet"
    assert latest_payload["project_id"] == project_id

    list_response = client.get(f"/api/locations?project_id={project_id}")
    assert list_response.status_code == 200
    list_payload = list_response.get_json()
    assert isinstance(list_payload, list)
    assert len(list_payload) >= 1
    assert all(item["project_id"] == project_id for item in list_payload)


def test_api_requires_login(tmp_path) -> None:
    database_path = tmp_path / "test-api-auth.sqlite"
    app = create_app(
        test_config={
            "TESTING": True,
            "DATABASE": str(database_path),
        }
    )
    client = app.test_client()

    response = client.get("/api/projects")

    assert response.status_code == 401
