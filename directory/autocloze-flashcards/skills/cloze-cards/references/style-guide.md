# Cloze card style guide

Defaults for the `cloze-cards` skill. A project-level autocloze-style file overrides anything here.

## 1. Word economy

Fewer words is better. Compression decides how a fact is worded, never whether it ships.

Compression moves, in order:

1. Collapse `X of the Y` into an adjectival compound: "The head of the pancreas" becomes "The pancreatic head".
2. Delete every word that is not load-bearing, articles first.
3. Pluralize the subject so the leading article vanishes. Agree the verb, and pluralize the
   complement if it carries its own article. Mass nouns and adjectival subjects stay singular
   and just lose the article. A copular identification that resists pluralizing is recast as a
   verb: `{{c1::AM serum cortisol::3 words}} screens for adrenal insufficiency`.
4. Replace over, under, above, and below with `>` and `<`.
5. Delete relative clauses. Never `that`, never `which`.
6. Delete existential and copular padding: `There is`, `It is`, `in order to`, `is known as`, `is characterized by`.
7. Use the real acronym when it is the real name.
8. Convert nominalizations to verbs.
9. Keep one clause.
10. Drop clauses that are not facts worth retrieving.
11. Never phrase as a question. The cloze is the question.

The hard stop: write the fact, compress, test the inverse, and if more than one answer fits,
add back the minimum context. "Stump pressure" was too short; "stump pressure during CEA" is right.

## 2. Harvesting by source

| Source | Harvest | Ignore |
|---|---|---|
| Textbook or review book | declarative statements, tables, key-point boxes | transitions, framing vignettes |
| The user's own notes | every line | nothing |
| Question bank | the explanation, every distractor paragraph | the vignette, the answer letter |
| Journal or guideline | the recommendation and its threshold | methods, statistics |
| Evidence-tool answer | the answer sentence and its numbers | citations, scaffolding |
| Slides or photo | the claim on the slide | a title that is only a label |
| Screenshots and scans | read visually | OCR output |

- One source bullet may become several cards; not every clause becomes a card.
- Merge across sources; do not card the same fact twice from two sources.
- Provenance goes in a tag, never in the card text.
- Never reproduce a question-bank vignette or a source's sentences. Cards carry facts in new words.
- "Where is this on a picture" is an image-occlusion note, not a cloze. Say so and list the images needed.

## 3. Decks and tags

- Three levels work well: `Root::Chapter::Topic`. Cards sit in the third level, never directly in a chapter.
- Route per card by topic. One source chapter usually scatters across several destination chapters.
- Tags can mirror the deck path, lowercased with non-alphanumerics stripped.
- Anki does not move an existing card to another deck when a note is updated; re-routing is done in the browser.

## 4. The sentence

- Declarative. Median 9 rendered words, target 9-12, ceiling 20.
- Concise but answerable.
- One fact per card.
- No prose enumeration frames ("X includes A, B, C") except named triads and counted lists.
- Explicit antecedents. No pronouns.
- Reuse verb frames verbatim across sibling cards ("Divide the ... to expose ...").
- Capitalized, no terminal period.
- `can cause` for adverse effects and complications; `can reveal` for imaging findings.
- `most commonly` when the fact is a modal association rather than an absolute.
- A bare percentage needs its referent: `in {{c2::N}}% of cases`. `is X% of` becomes `accounts for X% of`.
- Sex answers are `males` and `females`, hint `sex?`.

### Coverage

Every named list, classification, score, and set in the source ships as a card, even when no
single member is the obviously testable fact. When cloze placement is hard, put a reasonable
cloze in the stem and let the members ride along plain. A card the user can fix beats a card
that does not exist. Never skip: named scores and every component, classifications and every
member, every named variant of a procedure, staging and criteria lists, eponymous triads,
every table row.

### The counted list

For triads, criteria, indications, and named sets of 3 or more:

