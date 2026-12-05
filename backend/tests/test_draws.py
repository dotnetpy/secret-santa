import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from backend.app.core.config import Settings
from backend.app.models import Draw, Person
from backend.app.services.draw import (
    DrawError,
    add_members,
    delete_draw,
    redraw_or_reset,
    remove_member,
    run_draw,
)
from backend.app.services.people import create_person


def _people(session: Session, settings: Settings, *names: str) -> list[Person]:
    return [create_person(session, n, None, "it", settings)[0] for n in names]


def _draw(session: Session, name: str = "Famiglia") -> Draw:
    draw = Draw(name=name)
    session.add(draw)
    session.flush()
    return draw


def _assert_single_cycle(draw: Draw) -> None:
    givers = {m.person_id for m in draw.memberships}
    nxt = {m.person_id: m.receiver_id for m in draw.memberships}
    assert set(nxt.values()) == givers
    seen, cur = set(), next(iter(givers))
    while cur not in seen:
        seen.add(cur)
        cur = nxt[cur]
    assert seen == givers


# --- Service ---


def test_run_needs_three_members(session: Session, settings: Settings) -> None:
    draw = _draw(session)
    add_members(session, draw, _people(session, settings, "Ana", "Bruno"))
    with pytest.raises(DrawError, match="draw_too_small"):
        run_draw(session, draw)
    assert draw.drawn_at is None


def test_adding_to_a_drawn_draw_reruns_it(session: Session, settings: Settings) -> None:
    draw = _draw(session)
    add_members(session, draw, _people(session, settings, "Ana", "Bruno", "Carla"))
    run_draw(session, draw)
    first_run = draw.drawn_at
    add_members(session, draw, _people(session, settings, "Dino"))
    assert len(draw.memberships) == 4
    assert draw.drawn_at is not None and first_run is not None and draw.drawn_at >= first_run
    _assert_single_cycle(draw)


def test_adding_someone_twice_is_ignored(session: Session, settings: Settings) -> None:
    draw = _draw(session)
    ana, bruno = _people(session, settings, "Ana", "Bruno")
    add_members(session, draw, [ana, bruno])
    add_members(session, draw, [ana])
    assert len(draw.memberships) == 2


def test_too_many_members(session: Session, settings: Settings) -> None:
    draw = _draw(session)
    people = [Person(name=f"P{i}", username=f"p{i}", password_hash="x", password_enc="x") for i in range(51)]
    session.add_all(people)
    with pytest.raises(DrawError, match="draw_too_big"):
        add_members(session, draw, people)


def test_remove_member_reruns_or_resets(session: Session, settings: Settings) -> None:
    draw = _draw(session)
    ana, bruno, carla, dino = _people(session, settings, "Ana", "Bruno", "Carla", "Dino")
    add_members(session, draw, [ana, bruno, carla, dino])
    run_draw(session, draw)

    remove_member(session, draw, dino.id)
    assert draw.drawn_at is not None
    _assert_single_cycle(draw)

    remove_member(session, draw, carla.id)
    assert draw.drawn_at is None
    assert all(m.receiver_id is None for m in draw.memberships)

    with pytest.raises(DrawError, match="not_a_member"):
        remove_member(session, draw, carla.id)


def test_rerun_resets_seen_and_keeps_wishlists(session: Session, settings: Settings) -> None:
    draw = _draw(session)
    add_members(session, draw, _people(session, settings, "Ana", "Bruno", "Carla"))
    run_draw(session, draw)
    m = draw.memberships[0]
    m.revealed_at = draw.drawn_at
    m.wishlist = "Un libro"
    run_draw(session, draw)
    assert m.revealed_at is None
    assert m.wishlist == "Un libro"


def test_redraw_or_reset_on_draft_stays_draft(session: Session, settings: Settings) -> None:
    draw = _draw(session)
    add_members(session, draw, _people(session, settings, "Ana", "Bruno"))
    redraw_or_reset(session, draw)
    assert draw.drawn_at is None


def test_delete_drawn_draw_keeps_people(session: Session, settings: Settings) -> None:
    draw = _draw(session)
    people = _people(session, settings, "Ana", "Bruno", "Carla")
    add_members(session, draw, people)
    run_draw(session, draw)
    delete_draw(session, draw)
    session.commit()
    assert session.get(Draw, draw.id) is None
    assert all(session.get(Person, p.id) is not None for p in people)
    assert all(p.memberships == [] for p in people)


# --- HTTP ---


def _create_people(admin: TestClient, *names: str) -> list[str]:
    return [admin.post("/api/admin/people", json={"name": n}).json()["person"]["id"] for n in names]


