import io

from fastapi.testclient import TestClient
from PIL import Image

from backend.app.services.match_image import HEIGHT, WIDTH, render_match_image
from backend.tests.conftest import ADMIN_PASSWORD


def _setup(admin: TestClient, names: tuple[str, ...] = ("Ana", "Bruno", "Carla")) -> tuple[dict, dict[str, str]]:
    """Create people and a drawn draw as the admin; return the draw and each person's password."""
    passwords, ids = {}, []
    for n in names:
        body = admin.post("/api/admin/people", json={"name": n, "lang": "pt"}).json()
        passwords[body["person"]["username"]] = body["password"]
        ids.append(body["person"]["id"])
    draw = admin.post("/api/admin/draws", json={"name": "Famiglia", "emoji": "🏠"}).json()
    admin.post(f"/api/admin/draws/{draw['id']}/members", json={"person_ids": ids})
    admin.post(f"/api/admin/draws/{draw['id']}/run")
    admin.cookies.clear()
    return draw, passwords


def _login(client: TestClient, username: str, password: str) -> None:
    client.cookies.clear()
    assert client.post("/api/auth/login", json={"username": username, "password": password}).status_code == 200


def test_match_image_renders_long_and_accented_names() -> None:
    for name in ("Débora", "Maria Giuseppina Francesca Lùcia Sant'Angelo", "Xiomarabcdefghijklmnopqrstuvwxyz"):
        png = render_match_image("Amici del Lavoro", name, "it")
        image = Image.open(io.BytesIO(png))
        assert image.format == "PNG"
        assert image.size == (WIDTH, HEIGHT)


def test_my_draws_never_leaks_the_match_name(admin: TestClient) -> None:
    draw, passwords = _setup(admin)
    _login(admin, "ana", passwords["ana"])

    cards = admin.get("/api/my/draws").json()
    assert len(cards) == 1
    card = cards[0]
    assert card["id"] == draw["id"] and card["emoji"] == "🏠"
    assert card["drawn"] is True and card["seen"] is False
    assert card["my_wishlist"] == "" and card["match_wishlist"] == ""
    text = str(cards)
    assert "Bruno" not in text and "Carla" not in text and "bruno" not in text and "carla" not in text


def test_wishlists_reach_the_giver(admin: TestClient) -> None:
    draw, passwords = _setup(admin)
    url = f"/api/my/draws/{draw['id']}/wishlist"
    for user in passwords:
        _login(admin, user, passwords[user])
        assert admin.put(url, json={"wishlist": f"  idea from {user}  "}).status_code == 204

    # Each person reads the wishlist of someone else, and the three wishlists are all read once.
    read = []
    for user in passwords:
        _login(admin, user, passwords[user])
        card = admin.get("/api/my/draws").json()[0]
        assert card["my_wishlist"] == f"idea from {user}"
        assert card["match_wishlist"] != card["my_wishlist"]
        read.append(card["match_wishlist"])
    assert sorted(read) == sorted(f"idea from {u}" for u in passwords)


def test_wishlist_length_limit(admin: TestClient) -> None:
    draw, passwords = _setup(admin)
    _login(admin, "ana", passwords["ana"])
    r = admin.put(f"/api/my/draws/{draw['id']}/wishlist", json={"wishlist": "x" * 501})
    assert r.status_code == 422


def test_image_marks_seen_and_is_not_cached(admin: TestClient) -> None:
    draw, passwords = _setup(admin)
    _login(admin, "ana", passwords["ana"])
    r = admin.get(f"/api/my/draws/{draw['id']}/match/image?lang=en")
    assert r.status_code == 200
    assert r.headers["content-type"] == "image/png"
    assert r.headers["cache-control"] == "no-store"
    assert admin.get("/api/my/draws").json()[0]["seen"] is True


def test_admin_sees_seen_but_not_pairs(admin: TestClient) -> None:
    draw, passwords = _setup(admin)
    _login(admin, "ana", passwords["ana"])
    admin.get(f"/api/my/draws/{draw['id']}/match/image")
    _login(admin, "admin", ADMIN_PASSWORD)
    members = admin.get(f"/api/admin/draws/{draw['id']}").json()["members"]
    assert {m["name"]: m["seen"] for m in members} == {"Ana": True, "Bruno": False, "Carla": False}


def test_draft_draw_has_no_match(admin: TestClient) -> None:
    ids = [admin.post("/api/admin/people", json={"name": n}).json() for n in ("Ana", "Bruno")]
    draw = admin.post("/api/admin/draws", json={"name": "Bozza"}).json()
    admin.post(f"/api/admin/draws/{draw['id']}/members", json={"person_ids": [p["person"]["id"] for p in ids]})
    _login(admin, "ana", ids[0]["password"])

    card = admin.get("/api/my/draws").json()[0]
    assert card["drawn"] is False and card["match_wishlist"] is None
    r = admin.get(f"/api/my/draws/{draw['id']}/match/image")
    assert r.status_code == 409 and r.json() == {"detail": "not_drawn_yet"}
    # Wishlists can be written before the draw.
    assert admin.put(f"/api/my/draws/{draw['id']}/wishlist", json={"wishlist": "Un libro"}).status_code == 204


def test_cannot_see_other_draws(admin: TestClient) -> None:
    draw, _ = _setup(admin)
    _login(admin, "admin", ADMIN_PASSWORD)
    outsider = admin.post("/api/admin/people", json={"name": "Zeno"}).json()
    _login(admin, "zeno", outsider["password"])
    assert admin.get("/api/my/draws").json() == []
    r = admin.get(f"/api/my/draws/{draw['id']}/match/image")
    assert r.status_code == 404 and r.json() == {"detail": "not_a_member"}


def test_admin_has_no_my_draws(admin: TestClient) -> None:
    assert admin.get("/api/my/draws").status_code == 401
