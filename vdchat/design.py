"""Aussehen: WhatsApp Web dunkel, in Blau und Orange der Visual-Death-Familie. Alles per CSS-Variablen, damit nichts vom Aufbau der Seite abhängt."""
import json

BLAU, ORANGE, DUNKEL, FLAECHE = "#2f7df6", "#ff9a2e", "#14161c", "#1b1e26"

CSS = f"""
:root, body, .dark, .wa-web-dark {{
  --accent: {BLAU}; --primary: {BLAU}; --teal: {BLAU}; --teal-lighter: {BLAU};
  --unread-marker-background: {ORANGE}; --unread-count: {ORANGE}; --butterbar-unread-background: {ORANGE};
  --outgoing-background: #1d3d73; --outgoing-background-deeper: #19346a;
  --WDS-content-action-emphasized: {BLAU}; --WDS-surface-highlight: {BLAU};
  --app-background: {DUNKEL}; --app-background-deeper: {DUNKEL};
  --panel-background: {FLAECHE}; --panel-header-background: {FLAECHE};
  --conversation-panel-background: {DUNKEL}; --startup-background: {DUNKEL};
}}
span[data-icon="unread-count"], [aria-label*="ungelesen" i] > span:last-child {{ background-color: {ORANGE} !important; color: #14161c !important; }}
::-webkit-scrollbar-thumb {{ background-color: #2f3340 !important; border-radius: 6px; }}
"""

# Läuft vor dem Laden der Seite: Dunkel-Modus einschalten (WhatsApp liest ihn beim Start aus dem lokalen Speicher) und das CSS einhängen.
SKRIPT_VORHER = "try { localStorage.setItem('theme', '\"dark\"'); } catch (e) {}"
SKRIPT_STIL = f"""
(function() {{
  const einhaengen = () => {{
    if (document.getElementById('vd-stil') || !document.head) return;
    const s = document.createElement('style'); s.id = 'vd-stil'; s.textContent = {json.dumps(CSS)};
    document.head.appendChild(s);
  }};
  einhaengen(); document.addEventListener('DOMContentLoaded', einhaengen);
}})();
"""

# Chat öffnen: die Adresse, die WhatsApp Web selbst dafür vorsieht (Anmeldung und Verlauf bleiben, sie liegen im Profil)
def chat_adresse(nummer: str, text: str = "") -> str:
    from urllib.parse import quote
    return f"https://web.whatsapp.com/send?phone={nummer}" + (f"&text={quote(text)}" if text else "")


NEUER_CHAT_JS = """document.dispatchEvent(new KeyboardEvent('keydown', {key: 'n', code: 'KeyN', ctrlKey: true, altKey: true, bubbles: true, cancelable: true}));"""
