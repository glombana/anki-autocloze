#!/usr/bin/env python3
"""Shared AnkiConnect client and settings for AutoCloze Flashcards.

Settings come from environment variables, then from an optional autocloze.json
in the working directory, then from the defaults below:

  ANKICONNECT_URL        http://127.0.0.1:8765
  ANKICONNECT_KEY        (empty; set it if AnkiConnect has an apiKey configured)
  AUTOCLOZE_MODEL        Cloze
  AUTOCLOZE_TEXT_FIELD   (detected: the note type's first field, usually Text)
  AUTOCLOZE_EXTRA_FIELD  (detected: "Extra" or "Back Extra", else the second field)
  AUTOCLOZE_HOME         ~/.anki-autocloze   (backups and logs)
"""
import json, os, re, html, time, urllib.request

DEFAULTS = {
    "ANKICONNECT_URL": "http://127.0.0.1:8765",
    "ANKICONNECT_KEY": "",
    "AUTOCLOZE_MODEL": "Cloze",
    "AUTOCLOZE_TEXT_FIELD": "",
    "AUTOCLOZE_EXTRA_FIELD": "",
    "AUTOCLOZE_HOME": os.path.join(os.path.expanduser("~"), ".anki-autocloze"),
}


def setting(name):
    if os.environ.get(name):
        return os.environ[name]
    try:
        with open("autocloze.json") as f:
            v = json.load(f).get(name)
        if v:
            return v
    except (OSError, ValueError):
        pass
    return DEFAULTS[name]


def model(): return setting("AUTOCLOZE_MODEL")


_fields = {}


def _detect():
    """Field names differ between Anki versions and languages, so read them from the note type."""
    if not _fields:
        try:
            names = ac("modelFieldNames", modelName=model())
            _fields["text"] = names[0]
            _fields["extra"] = next((n for n in names if n in ("Extra", "Back Extra")), names[1] if len(names) > 1 else names[0])
        except (RuntimeError, IndexError):
            _fields["text"], _fields["extra"] = "Text", "Back Extra"
    return _fields


def text_field(): return setting("AUTOCLOZE_TEXT_FIELD") or _detect()["text"]
def extra_field(): return setting("AUTOCLOZE_EXTRA_FIELD") or _detect()["extra"]


def ac(action, **params):
    """One AnkiConnect call. Raises RuntimeError on an AnkiConnect error."""
    body = {"action": action, "version": 6, "params": params}
    key = setting("ANKICONNECT_KEY")
    if key:
        body["key"] = key
    req = urllib.request.Request(setting("ANKICONNECT_URL"), json.dumps(body).encode(),
                                 {"Content-Type": "application/json"})
    try:
        r = json.load(urllib.request.urlopen(req, timeout=120))
    except OSError as e:
        raise RuntimeError(
            f"Cannot reach AnkiConnect at {setting('ANKICONNECT_URL')} ({e}). "
            "Open Anki on this computer and install the AnkiConnect add-on (code 2055492159).") from e
    if r.get("error"):
        raise RuntimeError(f"{action}: {r['error']}")
    return r["result"]


def notes_info(ids, chunk=200):
    """{noteId: {"model", "tags", "fields": {name: value}}} for the given ids."""
    out = {}
    for i in range(0, len(ids), chunk):
        for n in ac("notesInfo", notes=ids[i:i + chunk]):
            if not n:
                continue
            out[n["noteId"]] = {"model": n["modelName"], "tags": n["tags"],
                                "fields": {k: v["value"] for k, v in n["fields"].items()}}
    return out


def update_fields(pairs, chunk=50):
    """pairs: [(noteId, {field: value})]. Returns [(noteId, error)] for failures."""
    bad = []
    for i in range(0, len(pairs), chunk):
        part = pairs[i:i + chunk]
        acts = [{"action": "updateNoteFields", "params": {"note": {"id": nid, "fields": f}}} for nid, f in part]
        for (nid, _), r in zip(part, ac("multi", actions=acts)):
            if isinstance(r, dict) and r.get("error"):
                bad.append((nid, r["error"]))
    return bad


def backup_path(label):
    d = os.path.join(setting("AUTOCLOZE_HOME"), "backups")
    os.makedirs(d, exist_ok=True)
    return os.path.join(d, f"{label}_{time.strftime('%Y-%m-%d_%H%M%S')}.json")


def plain(t):
    """Card HTML -> the sentence a reader sees with every cloze revealed."""
    t = re.sub(r"\{\{c\d+::(.*?)(::[^}]*)?\}\}", r"\1", t, flags=re.S)
    t = re.sub(r"<br\s*/?>", " / ", t)
    t = re.sub(r"<[^>]+>", "", t)
    return html.unescape(t).replace("\xa0", " ").strip()


def cloze_answers(t):
    return [plain(a) for a in re.findall(r"\{\{c\d+::(.*?)(?:::[^}]*)?\}\}", t, flags=re.S)]


def images(field_html):
    return re.findall(r'<img[^>]*src="([^"]+)"', field_html or "")
