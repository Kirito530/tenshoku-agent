import os
import time

from sqlmodel import SQLModel, Session, create_engine

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://app:app@db:5432/job_agent")
engine = create_engine(DATABASE_URL, echo=False)


def wait_for_db(max_retries: int = 20, delay_seconds: int = 2) -> None:
    last_error = None

    for attempt in range(1, max_retries + 1):
        try:
            with engine.connect() as conn:
                conn.exec_driver_sql("SELECT 1")
            print(f"[db] connected on attempt {attempt}")
            return
        except Exception as e:
            last_error = e
            print(f"[db] waiting for database... attempt {attempt}/{max_retries}: {e}")
            time.sleep(delay_seconds)

    raise RuntimeError(f"database connection failed after {max_retries} attempts: {last_error}")


def create_db_and_tables():
    wait_for_db()
    SQLModel.metadata.create_all(engine)


def get_session():
    with Session(engine) as session:
        yield session
