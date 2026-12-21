# TSA Resource Center (tsarc v3)

A technology student association event project database: a website where any TSA member can quickly find example projects for their competitive event.

## Current status

- **Data: done.** All event example links from the master PDF (`All HS Events .pdf`, 48 pages, 360 embedded link annotations) are extracted, cleaned, de-duplicated, grouped by event, and enriched with the official 2025-26 event descriptions and themes from the same PDF (39 of 40 events; Chapter Team is not in the PDF).
- **Website (basic UI): done.** Light, search-free, alphabetical database UI on top of `data/examples.json`.
- **Old website: archived.** The previous site (40 static HTML event pages) is preserved under git tag `legacy`.

## Running locally

```bash
python -m http.server 5173
# open http://localhost:5173
```

Any static file server works. Opening `index.html` directly from disk will not work because the page fetches `data/examples.json`.

## The basic UI

- **Home** — category chips for the 7 official TSA categories (with event counts) filter a compact 2-column list of all 40 events, grouped by category and sorted alphabetically. Events with no examples stay visible with a `0` count.
- **Event pages** — `#/e/<slug>` deep links. Shows category, event name, official description, 2025-26 theme/problem (when available), entry counts, then two sections: **Examples** (student submissions) and **Resources** (guides, prompts, news, study material), each sorted alphabetically by title.
- **Cards** — open the external link in a new tab. Hovering (or keyboard-focusing) a card shows an in-site preview: YouTube thumbnail for videos, type icon otherwise, type + tag label, title, note, domain, and an "Open in new tab" hint. Touch devices skip the preview.
- **No search box by design** — the events are few and easy to find alphabetically, and examples are browsed by event rather than looked up by exact name.
- Contribute (Google Form) and Discord links live in the header/footer.

## Repository contents

| Path | What it is |
| --- | --- |
| `index.html`, `styles.css`, `app.js` | The website (vanilla HTML/CSS/JS, no build step). |
| `data/examples.json` | Master dataset: 40 events (with `description` and `theme`), 348 entries (284 student `example`s, 64 `resource`s), grouped by event. |
| `EXAMPLES.md` | Readable Markdown version of the same data, grouped by event. |
| `data/reconciliation.json` | PDF vs legacy reconciliation, per-event counts, duplicates, data-quality notes. |
| `scripts/extract_pdf_links.py` | Re-runs PDF link extraction (needs `pypdf`). |
| `scripts/extract_event_info.py` | Extracts the raw per-event section text from the PDF. |
| `scripts/event_info.py` | Curated event descriptions and 2025-26 themes (from the PDF). |
| `scripts/build_dataset.py` | Re-builds `data/examples.json`, `EXAMPLES.md`, `data/reconciliation.json`. |
| `scripts/_work/` | Intermediate files used by the scripts. |

## Data schema (`data/examples.json`)

```jsonc
{
  "meta": { /* sources, reconciliation summary, field guide */ },
  "events": [
    {
      "slug": "animatronics",
      "name": "Animatronics",
      "tsaCategory": "STEM & THE ARTS",
      "icon": "smart_toy",
      "description": "To address the annual design challenge, participants ...",
      "theme": "Time Travelers' Museum — Create an animatronic figure ...",
      "exampleCount": 15,
      "examples": [
        {
          "id": "animatronics-03",
          "title": "Nationals 2021 Submission",
          "url": "https://www.youtube.com/watch?v=roPNX1yxZ48",
          "type": "video",          // video | document | pdf | article | website | social | audio
          "kind": "example",        // example (student submission) | resource (guide, prompt, news, study, info video)
          "tags": ["guide"],        // optional
          "note": "...",            // optional; moved from long parentheticals in the source PDF
          "event": "Animatronics",
          "tsaCategory": "STEM & THE ARTS"
        }
      ]
    }
  ]
}
```

Events with no examples yet (empty `examples` arrays): Chapter Team, Coding, Extemporaneous Speech, Robotics, Technology Bowl.

## Where the data came from

1. **`All HS Events .pdf` (primary source)** - 48 pages, 39 event sections (Chapter Team is absent), 360 link annotations.
   - 9 wrapped link annotations merged into 5 entries (long URLs split over 2-4 lines).
   - 1 split line repaired (Transportation Modeling: `Nationals 2023 Fourth Pl[link]ace`).
   - 1 duplicate raw URL removed (CAD, Engineering).
   - Result: **349 entries -> 348 final** after duplicate removal.
2. **Legacy site (tsarc v1)** - 40 event pages, 138 example links. **Every one of the 138 URLs is present in the PDF**, so nothing from the old site is lost. The merged list adds 210 entries.

Note: the PDF has 348 entries, not 400 or 247. Every branch and commit of the upstream repos was checked; no larger list exists.

## Known data caveats

- 4 entries are Google Docs viewer links with **expiring signed URLs** (Audio Podcasting x2, Data Science, Future Technology Teacher) - they may break later and need fresh links.
- 7 URLs appear in more than one entry (same link with different labels, or shared across two events); all are kept intentionally - see `duplicateUrlEntries` in `data/reconciliation.json`.
- News/Reddit/study/guide/prompt links are kept and tagged `kind: "resource"`.
- Chapter Team is not in the source PDF, so it has no description or theme.
- `scripts/` is kept here for provenance; it can be dropped once you want the repo to hold only the site and data.

## Rebuilding the data

```bash
python scripts/extract_pdf_links.py "C:/Users/Ramesh Giri/Downloads/All HS Events .pdf" scripts/_work/entries_v5.json
python scripts/extract_event_info.py "C:/Users/Ramesh Giri/Downloads/All HS Events .pdf" scripts/_work/event_sections.json
python scripts/build_dataset.py
```

## Next steps (later features)

- Event descriptions already exist in the data; anything richer (ratings, comments, submissions, accounts, analytics) comes later.
