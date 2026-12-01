#!/usr/bin/env python3
"""add_cards.py cards.json [--markers] (--dry-run | --write) | --undo <backup.json>

Adds cloze notes through AnkiConnect. cards.json is the validator's format:
[{"deck": "A::B::C", "text": "...", "extra": "...", "tags": [...]}].
Missing decks are created on --write. Duplicates are never added. The ids of the notes
added are saved to a backup file, and --undo deletes exactly those notes.
"""
import sys, json
from ankiconnect import ac, model, text_field, extra_field, backup_path
from markers import to_html, extra_html


def main():
    if "--undo" in sys.argv:
        b = json.load(open(sys.argv[sys.argv.index("--undo") + 1]))
        ac("deleteNotes", notes=b["added"])
        print("deleted", len(b["added"]), "notes added by that run")
        return
    cards = json.load(open(sys.argv[1]))
    if "--markers" in sys.argv:
        cards = [dict(c, text=to_html(c["text"]), extra=extra_html(c.get("extra", ""))) for c in cards]
    notes = [{"deckName": c["deck"], "modelName": model(),
              "fields": {text_field(): c["text"], extra_field(): c.get("extra", "") or ""},
              "tags": c.get("tags", []), "options": {"allowDuplicate": False}} for c in cards]
    have = set(ac("deckNames"))
    missing = sorted({n["deckName"] for n in notes} - have)
    write = "--write" in sys.argv
    if missing:
        print("new decks:", missing)
        if write:
            for d in missing:
                ac("createDeck", deck=d)
    probe = notes if write else [dict(n, deckName="Default" if n["deckName"] in missing else n["deckName"]) for n in notes]
    can = ac("canAddNotes", notes=probe)
    print("model", model(), "| addable", sum(can), "of", len(notes))
    for n, ok in zip(notes, can):
        if not ok:
            print("BLOCKED (duplicate or empty):", n["fields"][text_field()][:100])
    if not write:
        print("dry run, nothing written")
        return
    added = []
    path = backup_path("added_notes")
    for n, ok in zip(notes, can):
        if ok:
            added.append(ac("addNote", note=n))
            json.dump({"added": added}, open(path, "w"))
    print("added", len(added), "| undo file", path)


main()
