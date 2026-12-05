"""WhatsApp messages, written server-side in the person's language.

The admin sends them through free `https://api.whatsapp.com/send?phone=<phone>&text=<message>`
links: WhatsApp opens with the text ready and the admin presses send.

Why not the shorter `wa.me/<phone>?text=` link: its redirect to api.whatsapp.com replaces every
emoji outside the Basic Multilingual Plane (🎅, 🤫, 🎁…) with U+FFFD, so they arrive as "�".
"""

from urllib.parse import urlencode

LOGIN_MESSAGE: dict[str, str] = {
    "it": (
        "Ciao {first}! 🎅 Ti diamo il benvenuto all'Amico Segreto! Entra qui: {link}\n"
        "Utente: {username}\n"
        "Password: {password}\n"
        "Scopri a chi devi fare il regalo… e acqua in bocca! 🤫🎁"
    ),
    "pt": (
        "Oi, {first}! 🎅 Boas-vindas ao Amico Segreto, o nosso amigo secreto! Entra aqui: {link}\n"
        "Usuário: {username}\n"
        "Senha: {password}\n"
        "Descubra quem você tirou… e bico calado! 🤫🎁"
    ),
    "en": (
        "Hi {first}! 🎅 Welcome to Amico Segreto, our Secret Santa! Log in here: {link}\n"
        "Username: {username}\n"
        "Password: {password}\n"
        "Find out who you're buying for… and keep it secret! 🤫🎁"
    ),
}

# Sent from a draw's page. It always carries the login too, so nobody has to dig up an older message.
NEW_DRAW_MESSAGE: dict[str, str] = {
    "it": (
        "Nuovo sorteggio: {emoji} {draw}! Entra qui: {link}\n"
        "Utente: {username}\n"
        "Password: {password}\n"
        "Scopri a chi devi fare il regalo… e acqua in bocca! 🤫🎁"
    ),
    "pt": (
        "Novo sorteio: {emoji} {draw}! Entra aqui: {link}\n"
        "Usuário: {username}\n"
        "Senha: {password}\n"
        "Descubra quem você tirou… e bico calado! 🤫🎁"
    ),
    "en": (
        "New draw: {emoji} {draw}! Log in here: {link}\n"
        "Username: {username}\n"
        "Password: {password}\n"
        "Find out who you're buying for… and keep it secret! 🤫🎁"
    ),
}


def first_name(name: str) -> str:
    parts = name.split()
    return parts[0] if parts else name


def login_message(name: str, username: str, password: str, lang: str, link: str) -> str:
    template = LOGIN_MESSAGE.get(lang, LOGIN_MESSAGE["it"])
    return template.format(first=first_name(name), link=link, username=username, password=password)


def new_draw_message(draw_name: str, emoji: str, username: str, password: str, lang: str, link: str) -> str:
    template = NEW_DRAW_MESSAGE.get(lang, NEW_DRAW_MESSAGE["it"])
    return template.format(emoji=emoji, draw=draw_name, link=link, username=username, password=password)


def whatsapp_url(phone: str | None, text: str) -> str | None:
    """A WhatsApp click-to-chat link with the text prefilled, or None when the person has no phone."""
    if not phone:
        return None
    return "https://api.whatsapp.com/send?" + urlencode({"phone": phone, "text": text})
