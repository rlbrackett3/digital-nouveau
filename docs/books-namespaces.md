# Books namespaces — no bleed between libraries

Four book surfaces, each with exactly one owner. Nothing writes into another's territory.

| Surface | Route | Data | Covers |
|---|---|---|---|
| Registry SPA | `/books/` (hash routes `#/key`) | `public/assets/data/books-v1.json` (builder-generated) | `public/assets/covers-books/` only |
| Series pages | `/books/<NN-slug>/` | `src/content/books/<NN-slug>/**` (collection) | their own page assets |
| Skyfi library pages | vault-owned | vault | vault, never this repo |
| Refs bibliographies | `/refs/` links out | vault `knowledge/refs/**` | `knowledge/refs/assets/covers/` (vault git) |

Rules:

1. **Registry data is generated.** Never hand-edit `books-v1.json`; edit sources (`build-books-data.py`), rerun.
2. **Keys** come from title normalization in the builder — never invented. A registry key must never equal a series-page slug; `lint-books.py` fails the build if one does.
3. **Cover intake** (librarian): drop `<key>-<source>.jpg` in `public/assets/covers-books/` AND add the entry to `public/assets/covers-books/manifest.json` with `prov` + a verified marker. Files dropped without manifest bookkeeping are auto-attached as `prov=deposit` and flagged by lint until provenanced.
4. **Cover verification**: image title/author must match the record. Spot-check with vision before merge; wrong-book covers are removed, not relabeled.
5. **Librarian write scope**: `covers-books/` + `books-enrichments.json` only. Never `src/content/books/**`, never vault skyfi/library pages, never the builder or lint scripts.
6. **Gate**: `python3 scripts/build-books-data.py && python3 scripts/lint-books.py` — exit 1 blocks deploy.

Verified clean 2026-11-28: 191 books, 107 collection slugs, zero key/route collisions, zero title dupes across sources.