def test_draw_lifecycle(admin: TestClient) -> None:
    ids = _create_people(admin, "Ana", "Bruno", "Carla", "Dino")

    r = admin.post(
        "/api/admin/draws",
        json={
            "name": " Famiglia Souza ",
            "emoji": "🏠",
            "color": "#1A7F37",
            "budget": " €30 ",
            "exchange_date": "2026-12-24",
        },
    )
    assert r.status_code == 201
    draw = r.json()
    assert (draw["name"], draw["color"], draw["budget"]) == ("Famiglia Souza", "#1a7f37", "€30")
    assert draw["drawn_at"] is None and draw["members"] == []
    url = f"/api/admin/draws/{draw['id']}"

    assert admin.post(f"{url}/members", json={"person_ids": ids[:2]}).status_code == 200
    r = admin.post(f"{url}/run")
    assert r.status_code == 409
    assert r.json() == {"detail": "draw_too_small"}

    detail = admin.post(f"{url}/members", json={"person_ids": ids[2:]}).json()
    assert detail["member_count"] == 4
    assert [m["name"] for m in detail["members"]] == ["Ana", "Bruno", "Carla", "Dino"]

    detail = admin.post(f"{url}/run").json()
    assert detail["drawn_at"] is not None
    # The admin never sees pairs.
    assert all(set(m) == {"person_id", "name", "username", "seen", "notified_at"} for m in detail["members"])
    assert "receiver" not in str(detail)

    detail = admin.delete(f"{url}/members/{ids[0]}").json()
    assert detail["member_count"] == 3 and detail["drawn_at"] is not None
    detail = admin.delete(f"{url}/members/{ids[1]}").json()
    assert detail["member_count"] == 2 and detail["drawn_at"] is None

    people = admin.get("/api/admin/people").json()
    carla = next(p for p in people if p["name"] == "Carla")
    assert carla["draws"] == [{"id": draw["id"], "name": "Famiglia Souza", "emoji": "🏠"}]

    listing = admin.get("/api/admin/draws").json()
    assert [(d["name"], d["member_count"]) for d in listing] == [("Famiglia Souza", 2)]

    assert admin.delete(url).status_code == 204
    assert admin.get(url).json() == {"detail": "draw_not_found"}
    assert len(admin.get("/api/admin/people").json()) == 4


def test_update_draw(admin: TestClient) -> None:
    draw = admin.post("/api/admin/draws", json={"name": "Lavoro", "budget": "€20"}).json()
    url = f"/api/admin/draws/{draw['id']}"
    r = admin.patch(url, json={"emoji": "💼", "budget": None, "name": None})
    assert r.status_code == 200
    assert (r.json()["name"], r.json()["emoji"], r.json()["budget"]) == ("Lavoro", "💼", None)


def test_draw_names_are_unique_ignoring_case(admin: TestClient) -> None:
    admin.post("/api/admin/draws", json={"name": "Famiglia"})
    other = admin.post("/api/admin/draws", json={"name": "Lavoro"}).json()
    r = admin.post("/api/admin/draws", json={"name": "famiglia"})
    assert r.status_code == 409
    assert r.json() == {"detail": "draw_name_taken"}
    r = admin.patch(f"/api/admin/draws/{other['id']}", json={"name": "FAMIGLIA"})
    assert r.json() == {"detail": "draw_name_taken"}


def test_invalid_draw_input(admin: TestClient) -> None:
    assert admin.post("/api/admin/draws", json={"name": ""}).status_code == 422
    assert admin.post("/api/admin/draws", json={"name": "X", "color": "red"}).status_code == 422
    draw = admin.post("/api/admin/draws", json={"name": "X"}).json()
    r = admin.post(f"/api/admin/draws/{draw['id']}/members", json={"person_ids": [draw["id"]]})
    assert r.json() == {"detail": "person_not_found"}


def test_deleting_a_person_reruns_their_draw(admin: TestClient) -> None:
    ids = _create_people(admin, "Ana", "Bruno", "Carla", "Dino")
    draw = admin.post("/api/admin/draws", json={"name": "Famiglia"}).json()
    url = f"/api/admin/draws/{draw['id']}"
    admin.post(f"{url}/members", json={"person_ids": ids})
    admin.post(f"{url}/run")
    admin.delete(f"/api/admin/people/{ids[3]}")
    detail = admin.get(url).json()
    assert detail["member_count"] == 3 and detail["drawn_at"] is not None


def test_draws_are_admin_only(client: TestClient) -> None:
    assert client.get("/api/admin/draws").status_code == 401
