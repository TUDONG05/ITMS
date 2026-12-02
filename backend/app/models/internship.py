from __future__ import annotations

import uuid
from datetime import UTC, date, datetime
from typing import TYPE_CHECKING
from zoneinfo import ZoneInfo

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    String,
    Text,
    UniqueConstraint,
    case,
    func,
    select,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.ext.hybrid import hybrid_property
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.enums import InternshipMemberStatus, InternshipStatus

if TYPE_CHECKING:
    from app.models.roadmap import Roadmap
    from app.models.user import User


def internship_today() -> date:
    return datetime.now(ZoneInfo("Asia/Ho_Chi_Minh")).date()


OPEN_COHORT_STATUSES = (InternshipStatus.OPEN, InternshipStatus.ONGOING)
ACTIVE_MEMBER_STATUSES = (InternshipMemberStatus.ACTIVE, InternshipMemberStatus.EXTENDED)


class Internship(Base):
    __tablename__ = "dot_thuc_tap"
    __table_args__ = (
        CheckConstraint("ngay_ket_thuc >= ngay_bat_dau", name="ck_internships_dates"),
        CheckConstraint(
            "status IN ('DRAFT', 'OPEN', 'ONGOING', 'COMPLETED', 'CANCELLED')",
            name="ck_internships_status",
        ),
        Index("ix_internships_roadmap_id", "lo_trinh_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column("ten", String(200), nullable=False, unique=True)
    description: Mapped[str | None] = mapped_column("mo_ta", Text, nullable=True)
    start_date: Mapped[date] = mapped_column("ngay_bat_dau", Date, nullable=False)
    end_date: Mapped[date] = mapped_column("ngay_ket_thuc", Date, nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="DRAFT")
    created_by: Mapped[uuid.UUID | None] = mapped_column(
        "nguoi_tao_id",
        UUID(as_uuid=True),
        ForeignKey("nguoi_dung.id", ondelete="SET NULL"),
        nullable=True,
    )
    roadmap_id: Mapped[uuid.UUID | None] = mapped_column(
        "lo_trinh_id",
        UUID(as_uuid=True),
        ForeignKey("lo_trinh_dao_tao.id", ondelete="SET NULL"),
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(UTC)
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(UTC)
    )

    members: Mapped[list[InternshipMember]] = relationship(
        "InternshipMember", cascade="all, delete-orphan"
    )
    roadmap: Mapped[Roadmap | None] = relationship("Roadmap", foreign_keys=[roadmap_id])
    roadmap_configs: Mapped[list[InternshipRoadmap]] = relationship(
        "InternshipRoadmap",
        back_populates="internship",
        cascade="all, delete-orphan",
        lazy="selectin",
        order_by="InternshipRoadmap.position",
    )

    @hybrid_property
    def effective_status(self) -> str:
        if self.status in OPEN_COHORT_STATUSES and self.end_date < internship_today():
            return InternshipStatus.COMPLETED
        return self.status

    @effective_status.inplace.expression
    @classmethod
    def _effective_status_expression(cls):
        return case(
            (
                cls.status.in_(OPEN_COHORT_STATUSES) & (cls.end_date < internship_today()),
                InternshipStatus.COMPLETED,
            ),
            else_=cls.status,
        )

    @property
    def roadmap_ids(self) -> list[uuid.UUID]:
        return [configuration.roadmap_id for configuration in self.roadmap_configs]

    @property
    def roadmaps(self) -> list[Roadmap]:
        return [configuration.roadmap for configuration in self.roadmap_configs]

    @property
    def members_count(self) -> int:
        try:
            return len(self.members) if self.members else 0
        except Exception:
            return 0


class InternshipRoadmap(Base):
    __tablename__ = "lo_trinh_thuc_tap"
    __table_args__ = (
        UniqueConstraint("dot_thuc_tap_id", "lo_trinh_id", name="uq_internship_roadmaps_roadmap"),
        ForeignKeyConstraint(
            ["lo_trinh_id", "vi_tri"],
            ["lo_trinh_dao_tao.id", "lo_trinh_dao_tao.position"],
            name="fk_internship_roadmap_position",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        CheckConstraint(
            "vi_tri IN ('BACKEND','FRONTEND','FULLSTACK','AI','BA','OTHER')",
            name="ck_internship_roadmaps_position",
        ),
    )
    internship_id: Mapped[uuid.UUID] = mapped_column(
        "dot_thuc_tap_id",
        UUID(as_uuid=True),
        ForeignKey("dot_thuc_tap.id", ondelete="CASCADE"),
        primary_key=True,
    )
    position: Mapped[str] = mapped_column("vi_tri", String(20), primary_key=True)
    roadmap_id: Mapped[uuid.UUID] = mapped_column("lo_trinh_id", UUID(as_uuid=True), nullable=False)
    internship: Mapped[Internship] = relationship("Internship", back_populates="roadmap_configs")
    roadmap: Mapped[Roadmap] = relationship("Roadmap", lazy="joined")


class InternshipMember(Base):
    __tablename__ = "thanh_vien_thuc_tap"
    __table_args__ = (
        CheckConstraint(
            "position IS NULL OR position IN ('BACKEND','FRONTEND','FULLSTACK','AI','BA','OTHER')",
            name="ck_internship_members_position",
        ),
        UniqueConstraint("thuc_tap_sinh_id", name="uq_internship_members_single_intern"),
        UniqueConstraint(
            "dot_thuc_tap_id", "thuc_tap_sinh_id", name="uq_internship_members_intern"
        ),
        CheckConstraint(
            "ngay_ket_thuc IS NULL OR ngay_bat_dau IS NULL OR ngay_ket_thuc >= ngay_bat_dau",
            name="ck_internship_members_dates",
        ),
        CheckConstraint(
            "status IN ('ACTIVE', 'EXTENDED', 'STOPPED', 'COMPLETED')",
            name="ck_internship_members_status",
        ),
        Index("ix_internship_members_internship_id", "dot_thuc_tap_id"),
        Index("ix_internship_members_intern_id", "thuc_tap_sinh_id"),
        Index("ix_internship_members_mentor_id", "nguoi_huong_dan_id"),
        Index("ix_internship_members_roadmap_id", "lo_trinh_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    internship_id: Mapped[uuid.UUID] = mapped_column(
        "dot_thuc_tap_id",
        UUID(as_uuid=True),
        ForeignKey("dot_thuc_tap.id", ondelete="CASCADE"),
        nullable=False,
    )
    intern_id: Mapped[uuid.UUID] = mapped_column(
        "thuc_tap_sinh_id",
        UUID(as_uuid=True),
        ForeignKey("nguoi_dung.id", ondelete="RESTRICT"),
        nullable=False,
    )
    mentor_id: Mapped[uuid.UUID | None] = mapped_column(
        "nguoi_huong_dan_id",
        UUID(as_uuid=True),
        ForeignKey("nguoi_dung.id", ondelete="SET NULL"),
        nullable=True,
    )
    roadmap_id: Mapped[uuid.UUID | None] = mapped_column(
        "lo_trinh_id",
        UUID(as_uuid=True),
        ForeignKey("lo_trinh_dao_tao.id", ondelete="SET NULL"),
        nullable=True,
    )
    position: Mapped[str | None] = mapped_column(String(20), nullable=True)
    start_date: Mapped[date | None] = mapped_column("ngay_bat_dau", Date, nullable=True)
    end_date: Mapped[date | None] = mapped_column("ngay_ket_thuc", Date, nullable=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="ACTIVE")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(UTC)
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(UTC)
    )

    intern: Mapped[User] = relationship("User", foreign_keys=[intern_id])
    mentor: Mapped[User | None] = relationship("User", foreign_keys=[mentor_id])
    internship: Mapped[Internship] = relationship(viewonly=True)

    @hybrid_property
    def effective_status(self) -> str:
        if self.status in ACTIVE_MEMBER_STATUSES:
            end_date = self.end_date or (self.internship.end_date if self.internship else None)
            if end_date is not None and end_date < internship_today():
                return InternshipMemberStatus.COMPLETED
        return self.status

    @effective_status.inplace.expression
    @classmethod
    def _effective_status_expression(cls):
        cohort_end_date = (
            select(Internship.end_date)
            .where(Internship.id == cls.internship_id)
            .correlate_except(Internship)
            .scalar_subquery()
        )
        return case(
            (
                cls.status.in_(ACTIVE_MEMBER_STATUSES)
                & (func.coalesce(cls.end_date, cohort_end_date) < internship_today()),
                InternshipMemberStatus.COMPLETED,
            ),
            else_=cls.status,
        )


class InternshipRequest(Base):
    __tablename__ = "yeu_cau_thuc_tap"
    __table_args__ = (
        CheckConstraint(
            "loai IN ('EXTEND', 'STOP', 'COMPLETE')", name="ck_internship_requests_type"
        ),
        CheckConstraint(
            "status IN ('PENDING', 'APPROVED', 'REJECTED')", name="ck_internship_requests_status"
        ),
        Index("ix_internship_requests_status", "status"),
        Index("ix_internship_requests_internship_member_id", "thanh_vien_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    internship_member_id: Mapped[uuid.UUID] = mapped_column(
        "thanh_vien_id",
        UUID(as_uuid=True),
        ForeignKey("thanh_vien_thuc_tap.id", ondelete="CASCADE"),
        nullable=False,
    )
    requested_by: Mapped[uuid.UUID] = mapped_column(
        "nguoi_yeu_cau_id",
        UUID(as_uuid=True),
        ForeignKey("nguoi_dung.id", ondelete="RESTRICT"),
        nullable=False,
    )
    type: Mapped[str] = mapped_column("loai", String(20), nullable=False)
    reason: Mapped[str] = mapped_column("ly_do", Text, nullable=False)
    requested_end_date: Mapped[date | None] = mapped_column(
        "ngay_ket_thuc_de_xuat", Date, nullable=True
    )
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="PENDING")
    reviewed_by: Mapped[uuid.UUID | None] = mapped_column(
        "nguoi_duyet_id",
        UUID(as_uuid=True),
        ForeignKey("nguoi_dung.id", ondelete="SET NULL"),
        nullable=True,
    )
    review_note: Mapped[str | None] = mapped_column("ghi_chu_duyet", Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(UTC)
    )
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class InternshipApplication(Base):
    __tablename__ = "don_dang_ky_thuc_tap"
    __table_args__ = (
        CheckConstraint(
            "position IS NULL OR position IN ('BACKEND','FRONTEND','FULLSTACK','AI','BA','OTHER')",
            name="ck_internship_applications_position",
        ),
        UniqueConstraint("dot_thuc_tap_id", "thuc_tap_sinh_id", name="uq_don_dang_ky_dot_intern"),
        CheckConstraint(
            "trang_thai IN ('PENDING', 'APPROVED', 'REJECTED')",
            name="ck_don_dang_ky_trang_thai",
        ),
        Index("ix_don_dang_ky_trang_thai", "trang_thai"),
        Index("ix_don_dang_ky_thuc_tap_sinh_id", "thuc_tap_sinh_id"),
        Index("ix_don_dang_ky_dot_thuc_tap_id", "dot_thuc_tap_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    internship_id: Mapped[uuid.UUID] = mapped_column(
        "dot_thuc_tap_id",
        UUID(as_uuid=True),
        ForeignKey("dot_thuc_tap.id", ondelete="CASCADE"),
        nullable=False,
    )
    intern_id: Mapped[uuid.UUID] = mapped_column(
        "thuc_tap_sinh_id",
        UUID(as_uuid=True),
        ForeignKey("nguoi_dung.id", ondelete="RESTRICT"),
        nullable=False,
    )
    status: Mapped[str] = mapped_column("trang_thai", String(20), nullable=False, default="PENDING")
    position: Mapped[str | None] = mapped_column(String(20), nullable=True)
    reason: Mapped[str | None] = mapped_column("ly_do", Text, nullable=True)
    reviewed_by: Mapped[uuid.UUID | None] = mapped_column(
        "nguoi_duyet_id",
        UUID(as_uuid=True),
        ForeignKey("nguoi_dung.id", ondelete="SET NULL"),
        nullable=True,
    )
    review_note: Mapped[str | None] = mapped_column("ghi_chu_duyet", Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        "ngay_tao",
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
    )
    reviewed_at: Mapped[datetime | None] = mapped_column(
        "ngay_duyet", DateTime(timezone=True), nullable=True
    )

    internship: Mapped[Internship] = relationship("Internship", foreign_keys=[internship_id])
    intern: Mapped[User] = relationship("User", foreign_keys=[intern_id])
    reviewer: Mapped[User | None] = relationship("User", foreign_keys=[reviewed_by])
