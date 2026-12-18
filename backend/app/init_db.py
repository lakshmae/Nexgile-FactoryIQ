import logging
from app.database import Base, engine
import app.models  # noqa: F401 - ensures all models are registered on Base.metadata

logger = logging.getLogger(__name__)


def init_db() -> None:
    logger.info("Initializing SQLite database tables...")
    Base.metadata.create_all(bind=engine)
    logger.info("Database tables initialized successfully (%d tables).", len(Base.metadata.tables))


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    init_db()
    print(f"Initialized {len(Base.metadata.tables)} tables:")
    for name in sorted(Base.metadata.tables.keys()):
        print(f"  - {name}")
