---
name: image-enrich
description: Add a fitting image (a figure or table cropped from the user's own textbook PDFs, an image already in their deck, or a rendered reference table) to the Extra field of existing Anki notes through AnkiConnect, with backups. Use when the user wants images, figures, or tables added to Anki cards or a whole deck.
---

# Image enrichment

Goal: nearly every card carries one image in its Extra field that truly illustrates the fact.
All scripts are in `<plugin>/scripts/` (two directories above this skill's base directory)
and need `pip install -r <plugin>/requirements.txt`. Run them where Anki is running.

**Sources are the user's.** Work only from PDFs and images the user supplies and has the
right to use. Crops go into the user's own collection for personal study. Never bundle,
upload, or redistribute them, and tell the user not to share a deck holding copyrighted crops.

## Pipeline

1. **Dump the deck (read-only).** `dump_deck.py 'deck:"Root"' dump.json`
2. **Catalog each source PDF.** `figcat.py book.pdf <slug> '<caption regex>' [first last]`
   crops every captioned figure and table at 2.5x into `figs/<slug>/` with a catalog JSON.
   Typical caption patterns: `^(FIG\.|Fig\.|TABLE|Table)\s` or `^(FIGURE|Figure)\s`.
   Scanned PDFs without a text layer cannot be cataloged.
3. **Shortlist.** `match_images.py dump.json m --catalog 'figs/*/catalog_*.json' --reuse`
   `--reuse` proposes images already in the deck for imageless cards on the same topic;
   prefer reuse before new crops.
4. **Judge.** Lexical matching is only 25-50% precise. Read `m/judge.txt` card by card and
   accept an image only when it shows the thing the card tests. Write `accept.json`:
   `{"<noteId>": {"figs": ["figs/slug/file.png"], "hook": "optional 6-word comment"}}`.
   Never push unjudged matches.
5. **Build.** `build_updates.py dump.json accept.json out` makes the final images and `out/updates.json`.
6. **Look at every crop.** `contact_sheet.py sheet.png out/media/*` and view the sheet. Automatic
   crops swallow neighbouring text or cut off labels. Fix the crop from the source or drop it.
7. **Push.** `push_fields.py out --dry-run`, show the user the counts, then `push_fields.py out`
   once they approve the batch. It backs up every field first, skips notes edited since the
   dump, never overwrites a media file of the same name, and verifies each write. Undo with
   `push_fields.py --restore <backup>`.

**Table fallback.** For topics with no fitting figure, `table_prompts.py dump.json prompts.md`
writes paste-ready prompts that ask an evidence tool for one compact reference table per
topic cluster. The user (or their evidence tool) proofreads the table; apply corrections at
the level the deck is written for, without extra detail. Then `render_table.py spec.json tb`
renders each table as an image and writes an `accept.json` for step 5.

## Layout rules

- Extra order: `<br>`, italic text lines, the mnemonic line (its own line, not italic), then
  the image. An image is never flush at the top of Extra, and text never sits below an image.
- **Height is an exact multiple of 50 px, tables included.** Figures 350-500; dense figures
  and tables up to 600; 800 at most for a huge source image. Render tables at their target
  height instead of resizing to a fixed width.
- **Crisp crops only.** Render from the source at 2x or more and scale down. Never upscale a
  raster; a small sharp image beats a large blurry one. Re-crop from the PDF when a crop is soft.
- **Whole figures.** Keep titles, axis labels, and legends. No cut-off fragments.
- **One image file per note.** Two related figures are stitched side by side into one file
  (equal height, 20 px white gap, 1200 px wide at most). Separate `<img>` tags wrap in a narrow
  window. At most 2 figures per row; tables and text excerpts always stand alone.
- **Stacked images** (when a note does carry several) go narrowest on top, widest on the bottom.
- **Source-text screenshots** (an excerpt of the user's own notes or reading, used when no
  figure fits): capture the whole bullet block together with its section heading; keep equal
  white margins on all 4 sides; never cut mid-line or crop through text. When a block runs
  across a page break, stitch the parts into one continuous image and drop the page headers
  and footers. Height is an exact multiple of 50 px, like every other image.
- **Text excerpts** are whole lines, about 700 px wide at most, with the phrase the card
  tests highlighted. A screenshot of a question-bank explanation is cropped to the sentences
  that back the card's fact, or to its summary box alone, never the whole page.
- A hook the card already states is dropped. Small sharp images stay at their native size
  when reaching 350 px would mean upscaling.
- **No duplicates.** Never two versions of one picture on a note (plain plus annotated, or the
  same figure from two books). Keep the more informative one.
- Related-concept images are welcome: a card on one variant can show all the variants.
- No `width` attribute on the tag. File names end in `_h<height>`; a changed crop gets a new
  name (`_v2`), because Anki caches media by file name.
- The image must match the card. When nothing fits, leave the note alone.
- Skip tables too dense to read at card size.
