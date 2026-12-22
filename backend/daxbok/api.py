"""The daxbok web API. Run it with: fastapi dev daxbok/api.py"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import asdict
from datetime import date

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from daxbok.card import STARTING_EASE, Card
from daxbok.card_routes import router as card_router
from daxbok.database import create_tables, engine
from daxbok.deck_routes import router as deck_router
from daxbok.scheduler import MIN_EASE, review


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Code before the yield runs once when the server starts, code after it when it stops."""
    create_tables(engine)
    yield
    engine.dispose()


app = FastAPI(title="daxbok", summary="Flashcards that beat the forgetting curve.", lifespan=lifespan)
app.include_router(deck_router)
app.include_router(card_router)


class CardData(BaseModel):
    """A card as JSON: the same fields as the Card dataclass, with limits FastAPI checks."""

    front: str
    back: str
    ease: float = Field(default=STARTING_EASE, ge=MIN_EASE)
    repetitions: int = Field(default=0, ge=0)
    interval_days: int = Field(default=0, ge=0)
    due: date | None = None


class ReviewRequest(BaseModel):
    card: CardData
    grade: int = Field(ge=0, le=5, strict=True)  # strict: "4" or true is an error, not 4 or 1
    today: date  # the user's own date, which can differ from the server's


@app.get("/health")
def health() -> dict[str, str]:
    """Says the server is up. Hosting services call this to check on it."""
    return {"status": "ok"}


@app.post("/review")
def review_card(request: ReviewRequest) -> CardData:
    """Grade a card and get it back with its next review date. Nothing is saved yet."""
    try:
        card = Card(**request.card.model_dump())
    except ValueError as error:  # Card's own checks, like a blank front
        raise HTTPException(status_code=422, detail=str(error)) from error

    return CardData(**asdict(review(card, request.grade, request.today)))
