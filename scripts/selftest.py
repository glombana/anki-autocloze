#!/usr/bin/env python3
"""selftest.py   End-to-end check against a running Anki, confined to a scratch deck.

Creates the deck "AutoCloze Scratch", adds 2 cloze notes with the built-in Cloze note type,
stores one tiny test image, edits a field with backup and restore, then deletes only the
notes, deck, and image it created. No other deck is read or changed.
"""
import base64, json, os, sys
from ankiconnect import ac, notes_info, update_fields

DECK, IMG = "AutoCloze Scratch", "autocloze_selftest_h50.png"
PNG = ("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==")
ok = True
def step(name, cond):
    global ok
    ok &= bool(cond); print("PASS" if cond else "FAIL", name)

print("AnkiConnect version", ac("version"))
if DECK in ac("deckNames") and ac("findNotes", query=f'deck:"{DECK}"'):
    sys.exit(f'Deck "{DECK}" already holds notes; rename or empty it first. Nothing was changed.')
models = ac("modelNames")
step("built-in Cloze note type present", "Cloze" in models)
fields = ac("modelFieldNames", modelName="Cloze")
tf, ef = fields[0], fields[1]
ac("createDeck", deck=DECK)
ids = []
try:
    cards = ["{{c1::<b>Toupet</b>}} <b>fundoplications</b> wrap {{c2::<b>270</b>}}<b>°</b>",
             "AutoCloze self-test {{c1::<b>note</b>}} two"]
    for c in cards:
        ids.append(ac("addNote", note={"deckName": DECK, "modelName": "Cloze", "fields": {tf: c, ef: ""},
                                       "tags": ["autocloze::selftest"], "options": {"allowDuplicate": True}}))
    step("2 notes added to the scratch deck", len(ids) == 2 and all(ids))
    step("notes found by deck search", sorted(ac("findNotes", query=f'deck:"{DECK}"')) == sorted(ids))
    ac("storeMediaFile", filename=IMG, data=PNG)
    step("media stored and read back", ac("retrieveMediaFile", filename=IMG) == PNG)
    old = notes_info(ids)[ids[0]]["fields"][ef]
    new = f'<br><i>Partial wrap</i><br><img src="{IMG}">'
    step("field update, no errors", update_fields([(ids[0], {ef: new})]) == [])
    step("field update verified", notes_info(ids)[ids[0]]["fields"][ef] == new)
    update_fields([(ids[0], {ef: old})])
    step("restore verified", notes_info(ids)[ids[0]]["fields"][ef] == old)
    step("duplicate is refused", ac("canAddNotes", notes=[{"deckName": DECK, "modelName": "Cloze", "fields": {tf: cards[0], ef: ""}}]) == [False])
finally:
    if ids: ac("deleteNotes", notes=ids)
    ac("deleteMediaFile", filename=IMG)
    left = ac("findNotes", query=f'deck:"{DECK}"')
    if not left: ac("deleteDecks", decks=[DECK], cardsToo=True)
    step("cleanup: scratch notes, deck, and image removed", not left and DECK not in ac("deckNames") and not ac("retrieveMediaFile", filename=IMG))
print("SELF-TEST", "PASSED" if ok else "FAILED")
sys.exit(0 if ok else 1)
