import os

from sqlalchemy import URL, create_engine
from sqlalchemy.orm import sessionmaker


database_url = URL.create(
    "postgresql+psycopg",
    username="inspection_app",
    password=os.environ["INSPECTION_DB_PASSWORD"],
    host="127.0.0.1",
    port=5432,
    database="sheet_metal_inspection",
)

engine = create_engine(database_url)
SessionLocal = sessionmaker(bind=engine)