# daxbok

**Flashcards that beat the forgetting curve.**

daxbok is a flashcard app that schedules each card for review right before you would forget it.
Cards you know well come back less and less often; cards you struggle with come back soon.

> **Status:** in progress. The Card model is built and tested; the SM-2 scheduler is next.

## Why "daxbok"?

In the 1880s, the psychologist Hermann Ebbinghaus memorized thousands of meaningless three-letter
syllables, the kind that look like "DAX" or "BOK", to measure memory scientifically. He found that we forget in a predictable
curve, fast at first and then more slowly, and that spreading out reviews beats cramming.
Spaced repetition apps like this one are built on those two findings.

## Planned features

- [ ] Review scheduling with the SM-2 spaced repetition algorithm
- [ ] Decks and cards, with CSV import and export
- [ ] A study screen with keyboard shortcuts
- [ ] Stats: reviews per day, study streak and estimated retention
- [ ] Make cards from your notes with a free local AI model (Ollama)
- [ ] Accounts, so each person has their own decks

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
  tests/             pytest tests
```

## Screenshots

Coming soon.

## License

[MIT](LICENSE)
