import os

from dotenv import load_dotenv
from pymongo import MongoClient
from pymongo.server_api import ServerApi


load_dotenv()

MONGODB_URI = os.getenv("MONGODB_URI")

if not MONGODB_URI:
    raise RuntimeError(
        "MONGODB_URI is not set in the environment."
    )


client = MongoClient(
    MONGODB_URI,
    server_api=ServerApi("1"),
)

db = client["taskmind"]


def test_mongodb_connection() -> None:
    client.admin.command("ping")
    print("MongoDB connection successful.")