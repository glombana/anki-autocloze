#!/usr/bin/env python3
"""A tiny in-memory stand-in for AnkiConnect, for testing without Anki: mock_ankiconnect.py [port]"""
import json, sys, re
from http.server import BaseHTTPRequestHandler, HTTPServer

NOTES, DECKS, MEDIA, NEXT = {}, {"Default"}, {}, [1700000000000]
MODELS = {"Cloze": ["Text", "Back Extra"], "Basic": ["Front", "Back"]}


def norm(s): return re.sub(r"<[^>]+>", "", s).strip()


def do(action, p):
    if action == "version": return 6
    if action == "deckNames": return sorted(DECKS)
    if action == "modelNames": return sorted(MODELS)
    if action == "modelFieldNames": return MODELS[p["modelName"]]
    if action == "createDeck": DECKS.add(p["deck"]); return 1
    if action == "deleteDecks":
        for d in p["decks"]:
            DECKS.discard(d)
            for k in [k for k, n in NOTES.items() if n["deck"] == d]: del NOTES[k]
        return None
    if action == "canAddNotes":
        out = []
        for n in p["notes"]:
            first = list(n["fields"].values())[0]
            dup = any(norm(list(x["fields"].values())[0]) == norm(first) for x in NOTES.values())
            out.append(bool(norm(first)) and not (dup and not n.get("options", {}).get("allowDuplicate")))
        return out
    if action == "addNote":
        n = p["note"]
        if n["deckName"] not in DECKS: raise ValueError("deck was not found: " + n["deckName"])
        if not do("canAddNotes", {"notes": [n]})[0]: raise ValueError("cannot create note because it is a duplicate")
        NEXT[0] += 1
        NOTES[NEXT[0]] = {"deck": n["deckName"], "model": n["modelName"], "fields": dict(n["fields"]), "tags": n.get("tags", [])}
        return NEXT[0]
    if action in ("findNotes", "findCards"):
        m = re.search(r'deck:"?([^"]+)"?', p["query"])
        return [k for k, n in NOTES.items() if not m or n["deck"].startswith(m.group(1))]
    if action == "notesInfo":
        return [{"noteId": i, "modelName": NOTES[i]["model"], "tags": NOTES[i]["tags"],
                 "fields": {k: {"value": v, "order": j} for j, (k, v) in enumerate(NOTES[i]["fields"].items())}} if i in NOTES else {} for i in p["notes"]]
    if action == "cardsInfo": return [{"note": i, "deckName": NOTES[i]["deck"]} for i in p["cards"] if i in NOTES]
    if action == "updateNoteFields":
        n = p["note"]; NOTES[n["id"]]["fields"].update(n["fields"]); return None
    if action == "deleteNotes":
        for i in p["notes"]: NOTES.pop(i, None)
        return None
    if action == "storeMediaFile": MEDIA[p["filename"]] = p["data"]; return p["filename"]
    if action == "retrieveMediaFile": return MEDIA.get(p["filename"], False)
    if action == "deleteMediaFile": MEDIA.pop(p["filename"], None); return None
    if action == "multi":
        out = []
        for a in p["actions"]:
            try: out.append(do(a["action"], a.get("params", {})))
            except Exception as e: out.append({"result": None, "error": str(e)})
        return out
    raise ValueError("unsupported action")


class H(BaseHTTPRequestHandler):
    def do_POST(self):
        b = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        try: r = {"result": do(b["action"], b.get("params", {})), "error": None}
        except Exception as e: r = {"result": None, "error": str(e)}
        d = json.dumps(r).encode()
        self.send_response(200); self.send_header("Content-Length", str(len(d))); self.end_headers(); self.wfile.write(d)
    def log_message(self, *a): pass


HTTPServer(("127.0.0.1", int(sys.argv[1]) if len(sys.argv) > 1 else 8765), H).serve_forever()
