---
name: image-enrich
description: Add a fitting image (a figure or table cropped from the user's own textbook PDFs, an image already in their deck, or a rendered reference table) to the Extra field of existing Anki notes through AnkiConnect, with backups. Use when the user wants images, figures, or tables added to Anki cards or a whole deck.
---

# Image enrichment

Goal: nearly every card carries one image in its Extra field that truly illustrates the fact.
Writes go through the `anki-connect` skill's safety protocol.

**Sources are the user's.** Work only from PDFs and images the user supplies and has the
right to use. Crops go into the user's own collection for personal study. Never bundle,
upload, or redistribute them, and tell the user not to share a deck holding copyrighted crops.

## Pipeline

1. **Read the deck.** Find the notes whose extra field holds no `<img` (see `anki-connect`).
2. **Gather candidates.** Images already in the deck come first: a figure on one card often
   fits its neighbours. Then figures and tables from the PDFs or images the user supplies.
   Crop from the PDF page at 2x or more with whatever PDF tool the session has, whole figure
   with its title and labels.
3. **Judge every match.** Keyword overlap is a shortlist, not an answer: accept an image only
   when it shows the thing the card tests. Never push unjudged matches.
4. **Build the image.** Scale to the target height (below). Two related figures go side by
   side in one file. Save as WebP or PNG named `<source>_<figure>_h<height>`.
5. **Look at every image** before writing. Automatic crops swallow neighbouring text or cut
   off labels; fix the crop or drop it.
6. **Write.** New extra field = old extra field + `<br><i>optional 6-word hook</i>` +
   `<br><img src="name">`. Store the media and update the field with the `anki-connect`
   safety protocol (dry run, backup, skip changed notes, verify).

**Table fallback.** For topics with no fitting figure, draft one compact reference table per
topic cluster from the cards' own facts (or ask the user's evidence tool for it). The user
proofreads it; apply corrections at the level the deck is written for. Render it as an image
at a target height that is a multiple of 50 px, about 1100 px wide, and add it like a figure.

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
