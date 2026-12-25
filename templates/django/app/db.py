import os

from sqlalchemy import Integer, String, create_engine
from sqlalchemy.orm import Mapped, Session, declarative_base, mapped_column, sessionmaker

DATABASE_URL = "cubrid+pycubrid://dba@localhost:33000/testdb"
# If CUBRID_REPORT_DATABASE_URL is unset this falls back to DATABASE_URL (the dba
# account), so the report session is only read-only when the variable names an
# account granted just SELECT.
REPORT_DATABASE_URL = os.environ.get("CUBRID_REPORT_DATABASE_URL") or DATABASE_URL

engine = create_engine(DATABASE_URL, future=True)
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False, future=True)
report_engine = (
    engine
    if REPORT_DATABASE_URL == DATABASE_URL
    else create_engine(REPORT_DATABASE_URL, future=True)
)
ReportSessionLocal = sessionmaker(
    bind=report_engine, autocommit=False, autoflush=False, future=True
)
Base = declarative_base()


class CookbookItem(Base):
    __tablename__ = "cookbook_django_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(100), nullable=False)
    is_active: Mapped[int] = mapped_column(Integer, nullable=False, default=1)


def create_tables() -> None:
    Base.metadata.create_all(bind=engine)


def get_session() -> Session:
    return SessionLocal()


def get_report_session() -> Session:
    return ReportSessionLocal()
