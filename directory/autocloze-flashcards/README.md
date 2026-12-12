# AutoCloze Flashcards (directory edition)

Automatically generate, illustrate, and proof Anki cloze cards from your own study sources,
through the AnkiConnect add-on. This edition holds the skills only: Claude talks to
AnkiConnect directly, following a backup-first safety protocol.

The full edition, with ready-made scripts and a local MCP server, lives in the
[repository root](https://github.com/glombana/AutoCloze-Flashcards).

*Not affiliated with or endorsed by Anki or Ankitects. "Anki" is a trademark of Ankitects Pty Ltd.*

## Requirements

- [Anki](https://apps.ankiweb.net) open on the same computer, with the
  [AnkiConnect](https://ankiweb.net/shared/info/2055492159) add-on (code `2055492159`)
- Claude Code or Cowork on that computer (AnkiConnect listens only on localhost)

## Skills

| Skill | Ask Claude to... |
|---|---|
| `cloze-cards` | "Make Anki cards from this chapter" |
| `image-enrich` | "Add images to my cardiology deck" |
| `proof-deck` | "Proof my deck" |
| `anki-connect` | used by the others to read and write Anki safely |

Every write is dry-run first, backed up to a JSON file, skips notes you edited since Claude
read them, and is verified afterwards. Nothing deletes your decks or cards.

## Your sources, your responsibility

No cards, images, or textbook content ship with the plugin. Image enrichment works from
material you supply; keep crops of copyrighted figures in your personal collection and do
not share decks that contain them. AI-written cards can be wrong: check them against your
sources. This is a study tool, not medical advice.

## License

MIT
