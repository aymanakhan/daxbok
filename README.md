# daxbok

**Flashcards that beat the forgetting curve.**

daxbok is a flashcard app that schedules each card for review right before you would forget it.
Cards you know well come back less and less often; cards you struggle with come back soon.

> **Status:** in progress. The SM-2 scheduling engine and the daily study queue are built and tested; decks and CSV import are next.

## Why "daxbok"?

In the 1880s, the psychologist Hermann Ebbinghaus memorized thousands of meaningless three-letter
syllables, the kind that look like "DAX" or "BOK", to measure memory scientifically. He found that we forget in a predictable
curve, fast at first and then more slowly, and that spreading out reviews beats cramming.
Spaced repetition apps like this one are built on those two findings.

## Features

- [x] Review scheduling with the SM-2 spaced repetition algorithm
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

## Project structure

```
backend/
  pyproject.toml     project settings and dependencies
  daxbok/card.py     the Card model and its scheduling state
  daxbok/scheduler.py  SM-2: turns a grade into the next review date
  daxbok/queue.py    picks which cards to study today
  tests/             pytest tests
```

## Screenshots

Coming soon.

## License

[MIT](LICENSE)
