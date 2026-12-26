"""Aussehen: WhatsApp Web dunkel in den Farben vom Cockpit (dunkelgrau, Orange, Blau).
WhatsApp benennt seine CSS-Variablen oft um; darum rechnet das Skript jede Farbvariable nach ihrem WERT um:
dunkle Grautöne → Cockpit-Flächen, WhatsApp-Grün → Orange (hell) bzw. Dunkelblau (eigene Nachrichten). Kein Aufbau der Seite nötig."""
import json

GRUND, SEITE, KARTE, HOVER, RAND = "#1a1c22", "#1c1e24", "#252833", "#2c303b", "#383b47"
ORANGE, BLAU, EIGEN = "#f5a623", "#5aa0e6", "#25364f"

CSS = f"""
::-webkit-scrollbar-thumb {{ background-color: {RAND} !important; border-radius: 6px; }}
a[href^="http"], a[href^="http"] * {{ color: {BLAU} !important; }}
span[data-icon="unread-count"], [aria-label*="ungelesen" i] > span:last-child {{ background-color: {ORANGE} !important; color: {GRUND} !important; }}
"""

# Läuft vor dem Laden der Seite: Dunkel-Modus einschalten (WhatsApp liest ihn beim Start aus dem lokalen Speicher) und das CSS einhängen.
SKRIPT_VORHER = "try { localStorage.setItem('theme', '\"dark\"'); } catch (e) {}"
SKRIPT_STIL = """
(function() {
  const CSS = %(css)s, F = %(f)s;
  // liest #rgb, #rrggbb(aa), rgb(a)() und das nackte "r, g, b"; sonst null
  const lesen = (v) => {
    let m = v.match(/^#([0-9a-f]{3,8})$/i);
    if (m) {
      let h = m[1]; if (h.length < 6) h = [...h].map(c => c + c).join('');
      return {r: parseInt(h.slice(0,2),16), g: parseInt(h.slice(2,4),16), b: parseInt(h.slice(4,6),16), a: h.length === 8 ? parseInt(h.slice(6,8),16)/255 : 1, nackt: false};
    }
    m = v.match(/^(rgba?\\()?\\s*(\\d+)[, ]+(\\d+)[, ]+(\\d+)\\s*(?:[,\\/]\\s*([\\d.]+)(%%)?)?\\s*\\)?$/i);
    if (!m) return null;
    return {r: +m[2], g: +m[3], b: +m[4], a: m[5] === undefined ? 1 : (m[6] ? m[5]/100 : +m[5]), nackt: !m[1]};
  };
  const ziel = (c) => {
    const max = Math.max(c.r,c.g,c.b)/255, min = Math.min(c.r,c.g,c.b)/255, l = (max+min)/2, d = max-min;
    const s = d === 0 ? 0 : d/(1 - Math.abs(2*l - 1));
    let h = 0;
    if (d) { const r=c.r/255, g=c.g/255, b=c.b/255; h = max===r ? ((g-b)/d)%%6 : max===g ? (b-r)/d+2 : (r-g)/d+4; h = (h*60+360)%%360; }
    if (h >= 90 && h <= 185 && s > 0.3 && l > 0.08) return l > 0.34 ? F.orange : F.eigen;
    if (s < 0.25 && l >= 0.04 && l < 0.30) return l < 0.095 ? F.grund : l < 0.115 ? F.seite : l < 0.17 ? F.karte : l < 0.23 ? F.hover : F.rand;
    return null;
  };
  // Namen der Variablen: aus computedStyleMap (auch bei Stilen von fremden Servern) und aus den lesbaren Stylesheets.
  // getComputedStyle zählt sie in der Qt-Engine (Chrome 140) nicht auf.
  const namen = (el) => {
    const n = new Set();
    try { for (const [k] of el.computedStyleMap()) if (k.startsWith('--')) n.add(k); } catch (e) {}
    const lauf = (regeln) => { for (const r of regeln) {
      if (r.style) for (let i = 0; i < r.style.length; i++) if (r.style[i].startsWith('--')) n.add(r.style[i]);
      if (r.cssRules) lauf(r.cssRules); } };
    for (const bogen of document.styleSheets) { try { if (bogen.ownerNode !== stil) lauf(bogen.cssRules); } catch (e) {} }
    return n;
  };
  let stil = null, zuletzt = null;
  const rechnen = () => {
    if (!document.head || !document.body) return;
    if (!stil || !stil.isConnected) { stil = document.createElement('style'); stil.id = 'vd-stil'; document.head.appendChild(stil); zuletzt = null; }
    stil.disabled = true;                      // Originalwerte lesen, nicht die eigenen
    const neu = {};
    for (const el of [document.documentElement, document.body]) {
      const cs = getComputedStyle(el);
      for (const name of namen(el)) {
        const c = lesen(cs.getPropertyValue(name).trim()); if (!c) continue;
        const z = ziel(c); if (!z) continue;
        const t = lesen(z), rgb = t.r + ', ' + t.g + ', ' + t.b;
        neu[name] = c.nackt ? rgb : c.a < 1 ? 'rgba(' + rgb + ', ' + c.a + ')' : z;
      }
    }
    const regel = Object.entries(neu).map(([n, w]) => n + ':' + w + ' !important;').join('');
    const text = 'html, body, .dark, .wa-web-dark {' + regel + '}' + CSS;
    if (text !== zuletzt) { stil.textContent = text; zuletzt = text; }
    stil.disabled = false;
  };
  let warten = 0;
  const bald = () => { if (!warten) warten = setTimeout(() => { warten = 0; rechnen(); }, 300); };
  const los = () => {
    rechnen();
    new MutationObserver((m) => { if (m.some(x => x.target !== stil)) bald(); })
      .observe(document.documentElement, {attributes: true, attributeFilter: ['class'], childList: true});
    new MutationObserver((m) => { if (m.some(x => [...x.addedNodes].some(n => n !== stil))) bald(); }).observe(document.head, {childList: true});
    for (const ms of [1500, 4000, 10000, 20000]) setTimeout(rechnen, ms);   // Stile werden nachgeladen
    setInterval(rechnen, 60000);
  };
  document.body ? los() : document.addEventListener('DOMContentLoaded', los);
})();
""" % {"css": json.dumps(CSS), "f": json.dumps({"grund": GRUND, "seite": SEITE, "karte": KARTE, "hover": HOVER, "rand": RAND, "orange": ORANGE, "eigen": EIGEN})}

# Chat öffnen: die Adresse, die WhatsApp Web selbst dafür vorsieht (Anmeldung und Verlauf bleiben, sie liegen im Profil)
def chat_adresse(nummer: str, text: str = "") -> str:
    from urllib.parse import quote
    return f"https://web.whatsapp.com/send?phone={nummer}" + (f"&text={quote(text)}" if text else "")


NEUER_CHAT_JS = """document.dispatchEvent(new KeyboardEvent('keydown', {key: 'n', code: 'KeyN', ctrlKey: true, altKey: true, bubbles: true, cancelable: true}));"""
