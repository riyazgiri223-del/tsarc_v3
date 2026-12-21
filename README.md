# TSA Resource Center (tsarc v3)

A technology student association event project database: a website where any TSA member can quickly find example projects for their competitive event.

## Current status

- **Data: done.** All event example links from the master PDF (`All HS Events .pdf`, 48 pages, 360 embedded link annotations) are extracted, cleaned, de-duplicated, grouped by event, and enriched with:
  - the real title of each link (YouTube titles, Google Drive/Docs file names, page titles, PDF titles, or URL-derived titles where the host blocks bots), with the original list label kept as `sourceTitle`;
  - the official 2025-26 event descriptions from the same PDF (39 of 40 events; Chapter Team is not in the PDF).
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
- **Event pages** — `#/e/<slug>` deep links. Shows category, event name, official description, entry counts, then two sections: **Examples** (student submissions) and **Other Resources** (guides, prompts, news, study material), each sorted alphabetically by title.
- **Cards** — show the real link title and open the external link in a new tab. Hovering (or keyboard-focusing) a card shows an in-site preview: YouTube thumbnail for videos, type icon otherwise, type + tag label, title, note, domain, and an "Open in new tab" hint. Touch devices skip the preview.
- **No search box by design** — the events are few and easy to find alphabetically, and examples are browsed by event rather than looked up by exact name.
- Text selection and the blinking text caret are disabled site-wide (`user-select: none`, `caret-color: transparent`).
- **Contribute a Submission** (Google Form) and Discord links live in the header/footer.

## Repository contents

| Path | What it is |
| --- | --- |
| `index.html`, `styles.css`, `app.js` | The website (vanilla HTML/CSS/JS, no build step). |
| `data/examples.json` | Master dataset: 40 events (with `description` and `theme`), 348 entries (284 student `example`s, 64 `resource`s / other resources), grouped by event. |
| `EXAMPLES.md` | Readable Markdown version of the same data, grouped by event. |
| `data/reconciliation.json` | PDF vs legacy reconciliation, per-event counts, duplicates, data-quality notes. |
| `scripts/extract_pdf_links.py` | Re-runs PDF link extraction (needs `pypdf`). |
| `scripts/extract_event_info.py` | Extracts the raw per-event section text from the PDF. |
| `scripts/event_info.py` | Curated event descriptions and 2025-26 themes (from the PDF). |
| `scripts/fetch_link_titles.py` | Fetches the real title of every link into `scripts/_work/link_titles.json` (needs `requests`). |
| `scripts/build_dataset.py` | Re-builds `data/examples.json`, `EXAMPLES.md`, `data/reconciliation.json`. |
| `scripts/_work/` | Intermediate files used by the scripts (`entries_v5.json`, `legacy_examples.json`, `link_titles.json`, `event_sections.json`). |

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
      "theme": "Time Travelers' Museum — ...",   // kept in data, not shown in the UI
      "exampleCount": 15,
      "examples": [
        {
          "id": "animatronics-03",
          "title": "TSA Animatronics Competition 2021",   // real link title where available
          "sourceTitle": "Nationals 2021 Submission",     // original PDF list label (only when it differs)
          "url": "https://www.youtube.com/watch?v=roPNX1yxZ48",
          "type": "video",          // video | document | pdf | article | website | social | audio
          "kind": "example",        // example (student submission) | resource (other resources)
          "tags": ["guide"],        // optional
          "note": "...",            // optional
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
2. **Real link titles** - fetched for 341 unique URLs: YouTube oEmbed (158+), og:title / page title (150+), PDF metadata / filename, and readable URL-derived titles for hosts that block bots (GrabCAD, STLFinder, Behance, Coroflot, Course Hero, Cram, Docsity, StudyPool). Titles that came back generic or empty keep the original list label.
3. **Legacy site (tsarc v1)** - 40 event pages, 138 example links. **Every one of the 138 URLs is present in the PDF**, so nothing from the old site is lost. The merged list adds 210 entries.

Note: the PDF has 348 entries, not 400 or 247. Every branch and commit of the upstream repos was checked; no larger list exists.

## Known data caveats

- 4 entries are Google Docs viewer links with **expiring signed URLs** (Audio Podcasting x2, Data Science, Future Technology Teacher) - they may break later and need fresh links.
- 2 links appear dead as of the last check: the timesnews article (404) and the foilsick.com mp3 (domain parked); both keep their titles with a note.
- A few source labels disagree with the linked file (e.g. Digital Video "Nationals 2022 First Place" is the COTSA 2015 video; Music Production "Nationals 2021 First Place" is the TXTSA 2022 video; Software Development one of the "WATSA 2021 First Place" entries is titled 2nd Place). These have notes explaining the mismatch.
- Some entries are blocked from bots (Instagram, LinkedIn, Reddit, YouTube 403/removed, paywalled study sites, 429 news sites) and keep the original list label as their title.
- Chapter Team is not in the source PDF, so it has no description or theme.

## Rebuilding the data

```bash
python scripts/extract_pdf_links.py "C:/Users/Ramesh Giri/Downloads/All HS Events .pdf" scripts/_work/entries_v5.json
python scripts/extract_event_info.py "C:/Users/Ramesh Giri/Downloads/All HS Events .pdf" scripts/_work/event_sections.json
python scripts/fetch_link_titles.py
python scripts/build_dataset.py
```

## Known follow-ups

- The old contribution Google Form (`https://forms.gle/Nr3HUnL9G2oaVdBa7`) is still linked. A replacement form under riyazgiri223@gmail.com (with an open-ended Event field instead of a dropdown) needs to be created from that account and its link swapped into `index.html` (2 places) and `CONTRIBUTE_URL` in `app.js`.
