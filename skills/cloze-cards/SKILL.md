---
name: cloze-cards
description: Write Anki cloze-deletion cards from any study source (textbook, notes, question-bank explanations, guidelines, slides, screenshots) in a fast-review house style, validate them, and add them to Anki through AnkiConnect. Use when the user asks to make, draft, convert, or add Anki cards or flashcards.
---

# Cloze cards

Turn source material into short, declarative cloze cards that review in seconds, then put
them in Anki. The style was built over tens of thousands of written cards and well over
100,000 reviews. It was developed for medicine, and the examples are medical, but nothing in
it is specific to medicine.

Full rules with examples: `references/style-guide.md`. Read it before a first batch. If the
user's project has its own `autocloze-style.md`, its rules win over these defaults.

## Workflow

1. **Harvest.** Read the source the user supplies. Any form is valid input. Read images and
   scans visually; do not trust OCR. Take facts, never the source's wording: compress and
   rewrite. A question-bank item is a fact source (its explanation and each distractor), never
   a card template.
2. **Route.** Each card goes to a deck by its topic, not by the source's chapter. Ask once for
   the deck root if the user has not named one, or propose `Subject::Chapter::Topic`. Deck
   names are Title Case noun phrases a learner would use for the topic.
3. **Draft** in markers (below), one JSON object per card:
   `{"deck": "Root::Chapter::Topic", "text": "...", "extra": "...", "tags": []}`.
4. **Audit coverage.** Walk the source section by section. Every named list, classification,
   score, criterion set, and procedure variant must have produced a card. Say in the delivery
   message what did not become a card. Silent drops are the worst failure.
5. **Validate.** `python3 <plugin>/scripts/validate.py cards.json --markers`. Fix every ERROR,
   read every WARN, and compare the distribution rows with the targets.
6. **Add to Anki.** Dry run first, show the user the count, then write:
   `python3 <plugin>/scripts/add_cards.py cards.json --markers --dry-run`, then `--write`.
   Or use the `add_cloze_notes` tool of the plugin's MCP server. Both refuse duplicates and
   return an undo file. Never write to a user's deck without their go-ahead for that batch.

`<plugin>` is the plugin root, two directories above this skill's base directory. Settings
(note type and field names, AnkiConnect URL) are described at the top of
`scripts/ankiconnect.py`; the defaults fit Anki's built-in Cloze note type.

## The rules that matter most

**Word economy governs everything.** When two phrasings carry the same fact, the shorter one
wins, as long as the card still has exactly one defensible answer.

- Declarative sentence, never a question. No terminal period. Target 9-12 rendered words; 20
  is the ceiling. One fact per card; a comma joining two ideas is two cards.
- Collapse `X of the Y` into a compound: "Segment 6 of the liver" becomes "Hepatic segment 6".
- Pluralize the subject to kill the leading article: `{{c1::Toupet}} fundoplications wrap...`,
  not `A Toupet fundoplication wraps...`. A card never opens with `A` or `A(n)`.
- No `that`, `which`, `There is`, `It is`, `in order to`, `is known as`. No pronouns: every
  card stands alone. `may` is fine; `will likely` and `probably` are banned.
- Adverse effects and complications `can cause`; only literal causation `causes`.
- Thresholds use `>` and `<`, not over/under/above/below.
- Clozes appear in reading order (c1 before c2). Aim for about 1.5 cloze groups per note:
  cloze every independently testable fact, not just one.
- Parallel answers share a c-number and each gets its own cloze and hint. Ranges split:
  `{{c2::30}}-{{c2::45}}`. Units stay outside the cloze.
- 2 or 3 list members share one c-number; 4 split two and two; 7 or more become two cards.
- 3 or more members: use the counted-list layout, not a comma run. Count in the stem, the
  list's subject clozed as c1, `<br><br>` after the colon, `<br>` between items, items plain.
- Hints: none on bare numbers; never a word count on a one-word answer; `N words` on
  multi-word answers (split on hyphens and slashes, skip parentheticals, acronyms count once:
  compute it, never eyeball it); a shared category hint (`drug?`, `nerve?`) on parallel
  answers; a polarity hint (`is/is not?`, `left/right?`) on a binary answer. Hints end in `?`
  except word counts. Drop a hint that repeats the word right beside the cloze.
- Write `a(n)` before a cloze that takes an indefinite article, so the vowel gives nothing away.
- **Bold steers the eye** to the words the question turns on: the clozed answer, key terms in
  the stem, the clinical qualifier, the unit after a clozed number, and any symbol sitting
  between two bold runs. Never bold the articles `the`, `a`, or `an`. Counted-list items are
  not bold.
