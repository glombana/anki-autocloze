# AutoCloze Flashcards

A Claude Code plugin that automatically generates Anki cloze cards from your own study
sources, adds fitting images to them, and proofs the deck, all through the AnkiConnect add-on.

It packages a workflow built by a general surgery resident over tens of thousands of cards:
short declarative cloze sentences that review in seconds, consistent bold and colour, and an
image on nearly every card.

*Not affiliated with or endorsed by Anki or Ankitects. "Anki" is a trademark of Ankitects Pty Ltd.*

## Install

In Claude Code:

```
/plugin marketplace add glombana/autocloze-flashcards
/plugin install autocloze-flashcards@autocloze-flashcards
```

Requirements:

- [Anki](https://apps.ankiweb.net) running on the same computer, with the
  [AnkiConnect](https://ankiweb.net/shared/info/2055492159) add-on (code `2055492159`)
- Python 3.9 or newer
- For the image tools: `pip install -r requirements.txt` (Pillow, PyMuPDF, scikit-learn).
  Rendering reference tables also needs Playwright with Chromium.

Check the connection at any time: `python3 scripts/selftest.py`. It works only inside a
scratch deck that it creates and removes.

## Anthropic plugin directory

The directory accepts skills-only plugins from unverified authors, so a Markdown-only edition
lives in [`directory/autocloze-flashcards`](directory/autocloze-flashcards). It has the same skills, and
Claude talks to AnkiConnect directly. The full edition below adds the scripts and the MCP server.

## What you get

| Skill | Ask Claude to... | What it does |
|---|---|---|
| `cloze-cards` | "Make Anki cards from this chapter" | Harvests facts from any source, writes cloze cards in the house style, validates them, and adds them to Anki |
| `image-enrich` | "Add images to my cardiology deck" | Catalogs figures and tables in your own PDFs, shortlists matches, builds correctly sized images, and writes them to the Extra field |
| `proof-deck` | "Proof my deck" | Audits formatting, applies safe mechanical fixes, and rewrites weak cards |

Plus an MCP server, `anki`, with tools for Claude to work with your collection directly:
`anki_status`, `list_decks`, `list_note_types`, `find_notes`, `add_cloze_notes`,
`update_note_fields`, `store_media`, and `restore_backup`.

## Safety

- Every write backs up the fields it touches to `~/.anki-autocloze/backups/` and prints the undo command.
- A note you edited after Claude read it is skipped, not overwritten.
- Duplicate notes are refused. Media files are never overwritten by a different file of the same name.
- Nothing in the plugin deletes your decks or cards. The self-test removes only what it created.
- Claude is instructed to dry-run first and get your go-ahead before each write batch.

Back up your collection (File > Export, or a profile backup) before a first large run anyway.

## Settings

Defaults fit Anki's built-in **Cloze** note type. Override with environment variables or an
`autocloze.json` file in your working directory:

| Setting | Default |
|---|---|
| `ANKICONNECT_URL` | `http://127.0.0.1:8765` |
| `ANKICONNECT_KEY` | empty |
| `AUTOCLOZE_MODEL` | `Cloze` |
| `AUTOCLOZE_TEXT_FIELD` | detected from the note type (its first field) |
| `AUTOCLOZE_EXTRA_FIELD` | detected (`Extra` or `Back Extra`, else the second field) |
| `AUTOCLOZE_HOME` | `~/.anki-autocloze` |

To change the card style, put your own rules in an `autocloze-style.md` in your project; the
skills treat it as overriding their defaults. The suggested card CSS:

```css
.card { font-family: Arial; font-size: 20px; text-align: center; color: black; background-color: white; }
.cloze { font-weight: bold; color: blue; }
```

## The house style in brief

- Declarative sentences, 9-12 words, one fact per card, never a question
- Clozes in reading order, parallel answers sharing a number, hints on most clozes
- Bold on the words the question turns on, never on `the`, `a`, or `an`
- Green for the affirmative or upward pole, red for the negated or downward pole
- Extra: a blank line, a short italic hook, then one image whose height is an exact multiple of 50 px

The full guide is in [`skills/cloze-cards/references/style-guide.md`](skills/cloze-cards/references/style-guide.md).

## Your sources, your responsibility

The plugin ships code and rules only: no cards, no images, and no textbook content. Image
enrichment works from PDFs and images that you supply. Use material you have the right to
use, keep the resulting crops in your personal collection, and do not share decks that
contain copyrighted figures. Cards are written in new words from the facts in a source, not
copied from it.

Cards made by an AI model can be wrong. Check them against your sources, especially
numbers and thresholds. This is a study tool, not medical advice.

## Scripts

All in `scripts/`, usable without Claude: `validate.py`, `markers.py`, `add_cards.py`,
`dump_deck.py`, `figcat.py`, `match_images.py`, `build_updates.py`, `contact_sheet.py`,
`push_fields.py`, `table_prompts.py`, `render_table.py`, `audit_deck.py`, `selftest.py`.
Each starts with a usage note. `tests/mock_ankiconnect.py` is an in-memory AnkiConnect for
trying things without Anki.

## License

MIT. See [LICENSE](LICENSE).
