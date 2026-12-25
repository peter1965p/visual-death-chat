"""Aufrufe von außen: whatsapp://send?phone=…, https://wa.me/…, --chat NUMMER [--text …].

Nur Ziffern (6 bis 15) werden als Nummer angenommen; alles andere wird verworfen. So kann kein Aufruf eine beliebige Adresse im Chat-Fenster laden."""
import re
from urllib.parse import parse_qs, unquote, urlparse

NUMMER = re.compile(r"\d{6,15}")


def nummer_bereinigen(roh: str) -> str:
    """„+49 170 1234567“, „0049…“ → Ziffern; „“ wenn das keine Telefonnummer ist."""
    ziffern = re.sub(r"[\s\-().+/]", "", roh or "")
    if ziffern.startswith("00"):
        ziffern = ziffern[2:]
    return ziffern if NUMMER.fullmatch(ziffern) else ""


def aus_adresse(adresse: str) -> dict | None:
    """{"nummer": …, "text": …} oder None. Versteht whatsapp://send?phone=, https://wa.me/<nummer>?text=, https://api.whatsapp.com/send?phone=."""
    u = urlparse((adresse or "").strip())
    abfrage = parse_qs(u.query)
    nummer, text = "", (abfrage.get("text") or [""])[0]
    if u.scheme == "whatsapp":
        nummer = nummer_bereinigen((abfrage.get("phone") or [""])[0])
    elif u.scheme in ("http", "https") and u.hostname == "wa.me":
        nummer = nummer_bereinigen(unquote(u.path.strip("/")))
    elif u.scheme in ("http", "https") and u.hostname in ("api.whatsapp.com", "web.whatsapp.com") and u.path.rstrip("/") == "/send":
        nummer = nummer_bereinigen((abfrage.get("phone") or [""])[0])
    elif u.scheme == "tel":
        nummer = nummer_bereinigen(unquote(u.path))
    return {"nummer": nummer, "text": text[:2000]} if nummer else None


def aus_argumenten(argumente: list[str]) -> dict | None:
    """Kommandozeile: --chat NUMMER [--text TEXT], oder eine Adresse als einziges Argument."""
    if "--chat" in argumente:
        i = argumente.index("--chat")
        nummer = nummer_bereinigen(argumente[i + 1]) if i + 1 < len(argumente) else ""
        text = argumente[argumente.index("--text") + 1][:2000] if "--text" in argumente and argumente.index("--text") + 1 < len(argumente) else ""
        return {"nummer": nummer, "text": text} if nummer else None
    for a in argumente:
        if "://" in a or a.startswith("tel:"):
            return aus_adresse(a)
    return None
