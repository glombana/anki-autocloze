#!/usr/bin/env python3
"""AutoCloze Flashcards MCP server: a small, dependency-free stdio bridge to the AnkiConnect add-on.

Every tool that changes notes backs up the fields it touches first and reports the backup
path; restore_backup undoes it. Nothing here deletes decks or cards.
"""
import sys, os, json, base64

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
import ankiconnect as A  # noqa: E402

def _plugin_version():
    """Read the version from the plugin manifest so the server never drifts from it."""
    try:
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".claude-plugin", "plugin.json")
        with open(path) as f:
            return json.load(f)["version"]
    except Exception:
        return "0.1.8"


VERSION = _plugin_version()


def t_status(_):
    v = A.ac("version")
    return {"ankiconnect_version": v, "url": A.setting("ANKICONNECT_URL"), "note_type": A.model(),
            "text_field": A.text_field(), "extra_field": A.extra_field(),
            "note_type_exists": A.model() in A.ac("modelNames")}


def t_decks(_):
    return sorted(A.ac("deckNames"))


def t_models(_):
    return {m: A.ac("modelFieldNames", modelName=m) for m in A.ac("modelNames")}


def t_find(a):
    ids = A.ac("findNotes", query=a["query"])
    lim = int(a.get("limit", 50)); off = int(a.get("offset", 0))
    info = A.notes_info(ids[off:off + lim])
    return {"total": len(ids), "notes": [dict(noteId=i, **info[i]) for i in ids[off:off + lim] if i in info]}


def t_add(a):
    notes = [{"deckName": c["deck"], "modelName": a.get("note_type") or A.model(),
              "fields": {A.text_field(): c["text"], A.extra_field(): c.get("extra", "") or ""},
              "tags": c.get("tags", []), "options": {"allowDuplicate": False}} for c in a["cards"]]
    have = set(A.ac("deckNames"))
    missing = sorted({n["deckName"] for n in notes} - have)
    dry = bool(a.get("dry_run", False))
    if not dry:
        for d in missing:
            A.ac("createDeck", deck=d)
    probe = notes if not dry else [dict(n, deckName="Default" if n["deckName"] in missing else n["deckName"]) for n in notes]
    can = A.ac("canAddNotes", notes=probe)
    res = {"addable": sum(can), "of": len(notes), "new_decks": missing,
           "blocked": [n["fields"][A.text_field()][:120] for n, ok in zip(notes, can) if not ok]}
    if dry:
        return dict(res, dry_run=True)
    added = [A.ac("addNote", note=n) for n, ok in zip(notes, can) if ok]
    path = A.backup_path("added_notes")
    json.dump({"added": added}, open(path, "w"))
    return dict(res, added_note_ids=added, undo_file=path)


def t_update(a):
    ups = a["updates"]
    info = A.notes_info(sorted({int(u["noteId"]) for u in ups}))
    todo, skipped = [], []
    for u in ups:
        nid = int(u["noteId"]); cur = info.get(nid, {}).get("fields", {}).get(u["field"])
        if cur is None:
            skipped.append({"noteId": nid, "why": "note or field not found"})
        elif "old" in u and cur != u["old"]:
            skipped.append({"noteId": nid, "why": "field changed since it was read"})
        else:
            todo.append((nid, u["field"], cur, u["new"]))
    if a.get("dry_run"):
        return {"dry_run": True, "to_write": len(todo), "skipped": skipped}
    path = A.backup_path("fields")
    json.dump([{"noteId": n, "field": f, "value": cur} for n, f, cur, _ in todo], open(path, "w"), ensure_ascii=False)
    errs = A.update_fields([(n, {f: new}) for n, f, _, new in todo])
    chk = A.notes_info([n for n, *_ in todo])
    ok = sum(chk.get(n, {}).get("fields", {}).get(f) == new for n, f, _, new in todo)
    return {"written": len(todo), "verified": ok, "skipped": skipped, "errors": errs, "backup": path}


def t_media(a):
    name = os.path.basename(a["filename"])
    data = a.get("data_base64") or base64.b64encode(open(a["path"], "rb").read()).decode()
    ex = A.ac("retrieveMediaFile", filename=name)
    if ex and ex != data:
        return {"stored": False, "why": "a different file already has this name; rename yours"}
    if not ex:
        A.ac("storeMediaFile", filename=name, data=data, deleteExisting=True)
    return {"stored": True, "filename": name, "already_present": bool(ex)}


