from app import create_app


def test_index_route_returns_200() -> None:
    app = create_app()
    client = app.test_client()

    response = client.get("/")

    assert response.status_code == 200
    assert b"myplacses" in response.data


def test_can_save_and_fetch_latest_place() -> None:
    app = create_app()
    client = app.test_client()

    post_response = client.post(
        "/api/location",
        json={
            "place_name": "Kontoret",
            "latitude": 57.70887,
            "longitude": 11.97456,
            "note": "Mote med teamet",
        },
    )

    assert post_response.status_code == 201

    latest_response = client.get("/api/location")
    assert latest_response.status_code == 200
    latest_payload = latest_response.get_json()
    assert latest_payload["place_name"] == "Kontoret"
    assert latest_payload["note"] == "Mote med teamet"

    list_response = client.get("/api/locations")
    assert list_response.status_code == 200
    list_payload = list_response.get_json()
    assert isinstance(list_payload, list)
    assert len(list_payload) >= 1
