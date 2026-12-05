"""Pytest fixtures: real PostgreSQL+pgvector test DB; app TestClient; PDF fixtures."""
from __future__ import annotations

import os
import sys

import pytest

# Point app at a dedicated test database BEFORE importing app modules.
TEST_DB_URL = os.environ.get(
    "TEST_DATABASE_URL",
    "postgresql+psycopg://vb:vb@127.0.0.1:5433/vectorbrain_test",
)
os.environ["DATABASE_URL"] = TEST_DB_URL
os.environ["UPLOAD_DIR"] = os.environ.get("TEST_UPLOAD_DIR", "/tmp/opencode/vb-test-uploads")
os.environ.setdefault("EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import create_engine, text  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402

# Ensure test database + extension exist.
_admin = create_engine(
    TEST_DB_URL.rsplit("/", 1)[0] + "/postgres", isolation_level="AUTOCOMMIT"
)
_dbname = TEST_DB_URL.rsplit("/", 1)[1]
with _admin.connect() as conn:
    exists = conn.execute(text("SELECT 1 FROM pg_database WHERE datname=:n"), {"n": _dbname}).first()
    if not exists:
        conn.execute(text(f'CREATE DATABASE "{_dbname}"'))

engine = create_engine(TEST_DB_URL, pool_pre_ping=True, future=True)
with engine.begin() as conn:
    conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))

import app.models  # noqa: F401,E402
from app.db import session as session_mod  # noqa: E402
from app.db.base import Base  # noqa: E402
from app.main import app  # noqa: E402

# App uses the same test engine.
session_mod.engine = engine
session_mod.SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)

TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)

from fastapi.testclient import TestClient  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def _create_tables():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield
    Base.metadata.drop_all(engine)


@pytest.fixture(autouse=True)
def _clean():
    yield
    # truncate all tables between tests
    with engine.begin() as conn:
        for table in reversed(Base.metadata.sorted_tables):
            conn.execute(text(f'TRUNCATE TABLE "{table.name}" RESTART IDENTITY CASCADE'))


@pytest.fixture
def db():
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def pdf_path(tmp_path):
    from fpdf import FPDF

    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", size=12)
    pdf.multi_cell(0, 8, "The mitochondria is the powerhouse of the cell. Photosynthesis converts light energy into chemical energy. The capital of France is Paris.")
    pdf.add_page()
    pdf.multi_cell(0, 8, "Neural networks learn representations from data. Gradient descent optimizes loss functions. Retrieval augmented generation grounds answers in documents.")
    path = tmp_path / "sample.pdf"
    pdf.output(str(path))
    return str(path)


@pytest.fixture
def pdf_bytes(pdf_path):
    with open(pdf_path, "rb") as f:
        return f.read()


@pytest.fixture
def pdf_bytes_b():
    from fpdf import FPDF

    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", size=12)
    pdf.multi_cell(0, 8, "The French Revolution began in 1789. The storming of the Bastille marked a turning point. Monarchy gave way to republican ideals.")
    import io
    buf = io.BytesIO()
    pdf.output(buf)
    return buf.getvalue()