def t_restore(a):
    b = json.load(open(a["backup"]))
    if isinstance(b, dict) and "added" in b:
        A.ac("deleteNotes", notes=b["added"])
        return {"deleted_added_notes": len(b["added"])}
    errs = A.update_fields([(int(x["noteId"]), {x["field"]: x["value"]}) for x in b])
    return {"restored": len(b) - len(errs), "errors": errs}


S = lambda props, req=(): {"type": "object", "properties": props, "required": list(req)}
CARD = {"type": "object", "properties": {"deck": {"type": "string"}, "text": {"type": "string", "description": "Cloze HTML, e.g. {{c1::<b>answer</b>::hint}}"},
                                          "extra": {"type": "string"}, "tags": {"type": "array", "items": {"type": "string"}}}, "required": ["deck", "text"]}
TOOLS = {
    "anki_status": (t_status, "Check that Anki and AnkiConnect are reachable and show the configured note type and fields.", S({})),
    "list_decks": (t_decks, "List deck names.", S({})),
    "list_note_types": (t_models, "List note types with their field names.", S({})),
    "find_notes": (t_find, "Read-only. Find notes with an Anki browser search query and return their fields and tags.",
                   S({"query": {"type": "string"}, "limit": {"type": "integer", "default": 50}, "offset": {"type": "integer", "default": 0}}, ["query"])),
    "add_cloze_notes": (t_add, "Add cloze notes. Creates missing decks, never adds duplicates, and returns an undo file. Use dry_run first.",
                        S({"cards": {"type": "array", "items": CARD}, "dry_run": {"type": "boolean"}, "note_type": {"type": "string"}}, ["cards"])),
    "update_note_fields": (t_update, "Change fields of existing notes. Backs up the old values first, skips a note whose field no longer equals 'old', and verifies each write.",
                           S({"updates": {"type": "array", "items": S({"noteId": {"type": "integer"}, "field": {"type": "string"}, "old": {"type": "string"}, "new": {"type": "string"}}, ["noteId", "field", "new"])},
                              "dry_run": {"type": "boolean"}}, ["updates"])),
    "store_media": (t_media, "Copy an image into Anki's media collection. Never overwrites a different file of the same name.",
                    S({"filename": {"type": "string"}, "path": {"type": "string"}, "data_base64": {"type": "string"}}, ["filename"])),
    "restore_backup": (t_restore, "Undo a write using the backup or undo file it returned.", S({"backup": {"type": "string"}}, ["backup"])),
}


def handle(msg):
    m, i = msg.get("method"), msg.get("id")
    if m == "initialize":
        pv = msg.get("params", {}).get("protocolVersion", "2024-11-05")
        return {"jsonrpc": "2.0", "id": i, "result": {"protocolVersion": pv, "capabilities": {"tools": {}},
                                                      "serverInfo": {"name": "autocloze-flashcards", "version": VERSION}}}
    if m == "ping":
        return {"jsonrpc": "2.0", "id": i, "result": {}}
    if m == "tools/list":
        return {"jsonrpc": "2.0", "id": i, "result": {"tools": [{"name": k, "description": v[1], "inputSchema": v[2]} for k, v in TOOLS.items()]}}
    if m == "tools/call":
        p = msg.get("params", {})
        try:
            if p.get("name") not in TOOLS:
                raise RuntimeError(f"unknown tool {p.get('name')}")
            out = TOOLS[p["name"]][0](p.get("arguments") or {})
            return {"jsonrpc": "2.0", "id": i, "result": {"content": [{"type": "text", "text": json.dumps(out, ensure_ascii=False, indent=1)}]}}
        except Exception as e:
            return {"jsonrpc": "2.0", "id": i, "result": {"content": [{"type": "text", "text": f"Error: {e}"}], "isError": True}}
    if i is None:
        return None  # notification
    return {"jsonrpc": "2.0", "id": i, "error": {"code": -32601, "message": f"method not found: {m}"}}


def main():
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            r = handle(json.loads(line))
        except Exception as e:
            r = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": str(e)}}
        if r is not None:
            sys.stdout.write(json.dumps(r) + "\n"); sys.stdout.flush()


if __name__ == "__main__":
    main()