```
The <b>4</b> {{c1::<b>rotator cuff muscles</b>::3 words}}:<br><br>{{c2::Supraspinatus}}<br>{{c2::Infraspinatus}}<br>{{c3::Teres minor::2 words}}<br>{{c3::Subscapularis}}
The <b>3</b> {{c1::<b>esophageal adenocarcinoma</b>::2 words}} risk factors:<br><br>{{c2::GERD::risk factor?}}<br>{{c2::Obesity::risk factor?}}<br>{{c2::Barrett esophagus::2 words}}
```

- State the count in the stem. Bold the count and the category noun phrase as one run; when
  the category is itself the cloze, the number alone is bold.
- `<br><br>` after the colon, single `<br>` between items. Never `<ul>`, `<li>`, or `<table>`.
- The stem's subject is `c1`; members start at `c2`.
- List items are not bolded: no bold on clozed answers, item text, units, or symbols. Colour
  still applies inside an item, without bold around it.

## 5. Cloze mechanics

- Reading order, always.
- About 1.5 groups per note. A batch near 1.15 is under-clozed, the most common failure.
- About a third of cards open directly on a deletion.
- Parallel elements each get their own cloze under a shared number, each with its own hint:
  `Blood transfusion can cause {{c1::hypocalcemia::electrolyte imbalance?}} and {{c1::hyperkalemia::electrolyte imbalance?}}`
- Cloze the subject pair too when the subjects are themselves testable.
- Enumeration default: 2 or 3 members share one number; 4 split two and two; 5-6 make three groups; 7 or more become two cards or an Extra mnemonic.
- Named triads: eponym, condition, then members sharing the last number:
  `The {{c1::Charcot}} triad of {{c2::acute cholangitis::2 words}} includes {{c3::fever}}, {{c3::jaundice}}, and {{c3::RUQ pain::2 words}}`
- Ranges split with a shared number, the separator outside the cloze but bold: `{{c2::<b>30</b>}}<b>-</b>{{c2::<b>45</b>}}`.
- Units stay outside the cloze and are bold.
- Cloze the fact that matters, not its scaffolding: `{{c1::repeat imaging::2 words}} before discharge`.
- Reverse-direction cards and synonym pairs are separate notes.
- Cloze the whole eponymous term when the word left outside would give the answer away.
- Every card answers a nameable question. Answers are nameable things (a drug, a structure, a
  number, a parameter), not paraphrases. Turn negatives into the positive fact. If you cannot
  say what the card tests, rewrite it.

## 6. Hints

Decision tree:

1. Bare number, digit, or short label: no hint.
2. One word (acronyms count as one): never a word-count hint. A category hint if the stem
   leaves the category open, unless that category word already sits beside the cloze.
3. Binary or small closed axis: a polarity hint built from the real differential (`acute/chronic?`, `obstructive/restrictive?`).
4. Parallel answers of one obvious category: that category hint on each, even when multi-word.
5. Two or more words otherwise: `N words`.
6. Count not enough: a compound hint, `2-word diagnosis?`.

Word count: split on hyphens ("Roux-en-Y" is 3) and slashes, exclude parentheticals entirely,
count function words, count acronyms as one. Recompute after pluralizing an answer.

Staging labels take the staging system as their hint (`TNM?`). End every hint with `?` except
bare word counts. Lower case unless a proper noun or acronym. A hint is a retrieval scaffold,
never a clue to the answer's identity. Never colour a hint.

## 7. Bold

Bold marks the words a reader must land on to answer. It is not reserved for named entities
and is not a density target; expect roughly half the rendered tokens to be bold.

- The answer text is bold, inside the cloze (counted-list items excepted).
- Bold the key terms in the stem.
- Bold the qualifier that changes management: laterality, extent, urgency, intent (`unilateral`,
  `emergent`, `bilateral`, `prophylactic`, `total`, `elective`). Generic adverbs stay plain.
- Bold the intervention or outcome the card turns on even when it is not the cloze.
- When the clozed answer is an adjective, bold the head noun it modifies:
  `{{c1::<b>restrictive</b>::obstructive/restrictive?}}<b> lung disease</b>`. Likewise the head
  noun after an eponym: Nissen <b>fundoplications</b>.
