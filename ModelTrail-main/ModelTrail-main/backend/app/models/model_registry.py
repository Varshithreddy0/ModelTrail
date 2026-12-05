import uuid
from datetime import datetime, timezone

from sqlalchemy import Column, String, DateTime, ForeignKey, Integer
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship

from backend.app.db.session import Base


class RegisteredModel(Base):
    __tablename__ = "registered_models"

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        index=True,
    )

    name = Column(
        String(255),
        unique=True,
        nullable=False,
        index=True,
    )

    description = Column(
        String(1000),
        nullable=True,
    )

    task_type = Column(
        String(50),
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

    versions = relationship(
        "ModelVersion",
        back_populates="registered_model",
        cascade="all, delete-orphan",
        order_by="desc(ModelVersion.version)",
    )


class ModelVersion(Base):
    __tablename__ = "model_versions"

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        index=True,
    )

    registered_model_id = Column(
        UUID(as_uuid=True),
        ForeignKey("registered_models.id"),
        nullable=False,
        index=True,
    )

    experiment_id = Column(
        UUID(as_uuid=True),
        ForeignKey("experiments.id"),
        nullable=False,
        index=True,
    )

    version = Column(
        Integer,
        nullable=False,
    )

    stage = Column(
        String(50),
        nullable=False,
        default="Draft",
        index=True,
    )

    description = Column(
        String(1000),
        nullable=True,
    )

    mlflow_run_id = Column(
        String(255),
        nullable=True,
    )

    metrics_summary = Column(
        JSONB,
        nullable=True,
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

    registered_model = relationship(
        "RegisteredModel",
        back_populates="versions",
    )

    experiment = relationship("Experiment")