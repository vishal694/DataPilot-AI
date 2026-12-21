from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import sessionmaker
from config.settings import settings

engine = create_engine(
    settings.DATABASE_URL,
    pool_size=settings.DB_POOL_SIZE,
    max_overflow=settings.DB_MAX_OVERFLOW,
    pool_recycle=settings.DB_POOL_RECYCLE,
    pool_pre_ping=settings.DB_POOL_PRE_PING,
    echo=settings.DEBUG,
    future=True
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def test_connection():

    try:
        with engine.connect() as connection:

            result = connection.execute(
                text("SELECT DATABASE(), VERSION()")
            )

            database_name, database_version = result.fetchone()

            return {
                "success": True,
                "database": database_name,
                "version": database_version,
                "message": "MySQL connection successful."
            }

    except SQLAlchemyError as exc:

        return {
            "success": False,
            "error": str(exc)
        }


def close_connection():
    engine.dispose()