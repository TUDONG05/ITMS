from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    Index,
    String,
    Table,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.roadmap import LearningContent

DOCUMENT_FILE_FORMATS = (
    "pdf",
    "doc",
    "docx",
    "xls",
    "xlsx",
    "ppt",
    "pptx",
    "txt",
    "md",
    "csv",
    "jpg",
    "jpeg",
    "png",
    "gif",
    "webp",
    "mp4",
    "webm",
    "mp3",
    "wav",
    "zip",
)


content_documents = Table(
    "tai_lieu_noi_dung_dao_tao",
    Base.metadata,
    Column(
        "noi_dung_id",
        UUID(as_uuid=True),
        ForeignKey("noi_dung_dao_tao.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column(
        "tai_lieu_id",
        UUID(as_uuid=True),
        ForeignKey("tai_lieu.id", ondelete="RESTRICT"),
        primary_key=True,
    ),
    Index("ix_content_documents_document_id", "tai_lieu_id"),
)


class Document(Base):
    __tablename__ = "tai_lieu"
    __table_args__ = (
        UniqueConstraint("duong_dan", name="tai_lieu_duong_dan_key"),
        CheckConstraint(
            "dinh_dang IN (" + ",".join(repr(value) for value in DOCUMENT_FILE_FORMATS) + ")",
            name="ck_documents_file_format",
        ),
        CheckConstraint("dinh_dang = lower(dinh_dang)", name="ck_documents_format_lower"),
        CheckConstraint(
            "kich_thuoc_byte IS NULL OR kich_thuoc_byte >= 0", name="ck_documents_size"
        ),
        CheckConstraint(
            "jsonb_typeof(vi_tri_ap_dung) = 'array' AND vi_tri_ap_dung <@ "
            '\'["BACKEND","FRONTEND","FULLSTACK","AI","BA","OTHER"]\'::jsonb',
            name="ck_documents_positions",
        ),
        Index("ix_documents_positions", "vi_tri_ap_dung", postgresql_using="gin"),
        Index("ix_documents_format", "dinh_dang"),
    )
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    title: Mapped[str] = mapped_column("tieu_de", String(255), nullable=False)
    description: Mapped[str | None] = mapped_column("mo_ta", Text, nullable=True)
    url: Mapped[str] = mapped_column("duong_dan", Text, nullable=False)
    format: Mapped[str] = mapped_column("dinh_dang", String(20), nullable=False)
    positions: Mapped[list[str]] = mapped_column(
        "vi_tri_ap_dung", JSONB, nullable=False, default=list, server_default="[]"
    )
    original_filename: Mapped[str | None] = mapped_column("ten_tep_goc", String(255), nullable=True)
    size_bytes: Mapped[int | None] = mapped_column("kich_thuoc_byte", BigInteger, nullable=True)
    created_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("nguoi_dung.id", ondelete="SET NULL"),
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(UTC)
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(UTC)
    )
    contents: Mapped[list[LearningContent]] = relationship(
        "LearningContent",
        secondary=content_documents,
        back_populates="documents",
        passive_deletes=True,
    )
