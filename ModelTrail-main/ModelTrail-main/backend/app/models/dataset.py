import uuid
from datetime import datetime, timezone

from sqlalchemy import Column, String, DateTime, Integer
from sqlalchemy.dialects.postgresql import UUID, JSONB

from backend.app.db.session import Base


class Dataset(Base):
    __tablename__ = "datasets"

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        index=True,
    )

    original_filename = Column(
        String(255),
        nullable=False,
    )

    storage_path = Column(
        String(512),
        nullable=False,
    )

    file_format = Column(
        String(50),
        nullable=False,
    )

    file_size = Column(
        Integer,
        nullable=False,
    )

    row_count = Column(
        Integer,
        nullable=True,
    )

    column_count = Column(
        Integer,
        nullable=True,
    )

    status = Column(
        String(50),
        default="uploaded",
        nullable=False,
    )

    created_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    updated_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    # Metadata stored as JSONB
    detected_columns = Column(
        JSONB,
        nullable=True,
    )

    target_column = Column(
        String(255),
        nullable=True,
    )

    # Analysis results stored as JSONB
    profile_data = Column(
        JSONB,
        nullable=True,
    )

    quality_data = Column(
        JSONB,
        nullable=True,
    )

    leakage_warnings = Column(
        JSONB,
        nullable=True,
    )