- **Colour marks polarity.** Green `rgb(0, 176, 80)` for the affirmative or upward pole (is,
  can, high, elevated, `>`, `≥`); red `rgb(255, 0, 0)` for the negated or downward pole (is
  not, cannot, low, decreased, `<`, `≤`). Colour follows direction, not desirability. A
  coloured word is always bold.
- **Directional prefixes.** For increase/decrease words, cloze only the prefix, coloured, with
  no hint, and leave the rest of the word bold outside the cloze: `{c1g::in}*creases*`,
  `{c1r::de}*creased*`. Hyper/hypo words work the same way but keep the hint
  (`{c1r::hypo::hypo/hyper?}*kalemia*`). High/low, up/down, and more/less stay whole-word
  clozes with a hint that names the lower pole first (`low/high?`).
- **Severity words.** In the Text field, mild and mildly are green; severe and severely are
  red; moderate is not coloured. Nonsevere, hints, and the Extra field are never coloured
  for severity.
- Do not cloze a term many things would satisfy. Test the inverse: if more than one answer
  fits the blank, add back the minimum context. A card that makes the reader hesitate has failed.
- Plain hyphens only. Never an en or em dash, ranges included.
- **Extra field:** optional, a hook of about 6 words, never a paragraph. It opens with a blank
  line (`<br>`), prose is italic, mnemonics bold the aligned letters. A mnemonic sits on its
  own line, not italic, directly above the first image. Text lines sit above images. Images follow the `image-enrich` skill's rules.

## Fitting cards into an existing deck

- **Check the deck before adding.** Dump the target deck and compare each new card with
  what is there. A near-duplicate is not added; rewrite it into a neighbouring fact the
  deck lacks. When a new card contradicts an existing one, do not add it: list the conflict
  for the user with both versions and the source.
- **Coverage gaps.** To find what a source covers and the deck does not, match the source
  line by line against the deck text. Paraphrase leaves about half the lines unmatched even
  in a well-covered chapter, so treat the score as a way to rank chapters, then read the
  weakest ones by hand.
- **Porting cards from another deck.** Keep only cards relevant to the target deck, drop
  what it already covers, rewrite the rest into this style, and merge into the matching
  existing card where one exists.
- **One question, several cards.** When several cards come from one source item that has an
  image, the image goes on every one of them, not only the first.
- **Use the deck's own note type** and its exact field names. A package built on a
  look-alike note type makes Anki create a second note type on import.
- **A user's mnemonics** go on every card whose fact they cover, in the Extra field,
  formatted as the Extra rules say. Add them without replacing what is there.
- **Never overwrite live edits.** If the user is studying or editing the deck, re-read each
  note just before writing and skip any note that changed since it was read.
- Formula cards that need aligned lines hide the filler text with
  `<span style="visibility: hidden;">`, never with a colour matched to the card background.

## Drafting markers

```
*text*                 bold
{c1::answer}           cloze, answer bolded
{c1::answer::hint}     cloze with hint
{c1g::is::is/is not?}  green answer        {c1r::is not::is/is not?}  red answer
{c1n::answer}          cloze NOT bolded (counted-list items)
[g]*>*[/g]  [r]*<*[/r] coloured, bold operator in the stem
```

```
{c1::Toupet} *fundoplications* wrap {c2::270}*°* {c3::posteriorly::anteriorly/posteriorly?}
*Melanoma* [r]*<*[/r]{c1::1}* mm* deep is resected with a(n) {c2::1}* cm* *margin*
The *4* {c1::fat-soluble vitamins::3 words}:<br><br>Vitamin {c2n::A}<br>Vitamin {c2n::D}<br>Vitamin {c3n::E}<br>Vitamin {c3n::K}
```

## Working with the user

Answer with cards, not questions; ask only when a decision truly blocks. When the user
corrects one card, extract the general rule, sweep the whole batch for it, and offer to save
it to their `autocloze-style.md` so later batches follow it. Report honestly when a rule and
their correction disagree.

## Collection safety

- Talk to Anki only through AnkiConnect. Never open, query, or copy `collection.anki2`
  while Anki is running; reading the live file with a database tool can corrupt it. Back up
  through AnkiConnect, or with Anki closed.
- Deleting notes or decks, other than notes the current run added, needs the user's own
  explicit go-ahead for that deletion.
- Media file names: use lowercase names. Storing media through AnkiConnect can change the
  case of a file name, which breaks references that depend on mixed case. Before storing,
  check the new name against the media already in the collection; Anki caches by file name.
