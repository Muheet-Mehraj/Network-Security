import asyncio
import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, HTMLResponse
from pydantic import BaseModel, Field

from phishing.config import DEMO
from phishing.services.engine import Engine
from phishing.services.events import Local, Mongo


async def monitor(engine):
    while True:
        await asyncio.sleep(60)
        try:
            await asyncio.to_thread(engine.tick)
        except Exception:
            logging.getLogger(__name__).exception("Monitoring failed")


@asynccontextmanager
async def lifespan(app):
    uri = os.getenv("MONGO_URI")
    app.state.engine = Engine(Mongo(uri) if uri else Local())
    task = asyncio.create_task(monitor(app.state.engine))
    try:
        yield
    finally:
        task.cancel()


app = FastAPI(lifespan=lifespan)


class Input(BaseModel):
    url: str = Field(max_length=4096)


@app.get("/")
def home():
    return HTMLResponse(
        (DEMO / "index.html")
        .read_text()
        .replace('<script src="./score.js"></script>', "")
    )


@app.get("/inspect.js")
def inspect_script():
    return FileResponse(DEMO / "inspect.js")


@app.get("/tldts.js")
def suffix_script():
    return FileResponse(DEMO / "tldts.js")


@app.get("/status")
def status() -> dict:
    return app.state.engine.status


@app.post("/predict")
def predict(body: Input) -> dict:
    try:
        return app.state.engine.predict(body.url)
    except ValueError:
        raise HTTPException(422, "Enter a valid HTTP or HTTPS URL") from None
