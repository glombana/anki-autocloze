---
name: proof-deck
description: Proofread and polish an existing Anki deck through AnkiConnect - a formatting audit with safe mechanical fixes (image heights, Extra layout, bolding, dashes) and a rewrite pass for weak or purposeless cards, all with backups. Use when the user asks to proof, polish, audit, clean up, or fix the formatting or quality of Anki cards.
---

# Proofing a deck

Two passes. Both write through `<plugin>/scripts/push_fields.py` (two directories above this
skill's base directory), which backs up every field it touches, skips notes edited since the
dump, and verifies each write. Show the user the dry-run counts and get their go-ahead before
each write batch, unless they have given standing approval.

## Pass 1: formatting audit

```
dump_deck.py 'deck:"Root"' dump.json
audit_deck.py dump.json audit --media "<path to collection.media>" --fix
push_fields.py audit --dry-run      # then without --dry-run
```

`audit/report.txt` lists what was fixed and what needs a look. Fixed mechanically:

- Extra opens with `<br>`; `<br>` before every image; text lines moved above images
- plain Extra prose made italic
- duplicate images in one Extra removed; `width` attributes removed
- image heights that are not a multiple of 50 px scaled down to the next multiple (never
  upscaled; the new file gets a new name)
- en and em dashes replaced by plain hyphens; bare `<` before a digit escaped
- articles (`the`, `a`, `an`) moved out of the edge of a bold run

Needs judgment, reported only:

- several images stacked in one Extra: merge them into one file (see `image-enrich`)
- soft images (upscaled or low resolution): re-crop from the source; do not upscale
- images under 350 px or over 800 px tall
- mnemonics that are italic, share a line with prose, or do not sit directly above the first image
- source-text screenshots cut mid-line, split at a page break, or with uneven margins
- increase/decrease words clozed whole instead of by prefix; severity words (mild, severe)
  left uncoloured in Text, or coloured in Extra
- stacked images not ordered narrowest on top
- articles bolded in the middle of a bold run, unbolded cloze answers, cards phrased as
  questions, cards opening with an article

Then check bolding by reading, not by script: the answer, the stem's key terms, the
qualifier that changes the decision, units after clozed numbers, and symbols between bold
runs are bold; articles and connective words are not. Full rules are in the `cloze-cards`
skill's `references/style-guide.md`. Run `validate.py` on any rewritten text.

## Pass 2: purposeful cards

Read cards deck by deck and rewrite the ones that fail these tests:

- **Name the question.** If you cannot say what the card tests, it is weak.
- **Answers are nameable things**: a drug, a structure, a number, a parameter. Not a paraphrase.
- **Turn negatives into the positive fact** the learner needs.
- **Cloze both directions** when both are testable (the parameter and the product).
- **One defensible answer.** Hesitation on review is failure.
- **No bare numbers or "Figure 2"** as an Extra; say what the number is.
- **Images match the card.** Remove an image that does not show what the card tests.
- **Same fact twice:** rewrite the duplicate into a neighbouring fact from the source instead
  of deleting it.

Go back to the user's source material for the real question; do not invent facts. Write the
rewrites as `updates.json` rows, `{"noteId", "field", "old", "new"}`, validate the new text,
and push with `push_fields.py`. New cards for gaps go through the `cloze-cards` skill.

## When a correction comes in

One corrected card means a class of cards. Extract the rule, sweep the whole deck for it, and
offer to record it in the project's `autocloze-style.md`.
