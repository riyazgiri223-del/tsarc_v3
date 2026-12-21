# TSA Resource Center (tsarc v3)

A technology student association event project database: a website where any TSA member can quickly find example projects for their competitive event.

## Current status

- **Data extraction: done.** All event example links from the master PDF (`All HS Events .pdf`, 48 pages, 360 embedded link annotations) have been extracted, cleaned, de-duplicated, and grouped by event.
- **Old website: archived.** The previous site (40 static HTML event pages, `index.html`, `library.html`, `submit.html`, `script.js`, `styles.css`) is preserved under the git tag **`legacy`** and removed from `main`.
- **New website: not started.** This branch holds only the data and docs needed to build it.

## Repository contents

| Path | What it is |
| --- | --- |
| `data/examples.json` | Master dataset: 40 events, 348 entries (284 student `example`s, 64 `resource`s), grouped by event. |
| `EXAMPLES.md` | The same list in readable Markdown, grouped by event. |
| `data/reconciliation.json` | Full reconciliation: PDF vs legacy site, per-event counts, duplicates, data-quality notes. |
| `scripts/extract_pdf_links.py` | Re-runs PDF link extraction (needs `pypdf`). |
| `scripts/build_dataset.py` | Re-builds `data/examples.json`, `EXAMPLES.md`, `data/reconciliation.json` from the extracted entries. |
| `scripts/_work/` | Intermediate files used by the scripts (`entries_v5.json`, `legacy_examples.json`). |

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

Events with no examples yet (kept with empty `examples` arrays): Chapter Team, Coding, Extemporaneous Speech, Robotics, Technology Bowl.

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
- `scripts/` is kept here for provenance; it can be dropped once the site is built if you want the repo to hold only the data.

## Rebuilding the data

```bash
python scripts/extract_pdf_links.py "C:/Users/Ramesh Giri/Downloads/All HS Events .pdf" scripts/_work/entries_v5.json
python scripts/build_dataset.py
```

## Next step

Design and build the new website on top of `data/examples.json` (fast search, category filters matching the official TSA categories, event pages, examples vs resources).
