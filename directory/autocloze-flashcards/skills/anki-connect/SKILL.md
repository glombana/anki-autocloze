---
name: anki-connect
description: How to read and write the user's Anki collection safely through the AnkiConnect add-on's local HTTP API - checking the connection, finding notes, adding cloze notes, updating fields with a backup first, storing images, and undoing a write. Use whenever another AutoCloze Flashcards skill needs to talk to Anki.
---

# Talking to Anki through AnkiConnect

AnkiConnect is an Anki add-on (code `2055492159`) that serves a JSON API on its default local
port, 8765, on the loopback interface, while Anki is open on the same computer. Every request is a POST
with `{"action": ..., "version": 6, "params": {...}}`. The reply is `{"result": ..., "error": ...}`;
treat a non-null `error` as a failure.

This edition of the plugin ships no scripts. Make the calls with whatever HTTP client the
session offers: POST the JSON body above to AnkiConnect's local port. The first call is always
`{"action": "version", "version": 6}`.

For more than a handful of notes, write a short script in the user's working folder that
does the calls in a loop, show the user what it will do, and run it. The full edition of the
plugin (see the README) includes ready-made scripts.

## First call

1. `version`. No reply means Anki is closed or the AnkiConnect add-on is missing; tell the user.
2. `modelNames`, then `modelFieldNames` for the cloze note type to use (default `Cloze`).
   Field names differ between Anki versions and languages: the first field is the text,
   the extra field is usually `Extra` or `Back Extra`. Never assume; read them.
3. `deckNames` to see the decks.

## Reading

- `findNotes` with an Anki search query (`deck:"Root"`, `tag:x`) returns note ids.
- `notesInfo` with up to about 200 ids at a time returns fields, tags, and note type.
- `findCards` then `cardsInfo` give each card's deck.

Reading is always safe. Do it freely.

## Writing: the safety protocol

Never write to the user's collection without their go-ahead for that batch, unless they have
given standing approval. Then, every time:

1. **Dry run.** Report what would change: number of notes, new decks, a few examples.
2. **Back up.** Read the current value of every field you will change with `notesInfo` and
   save it to a dated JSON file in the user's working folder
   (`autocloze-backup-YYYY-MM-DD_HHMMSS.json`, rows of `noteId`, `field`, `value`).
3. **Skip changed notes.** If a field no longer equals the value you read when planning the
   edit, skip that note and report it. Never overwrite the user's own later edits.
4. **Write** with `updateNoteFields` (`{"note": {"id": ..., "fields": {...}}}`), batched in
   `multi` actions of about 50.
5. **Verify.** Read the fields back and count matches. Report written, verified, skipped.
6. **Undo** is writing the backup values back the same way.

### Adding notes

- `createDeck` for each missing deck.
- `canAddNotes` first: it returns false for duplicates and empty notes. Never add duplicates.
- `addNote` with `{"deckName", "modelName", "fields", "tags", "options": {"allowDuplicate": false}}`.
- Save the returned note ids to an undo file. Undo is `deleteNotes` on exactly those ids.

### Images

- `retrieveMediaFile` first. If a different file already has that name, do not overwrite it;
  give the new image a new name (`_v2`). Anki caches media by file name.
- `storeMediaFile` with `filename` and base64 `data`, or a `path` to a local file.
- Reference it in a field as `<img src="filename">`, with no width attribute.

## Never

- Never delete decks, cards, or notes other than the ones the current run added.
- Never change note types, deck options, or scheduling.
- Never send the user's cards anywhere outside their computer.
- Never open, query, or copy `collection.anki2` while Anki is running; reading the live file
  with a database tool can corrupt it. Back up through AnkiConnect, or with Anki closed.
- Use lowercase media file names. Storing media through AnkiConnect can change the case of a
  file name, which breaks references that depend on mixed case.
