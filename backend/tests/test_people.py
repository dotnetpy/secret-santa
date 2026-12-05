from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.core.config import Settings
from backend.app.models import Draw, Membership, Person
from backend.app.services.auth import decrypt_password, verify_password
from backend.app.services.draw import run_draw
from backend.app.services.people import create_person, delete_person, reset_password

# --- Service ---


def _people(session: Session, settings: Settings, *names: str) -> list[Person]:
    return [create_person(session, n, None, "it", settings)[0] for n in names]


def _drawn(session: Session, name: str, people: list[Person]) -> Draw:
    draw = Draw(name=name, memberships=[Membership(person=p) for p in people])
    session.add(draw)
    session.flush()
    run_draw(session, draw)
    return draw


def test_create_person_generates_credentials(session: Session, settings: Settings) -> None:
    person, password = create_person(session, "Lúcia Maria", "393331234567", "pt", settings)
    assert person.username == "lucia"
    assert password.startswith("luci") and len(password) == 12
    assert verify_password(password, person.password_hash)
    assert decrypt_password(person.password_enc, settings) == password


def test_same_first_name_gets_suffix_and_different_password(session: Session, settings: Settings) -> None:
    a, pa = create_person(session, "Luca Rossi", None, "it", settings)
    b, pb = create_person(session, "Luca Bianchi", None, "it", settings)
    assert (a.username, b.username) == ("luca", "luca2")
    assert pa != pb


def test_reset_password_bumps_token_version(session: Session, settings: Settings) -> None:
    person, old = create_person(session, "Luca", None, "it", settings)
    person.login_sent_at = person.created_at
    new = reset_password(session, person, settings)
    assert new != old
    assert person.token_version == 1
    assert person.login_sent_at is None
    assert verify_password(new, person.password_hash)


def test_delete_person_redraws_draws_that_stay_big_enough(session: Session, settings: Settings) -> None:
    ana, bruno, carla, dino = _people(session, settings, "Ana", "Bruno", "Carla", "Dino")
    draw = _drawn(session, "Famiglia", [ana, bruno, carla, dino])
    delete_person(session, dino)
    session.commit()

    members = session.scalars(select(Membership).where(Membership.draw_id == draw.id)).all()
    assert {m.person_id for m in members} == {ana.id, bruno.id, carla.id}
    assert {m.receiver_id for m in members} == {ana.id, bruno.id, carla.id}
    assert draw.drawn_at is not None


def test_delete_person_resets_draw_that_gets_too_small(session: Session, settings: Settings) -> None:
    ana, bruno, carla, dino = _people(session, settings, "Ana", "Bruno", "Carla", "Dino")
    small = _drawn(session, "Piccolo", [ana, bruno, carla])
    big = _drawn(session, "Grande", [ana, bruno, carla, dino])
    delete_person(session, carla)
    session.commit()

    assert small.drawn_at is None
    assert all(m.receiver_id is None for m in small.memberships)
    assert big.drawn_at is not None
    assert {m.receiver_id for m in big.memberships} == {ana.id, bruno.id, dino.id}


# --- HTTP ---


def test_admin_people_crud(admin: TestClient) -> None:
    r = admin.post("/api/admin/people", json={"name": "  Luca Rossi ", "phone": "+39 333 123-4567", "lang": "it"})
    assert r.status_code == 201
    body = r.json()
    luca = body["person"]
    assert len(body["password"]) == 12
    assert luca["name"] == "Luca Rossi"
    assert luca["username"] == "luca"
    assert luca["phone"] == "393331234567"
    assert luca["draws"] == []

    r = admin.patch(f"/api/admin/people/{luca['id']}", json={"lang": "en", "phone": ""})
    assert r.status_code == 200
    assert r.json()["lang"] == "en"
    assert r.json()["phone"] is None
    assert r.json()["username"] == "luca"

    r = admin.post(f"/api/admin/people/{luca['id']}/password")
    assert r.status_code == 200
    assert r.json()["password"] != body["password"]

    listing = admin.get("/api/admin/people").json()
    assert [p["username"] for p in listing] == ["luca"]
    assert "password" not in listing[0]

    assert admin.delete(f"/api/admin/people/{luca['id']}").status_code == 204
    assert admin.get("/api/admin/people").json() == []
    assert admin.delete(f"/api/admin/people/{luca['id']}").json() == {"detail": "person_not_found"}


def test_reset_password_logs_person_out(admin: TestClient) -> None:
    created = admin.post("/api/admin/people", json={"name": "Ana"}).json()
    person_id, password = created["person"]["id"], created["password"]
    admin_cookie = admin.cookies["session"]
    admin.cookies.clear()

    person_cookie = admin.post("/api/auth/login", json={"username": "ana", "password": password}).cookies["session"]
    admin.cookies.clear()
    assert admin.get("/api/me", cookies={"session": person_cookie}).status_code == 200

    admin.post(f"/api/admin/people/{person_id}/password", cookies={"session": admin_cookie})
    assert admin.get("/api/me", cookies={"session": person_cookie}).status_code == 401


def test_invalid_input_is_rejected(admin: TestClient) -> None:
    assert admin.post("/api/admin/people", json={"name": "   "}).status_code == 422
    assert admin.post("/api/admin/people", json={"name": "Ana", "phone": "123"}).status_code == 422
    assert admin.post("/api/admin/people", json={"name": "Ana", "lang": "fr"}).status_code == 422


def test_admin_can_view_credentials(admin: TestClient) -> None:
    created = admin.post("/api/admin/people", json={"name": "Luca"}).json()
    pid = created["person"]["id"]
    assert admin.get(f"/api/admin/people/{pid}/credentials").json() == {
        "username": "luca",
        "password": created["password"],
    }
    new = admin.post(f"/api/admin/people/{pid}/password").json()["password"]
    assert admin.get(f"/api/admin/people/{pid}/credentials").json()["password"] == new


def test_people_cannot_view_credentials(admin: TestClient) -> None:
    created = admin.post("/api/admin/people", json={"name": "Ana"}).json()
    admin.cookies.clear()
    admin.post("/api/auth/login", json={"username": "ana", "password": created["password"]})
    r = admin.get(f"/api/admin/people/{created['person']['id']}/credentials")
    assert r.status_code == 403
