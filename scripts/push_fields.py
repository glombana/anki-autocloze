#!/usr/bin/env python3
"""push_fields.py <dir> [--dry-run] | --restore <backup.json>

<dir> holds updates.json: [{"noteId", "field", "old", "new"}] ("field" defaults to the
Extra field) and, when the new values reference new images, a media/ folder.

Safety: the current value of every target field is backed up first; a note whose field
no longer equals "old" is skipped; a media file whose name is taken by different content
is never overwritten; every write is read back and verified.
"""
import sys, os, re, json, base64, time
from ankiconnect import ac, notes_info, update_fields, extra_field, backup_path


def current(ups):
    info = notes_info(sorted({u["noteId"] for u in ups}))
    return {(u["noteId"], u["field"]): info.get(u["noteId"], {}).get("fields", {}).get(u["field"]) for u in ups}


def main():
    if sys.argv[1] == "--restore":
        b = json.load(open(sys.argv[2]))
        ups = [{"noteId": int(x["noteId"]), "field": x["field"], "new": x["value"]} for x in b]
        bad = update_fields([(u["noteId"], {u["field"]: u["new"]}) for u in ups])
        cur = current(ups)
        print("restored", sum(cur[(u["noteId"], u["field"])] == u["new"] for u in ups), "of", len(ups), "| errors", bad)
        return
    d = sys.argv[1]
    dry = "--dry-run" in sys.argv
    ups = json.load(open(os.path.join(d, "updates.json")))
    for u in ups:
        u.setdefault("field", extra_field())
    print("AnkiConnect version", ac("version"))
    cur = current(ups)
    todo = [u for u in ups if cur[(u["noteId"], u["field"])] == u["old"]]
    done = [u for u in ups if cur[(u["noteId"], u["field"])] == u["new"] and u["new"] != u["old"]]
    skip = [u["noteId"] for u in ups if cur[(u["noteId"], u["field"])] not in (u["old"], u["new"])]
    print("to write", len(todo), "| already done", len(done), "| skipped (field changed or note missing)", len(skip))
    if dry:
        print("dry run, nothing written")
        return
    bpath = backup_path("fields")
    json.dump([{"noteId": k[0], "field": k[1], "value": v} for k, v in cur.items() if v is not None],
              open(bpath, "w"), ensure_ascii=False)
    print("backup", bpath)
    need = sorted({f for u in todo for f in re.findall(r'src="([^"]+)"', u["new"])
                   if f not in re.findall(r'src="([^"]+)"', u["old"])})
    bad = set()
    stored = 0
    for f in need:
        p = os.path.join(d, "media", f)
        ex = ac("retrieveMediaFile", filename=f)
        if not os.path.exists(p):
            if not ex:
                bad.add(f); print("MISSING MEDIA:", f)
            continue
        data = base64.b64encode(open(p, "rb").read()).decode()
        if ex and ex != data:
            bad.add(f); print("NAME COLLISION, not overwritten:", f)
        elif not ex:
            ac("storeMediaFile", filename=f, data=data, deleteExisting=True); stored += 1
    print("media stored", stored, "| already present", len(need) - stored - len(bad))
    todo = [u for u in todo if not any(f in u["new"] for f in bad)]
    errs = update_fields([(u["noteId"], {u["field"]: u["new"]}) for u in todo])
    cur = current(ups)
    ok = sum(cur[(u["noteId"], u["field"])] == u["new"] for u in ups)
    print("written", len(todo), "| verified", ok, "of", len(ups), "| errors", errs)
    print("undo: push_fields.py --restore", bpath)


main()
