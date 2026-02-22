from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import logging

from database import connect_db, close_db
from routers import webhook, websocket as ws_router

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(name)s  —  %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger("main")


@asynccontextmanager
async def lifespan(app: FastAPI):
    log.info("Starting Triage.AI backend...")
    await connect_db()
    log.info("Backend ready. Listening for calls.")
    yield
    log.info("Shutting down...")
    await close_db()
    log.info("Shutdown complete.")


app = FastAPI(title="Triage.AI Backend", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000", "*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(webhook.router)
app.include_router(ws_router.router)


@app.get("/")
async def root():
    return {"status": "Triage.AI backend running"}


@app.get("/health")
async def health():
    return {"status": "ok"}
