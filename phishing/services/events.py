import json
import sqlite3

from pymongo import MongoClient

from phishing.config import ROOT, WINDOW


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
