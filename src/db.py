from flask import current_app, g
from pymongo import MongoClient


def get_db():
    if "mongo_db" not in g:
        client = MongoClient(current_app.config["MONGO_URI"])
        g.mongo_client = client
        g.mongo_db = client[current_app.config["MONGO_DB_NAME"]]
    return g.mongo_db


def close_db(_error=None):
    client = g.pop("mongo_client", None)
    g.pop("mongo_db", None)
    if client is not None:
        client.close()


def init_db_app(app):
    app.teardown_appcontext(close_db)
