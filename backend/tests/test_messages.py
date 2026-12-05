from urllib.parse import parse_qs, urlparse

from fastapi.testclient import TestClient

from backend.app.services.messages import login_message, new_draw_message, whatsapp_url


def test_login_message_in_each_language() -> None:
    it = login_message("Luca Rossi", "luca", "lucanevepino", "it", "https://example.app")
    assert it.startswith("Ciao Luca! 🎅")
    assert "Utente: luca\nPassword: lucanevepino" in it
    assert "https://example.app" in it
    assert login_message("Ana", "ana", "p", "pt", "x").startswith("Oi, Ana!")
    assert login_message("Ana", "ana", "p", "en", "x").startswith("Hi Ana!")


def test_new_draw_message_includes_login() -> None:
    text = new_draw_message("Famiglia Souza", "🏠", "ana", "ananeveluce", "pt", "https://example.app")
    assert text == (
        "Novo sorteio: 🏠 Famiglia Souza! Entra aqui: https://example.app\n"
        "Usuário: ana\n"
        "Senha: ananeveluce\n"
        "Descubra quem você tirou… e bico calado! 🤫🎁"
    )
    for lang in ("it", "en"):
        assert "ananeveluce" in new_draw_message("F", "🏠", "ana", "ananeveluce", lang, "x")


def test_whatsapp_url_encodes_text_and_emoji() -> None:
    url = whatsapp_url("393331234567", "Ciao! 🎅\nUtente: luca & co")
    assert url is not None
    parsed = urlparse(url)
    # Not wa.me: its redirect turns emoji like 🎅 into "�".
    assert (parsed.netloc, parsed.path) == ("api.whatsapp.com", "/send")
    query = parse_qs(parsed.query)
    assert query["phone"] == ["393331234567"]
    assert query["text"] == ["Ciao! 🎅\nUtente: luca & co"]
    assert "%F0%9F%8E%85" in url  # the emoji is sent as its UTF-8 bytes
    assert whatsapp_url(None, "x") is None


def test_login_message_endpoint_and_sent_flag(admin: TestClient) -> None:
    created = admin.post("/api/admin/people", json={"name": "Luca", "phone": "+39 333 1234567", "lang": "it"}).json()
    pid, password = created["person"]["id"], created["password"]

    msg = admin.get(f"/api/admin/people/{pid}/login-message").json()
    assert f"Password: {password}" in msg["text"]
    assert msg["whatsapp_url"].startswith("https://api.whatsapp.com/send?phone=393331234567&text=")

    assert admin.post(f"/api/admin/people/{pid}/login-sent").json()["login_sent_at"] is not None
    assert admin.delete(f"/api/admin/people/{pid}/login-sent").json()["login_sent_at"] is None

    # A password reset changes the message.
    new_password = admin.post(f"/api/admin/people/{pid}/password").json()["password"]
    assert f"Password: {new_password}" in admin.get(f"/api/admin/people/{pid}/login-message").json()["text"]


def test_person_without_phone_gets_no_link(admin: TestClient) -> None:
    pid = admin.post("/api/admin/people", json={"name": "Ana"}).json()["person"]["id"]
    assert admin.get(f"/api/admin/people/{pid}/login-message").json()["whatsapp_url"] is None


def test_draw_messages_and_notified_flag(admin: TestClient) -> None:
    created = [
        admin.post("/api/admin/people", json={"name": n, "lang": lang, "phone": "5511999990000"}).json()
        for n, lang in (("Ana", "pt"), ("Bruno", "en"), ("Carla", "it"))
    ]
    people = [c["person"] for c in created]
    draw = admin.post("/api/admin/draws", json={"name": "Famiglia", "emoji": "🏠"}).json()
    url = f"/api/admin/draws/{draw['id']}"
    admin.post(f"{url}/members", json={"person_ids": [p["id"] for p in people]})

    msgs = admin.get(f"{url}/messages").json()
    assert [m["name"] for m in msgs] == ["Ana", "Bruno", "Carla"]
    assert msgs[0]["text"].startswith("Novo sorteio: 🏠 Famiglia!")
    assert msgs[1]["text"].startswith("New draw: 🏠 Famiglia!")
    assert msgs[2]["text"].startswith("Nuovo sorteggio: 🏠 Famiglia!")
    assert all(m["notified_at"] is None and m["whatsapp_url"] for m in msgs)
    for m, c in zip(msgs, created, strict=True):
        assert c["person"]["username"] in m["text"]
        assert c["password"] in m["text"]

    detail = admin.post(f"{url}/members/{people[0]['id']}/notified").json()
    assert next(m for m in detail["members"] if m["name"] == "Ana")["notified_at"] is not None
    detail = admin.delete(f"{url}/members/{people[0]['id']}/notified").json()
    assert next(m for m in detail["members"] if m["name"] == "Ana")["notified_at"] is None

    outsider = admin.post("/api/admin/people", json={"name": "Zeno"}).json()["person"]["id"]
    assert admin.post(f"{url}/members/{outsider}/notified").json() == {"detail": "not_a_member"}
