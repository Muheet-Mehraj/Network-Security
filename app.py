import asyncio
import json
import logging
import os
import sqlite3
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, HTMLResponse
from pydantic import BaseModel, Field
from pymongo import MongoClient

from engine import ROOT, WINDOW, Engine


class Local:
    def __init__(self):
        ROOT.mkdir(exist_ok=True, parents=True)
        with self.db() as db:
            db.execute("create table if not exists events(payload text)")

    def db(self):
        return sqlite3.connect(ROOT / "events.db")

    def insert_one(self, row):
        with self.db() as db:
            db.execute("insert into events values (?)", (json.dumps(row),))

    def recent(self, v, s):
        with self.db() as db:
            return [
                json.loads(r[0])
                for r in db.execute(
                    "select payload from events where json_extract(payload,'$.production')=? and json_extract(payload,'$.staging') is ? order by rowid desc limit ?",
                    (v, s, WINDOW),
                )
            ]


class Mongo:
    def __init__(self, uri: str):
        self.events = MongoClient(uri).network.events
        self.events.create_index([("production", 1), ("staging", 1), ("_id", -1)])

    def insert_one(self, row):
        self.events.insert_one(row)

    def recent(self, v, s):
        return list(
            self.events.find({"production": v, "staging": s})
            .sort("_id", -1)
            .limit(WINDOW)
        )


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
        Path("demo/index.html")
        .read_text()
        .replace('<script src="./score.js"></script>', "")
    )


@app.get("/inspect.js")
def inspect_script():
    return FileResponse("demo/inspect.js")


@app.get("/tldts.js")
def suffix_script():
    return FileResponse("demo/tldts.js")


@app.get("/status")
def status() -> dict:
    return app.state.engine.status


@app.post("/predict")
def predict(body: Input) -> dict:
    try:
        return app.state.engine.predict(body.url)
    except ValueError:
        raise HTTPException(422, "Enter a valid HTTP or HTTPS URL") from None