- A symbol between two bold runs is bold: range hyphens, `>`, `%`, `°`.
- An affix hyphenated onto a cloze is bold: `<b>Anti-</b>{{c1::<b>smooth muscle</b>::2 words}}`,
  `{{c1::<b>left</b>}}<b>-sided</b>`. A hyphenated compound is bolded whole.
- Bold the unit after every clozed measurement, every occurrence: `mm`, `cm`, `mg`, `mL`, `%`,
  `°`, and time units. A compound unit is bolded whole, slash included: `<b>mg/dL</b>`.
- Function words stay plain. **The articles `the`, `a`, and `an` are never bold**, even inside
  an otherwise bold phrase: `the <b>falciform ligament</b>`, not `<b>the falciform ligament</b>`.

## 8. Colour

- Green `rgb(0, 176, 80)`: is, can, does, high, positive, normal, should, elevated, increased, more, always, `>`, `≥`.
- Red `rgb(255, 0, 0)`: is not, cannot, does not, low, negative, abnormal, should not, decreased, less, without, `<`, `≤`.
- The span nests with the bold, inside the cloze: `{{c1::<span style="color: rgb(0, 176, 80);"><b>is</b></span>::is/is not?}}`
- Colour the directional word wherever it sits, stem included. A coloured word is never left unbolded.
- Operators take colour by direction, not desirability: `GFR <60` is red, `polyps >0.5 cm` is green.
- A card may carry several coloured words when they share a pole; it must not mix poles on one axis.
- Directional prefixes: for increase/decrease words, cloze only the prefix, coloured, with no
  hint; the rest of the word is bold outside the cloze:
  `{{c1::<span style="color: rgb(0, 176, 80);"><b>in</b></span>}}<b>creases</b>`,
  `{{c1::<span style="color: rgb(255, 0, 0);"><b>de</b></span>}}<b>creased</b>`.
  Hyper/hypo words are built the same way but keep the hint `hypo/hyper?`.
- High/low, up/down, and more/less stay whole-word clozes, with a hint that names the lower
  pole first: `low/high?`, `down/up?`, `less/more?`.
- Severity: in the Text field, mild and mildly are green; severe and severely are red;
  moderate is not coloured. Nonsevere, hints, and the Extra field are never coloured for severity.

## 9. The unique-answer rule

Exactly one defensible answer per cloze. The cost of ambiguity is review time: a card that
takes 10 seconds of "which one did they want" has failed. Do not cloze a term many conditions
would satisfy; leave the generic term in the stem and cloze the specific facts. Where scope
must be pinned, name the operation or setting.

## 10. Extra

- Optional. A hook of about 6 words; never a paragraph.
- Always formatted. Prose comments are italic. Mnemonics bold the aligned letters:
  `<b>B</b>ochda<b>L</b>ek - <b>B</b>ack, <b>L</b>eft`.
- Every non-empty Extra opens with `<br>`, so the comment does not sit flush under the card.
- A mnemonic goes on its own line, not italic, directly above the first image (or last, when
  there is no image).
- Order: `<br>`, italic text lines, the mnemonic line, then the image. Text always sits above images.
- Never a bare number or "Figure 2" as the whole Extra.
- Images: see the `image-enrich` skill (heights in exact 50 px steps, one merged file per note, crisp crops only, no duplicates).

## 11. Grammar and typography

- `a(n)` before every cloze taking an indefinite article; plain `a` or `an` before ordinary words.
- `the` normally sits outside the cloze.
- Italicize organism names (`<i>E. coli</i>`) and the statistical `<i>p</i>`.
- Real Unicode: `≥`, `≤`, `α`, `β`, `µ`, `°`, `×`. Escape the less-than and greater-than signs as HTML entities.
- `<sub>` and `<sup>` for true subscripts and superscripts.
- Plain hyphens only; never en or em dashes.
- Read the rendered sentence for grammar after any pluralization pass.

## 12. Batch targets (validator)

Zero errors; cloze groups per note at least 1.35; opening on a deletion at least 25%; hinted
clozes at least 55%; colour on at least 15% of notes; inline comma lists at most 5%; no card
opening with an article; no bolded articles.
