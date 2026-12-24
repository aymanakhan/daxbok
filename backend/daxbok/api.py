"""The daxbok web API. Run it with: fastapi dev daxbok/api.py"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from daxbok.card_routes import router as card_router
from daxbok.database import create_tables, engine
from daxbok.deck_routes import router as deck_router
from daxbok.stats_routes import router as stats_router
from daxbok.study_routes import router as study_router


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Code before the yield runs once when the server starts, code after it when it stops."""
    create_tables(engine)
    yield
    engine.dispose()


app = FastAPI(title="daxbok", summary="Flashcards that beat the forgetting curve.", lifespan=lifespan)
app.include_router(deck_router)
app.include_router(card_router)
app.include_router(study_router)
app.include_router(stats_router)


@app.get("/health")
def health() -> dict[str, str]:
    """Says the server is up. Hosting services call this to check on it."""
    return {"status": "ok"}
