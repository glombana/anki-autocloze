#!/usr/bin/env python3
"""dump_deck.py <anki search query> <out.json>

Read-only. Writes [{noteId, deck, model, tags, fields}] for every note the query finds,
for example:  dump_deck.py 'deck:"Surgery"' dump.json
"""
import sys, json
from ankiconnect import ac, notes_info

q, out = sys.argv[1], sys.argv[2]
ids = ac("findNotes", query=q)
info = notes_info(ids)
deck = {}
cards = ac("findCards", query=q)
for i in range(0, len(cards), 500):
    for c in ac("cardsInfo", cards=cards[i:i + 500]):
        deck.setdefault(c["note"], c["deckName"])
rows = [dict(noteId=i, deck=deck.get(i, ""), **info[i]) for i in ids if i in info]
json.dump(rows, open(out, "w"), ensure_ascii=False)
print(len(rows), "notes ->", out)
