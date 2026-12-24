# daxbok

**Flashcards that beat the forgetting curve.**

daxbok is a flashcard app that schedules each card for review right before you would forget it.
Cards you know well come back less and less often; cards you struggle with come back soon.

> **Status:** in progress. Week 1 is done: the SM-2 scheduling engine, the daily study queue, CSV decks and a terminal
> study mode are built and tested. Week 2 is done too: the web API can manage
> decks and cards, run a study session and report stats. The React front end is next.

## Why "daxbok"?

In the 1880s, the psychologist Hermann Ebbinghaus memorized thousands of meaningless three-letter
syllables, the kind that look like "DAX" or "BOK", to measure memory scientifically. He found that we forget in a predictable
curve, fast at first and then more slowly, and that spreading out reviews beats cramming.
Spaced repetition apps like this one are built on those two findings.

## Features

- [x] Review scheduling with the SM-2 spaced repetition algorithm
- [x] Study a CSV deck from the terminal
- [ ] Decks and cards, with CSV import and export
- [ ] A study screen with keyboard shortcuts
- [ ] Stats: reviews per day, study streak and estimated retention
- [ ] Make cards from your notes with a free local AI model (Ollama)
- [ ] Accounts, so each person has their own decks

## How it works

After you see a card's answer, you grade yourself from 0 (total blackout) to 5 (perfect).
Each card keeps three numbers: how many times in a row you got it right, the gap in days until
its next review, and an **ease** that starts at 2.5.

- **Right (3–5):** the gap becomes 1 day, then 6 days, then the previous gap times the ease.
- **Wrong (0–2):** the gap starts over at 1 day.
- **Every grade** nudges the ease: +0.1 for a perfect answer, down to −0.8 for a blackout.
  It never drops below 1.3, so gaps always keep growing.

A card answered well comes back after 1 day, 6 days, about 2 weeks, then about 5 weeks. A hard
card's gaps grow more slowly, so it comes back more often.

This follows the [SM-2 algorithm](https://en.wikipedia.org/wiki/SuperMemo#Description_of_SM-2_algorithm)
as described on Wikipedia, which also lowers the ease after a failed review. Gaps are rounded to
whole days with halves rounding up. The scheduler is a pure function: it takes a card, a grade
and today's date and returns a new card, which keeps it easy to test and to swap for another
algorithm later.

Each day's study queue puts cards you're due to review first, most overdue first, since those are
the ones you're closest to forgetting. New cards come after, at most 20 a day, so importing a big
deck doesn't flood a single day.

## CSV format

Cards can be imported from and exported to CSV, so you can write them in any spreadsheet.
The first row names the columns. Only `front` and `back` are required:

```csv
front,back
hola,hello
"Capital of France, in French",Paris
```

Put quotes around text that contains commas or line breaks. Exports also include each card's
scheduling state (`ease`, `repetitions`, `interval_days`, `due`), so a deck can be saved and
loaded again without losing progress. A bad row stops the import with its line number, like
`Line 3: A card needs a back (the answer)`.

## Database

Three tables, defined with SQLModel in `backend/daxbok/tables.py`:

- **decks**: a name.
- **cards**: belongs to a deck. Holds the front, the back and the current scheduling state.
- **reviews**: belongs to a card. One row per answer, with the grade and the date.

A card's row says where it stands now; the review rows say how it got there. Keeping every review
makes stats possible, and lets schedules be recalculated if the algorithm changes. Deleting a deck
also deletes its cards and their reviews.

## Tech stack

- **Back end:** Python, FastAPI, SQLModel, pytest
- **Front end:** React, TypeScript, Vite
- **Database:** SQLite for local development, Postgres when deployed
- **Card generation:** Ollama, running on your own computer (optional)

## Run it locally

Requires Python 3.12 or newer.

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # macOS / Linux
pip install -e ".[dev]"
pytest                          # run the test suite
```

### Study from the terminal

Copy the example deck (studying saves your progress into the file), then study it:

```bash
copy ..\examples\spanish.csv my-deck.csv      # macOS / Linux: cp ../examples/spanish.csv my-deck.csv
python -m daxbok my-deck.csv
```

Each card shows its front; press Enter to see the back, then grade yourself from 0 to 5.
Progress is saved after every answer, so you can stop any time with `q` or Ctrl+C.
Run it again tomorrow and only the cards that are due come back.

### Run the API

```bash
fastapi dev daxbok/api.py
```

Then open http://127.0.0.1:8000/docs to try the endpoints in your browser:

| Endpoint | What it does |
| --- | --- |
| `GET /decks` | List decks |
| `POST /decks` | Create a deck: `{"name": "Spanish"}` |
| `GET /decks/{id}` | Get one deck |
| `PATCH /decks/{id}` | Rename a deck |
| `DELETE /decks/{id}` | Delete a deck, its cards and their reviews |
| `GET /decks/{id}/cards` | List a deck's cards |
| `POST /decks/{id}/cards` | Add a card: `{"front": "hola", "back": "hello"}` |
| `PATCH /cards/{id}` | Edit a card's front, back or both, keeping its schedule |
| `DELETE /cards/{id}` | Delete a card and its reviews |
| `GET /decks/{id}/due?today=2026-12-23` | Today's study queue |
| `POST /cards/{id}/review` | Grade a card: `{"grade": 4, "today": "2026-12-23"}` |
| `GET /stats?today=2026-12-23` | Reviews per day, study streak and percent correct, across all decks |
| `GET /health` | Check that the server is up |

A missing deck or card is a 404, and a blank name or card side is a 422.
Grading a card that isn't due yet is a 409, so a double click can't count twice.

`today` is your own date, because the server may be in another time zone. Grading saves the card's
new schedule and a review row together, or neither if something fails. New cards you've already
studied today count toward the 20-a-day limit.

Stats look like this (grades 3 to 5 count as correct):

```json
{
  "total_reviews": 3,
  "percent_correct": 67,
  "streak": 2,
  "days": [
    {"day": "2026-12-22", "reviews": 1, "correct": 1},
    {"day": "2026-12-23", "reviews": 2, "correct": 1}
  ]
}
```

The streak counts days in a row with at least one review. If you haven't studied yet today, a streak
that reached yesterday still counts. Deleting a card or deck also removes its reviews from the stats.

The first start creates an SQLite database, `daxbok.db`, in the folder you run it from. It's
ignored by git, and deleting it gives you a fresh start.

## Project structure

```
backend/
  pyproject.toml     project settings and dependencies
  daxbok/card.py     the Card model and its scheduling state
  daxbok/scheduler.py  SM-2: turns a grade into the next review date
  daxbok/queue.py    picks which cards to study today
  daxbok/deck.py     a named group of cards
  daxbok/csv_io.py   CSV import and export
  daxbok/cli.py      terminal study mode (python -m daxbok)
  daxbok/api.py      the FastAPI web API
  daxbok/deck_routes.py  endpoints for decks
  daxbok/card_routes.py  endpoints for cards
  daxbok/study_routes.py  endpoints for the study queue and grading
  daxbok/stats.py    works out the study streak and percent correct
  daxbok/stats_routes.py  endpoint for stats
  daxbok/schemas.py  the JSON the endpoints take and return
  daxbok/tables.py   the database tables: decks, cards, reviews
  daxbok/database.py connects to the database, creates the tables, opens sessions
  tests/             pytest tests
examples/
  spanish.csv        a small deck to try
```

## Screenshots

Coming soon.

## License

[MIT](LICENSE)
