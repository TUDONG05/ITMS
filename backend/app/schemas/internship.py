import uuid
from datetime import date, datetime
from typing import Literal

from pydantic import AliasChoices, ConfigDict, Field, model_validator

from app.models.enums import (
    InternshipMemberStatus,
    InternshipPosition,
    InternshipStatus,
    RequestType,
    UserRole,
)
from app.schemas.base import BaseSchema


class InternshipBase(BaseSchema):
    name: str = Field(..., max_length=200)
    description: str | None = None
    start_date: date
    end_date: date
    status: InternshipStatus = InternshipStatus.DRAFT
    roadmap_id: uuid.UUID | None = None

    @model_validator(mode="after")
    def check_dates(self) -> "InternshipBase":
        if self.end_date < self.start_date:
            raise ValueError("end_date must not be before start_date")
        return self


class InternshipCreate(InternshipBase):
    roadmap_ids: list[uuid.UUID] = Field(default_factory=list, max_length=6)


class InternshipUpdate(BaseSchema):
    roadmap_ids: list[uuid.UUID] | None = Field(None, max_length=6)
    name: str | None = Field(None, max_length=200)
    description: str | None = None
    start_date: date | None = None
    end_date: date | None = None
    status: InternshipStatus | None = None
    roadmap_id: uuid.UUID | None = None

    @model_validator(mode="after")
    def check_dates(self) -> "InternshipUpdate":
        if (
            self.start_date is not None
            and self.end_date is not None
            and self.end_date < self.start_date
        ):
            raise ValueError("end_date must not be before start_date")
        return self


class ConfiguredRoadmapRead(BaseSchema):
    id: uuid.UUID
    name: str
    status: str
    position: InternshipPosition


class InternshipRead(InternshipBase):
    status: InternshipStatus = Field(
        default=InternshipStatus.DRAFT, validation_alias=AliasChoices("effective_status", "status")
    )
    roadmap_ids: list[uuid.UUID] = Field(default_factory=list)
    roadmaps: list[ConfiguredRoadmapRead] = Field(default_factory=list)
    id: uuid.UUID
    created_by: uuid.UUID | None = None
    created_at: datetime
    updated_at: datetime
    members_count: int = 0


class InternshipDetailRead(InternshipRead):
    pass


class UserSummary(BaseSchema):
    id: uuid.UUID
    email: str
    full_name: str
    role: UserRole
    phone: str | None = None
    avatar_url: str | None = None


class InternshipMemberBase(BaseSchema):
    position: InternshipPosition | None = None
    internship_id: uuid.UUID
    intern_id: uuid.UUID
    mentor_id: uuid.UUID | None = None
    roadmap_id: uuid.UUID | None = None
    start_date: date | None = None
    end_date: date | None = None
    status: InternshipMemberStatus = InternshipMemberStatus.ACTIVE

    @model_validator(mode="after")
    def check_dates(self) -> "InternshipMemberBase":
        if (
            self.start_date is not None
            and self.end_date is not None
            and self.end_date < self.start_date
        ):
            raise ValueError("end_date must not be before start_date")
        return self


class InternshipMemberCreate(BaseSchema):
    intern_id: uuid.UUID
    mentor_id: uuid.UUID | None = None
    roadmap_id: uuid.UUID | None = None
    start_date: date | None = None
    end_date: date | None = None
    status: InternshipMemberStatus = InternshipMemberStatus.ACTIVE

    @model_validator(mode="after")
    def check_dates(self) -> "InternshipMemberCreate":
        if (
            self.start_date is not None
            and self.end_date is not None
            and self.end_date < self.start_date
        ):
            raise ValueError("end_date must not be before start_date")
        return self


class InternshipMemberRead(InternshipMemberBase):
    status: InternshipMemberStatus = Field(
        default=InternshipMemberStatus.ACTIVE,
        validation_alias=AliasChoices("effective_status", "status"),
    )
    id: uuid.UUID
    created_at: datetime
    updated_at: datetime


class InternshipMemberDetailRead(InternshipMemberRead):
    intern: UserSummary
    mentor: UserSummary | None = None


class MembershipInternshipRead(InternshipBase):
    status: InternshipStatus = Field(
        default=InternshipStatus.DRAFT, validation_alias=AliasChoices("effective_status", "status")
    )
    roadmap_ids: list[uuid.UUID] = Field(default_factory=list)
    roadmaps: list[ConfiguredRoadmapRead] = Field(default_factory=list)
    id: uuid.UUID
    created_by: uuid.UUID | None = None
    created_at: datetime
    updated_at: datetime


class MyInternshipMembershipRead(InternshipMemberRead):
    internship: MembershipInternshipRead
    mentor: UserSummary | None = None


class MentorAssignRequest(BaseSchema):
    mentor_id: uuid.UUID | None = None


class InternshipMemberUpdate(BaseSchema):
    model_config = ConfigDict(from_attributes=True, extra="forbid")
    mentor_id: uuid.UUID | None = None
    roadmap_id: uuid.UUID | None = None
    start_date: date | None = None
    end_date: date | None = None
    status: InternshipMemberStatus | None = None

    @model_validator(mode="after")
    def check_dates(self) -> "InternshipMemberUpdate":
        if (
            self.start_date is not None
            and self.end_date is not None
            and self.end_date < self.start_date
        ):
            raise ValueError("end_date must not be before start_date")
        return self


class InternshipRequestReview(BaseSchema):
    status: str  # "APPROVED" hoặc "REJECTED"
    review_note: str | None = None


class InternshipProposalCreate(BaseSchema):
    member_id: uuid.UUID
    type: str  # EXTEND | STOP | TERMINATE
    reason: str = Field(..., min_length=1, max_length=1000)
    requested_end_date: date | None = None

    @model_validator(mode="after")
    def validate_proposal(self) -> "InternshipProposalCreate":
        raw_type = str(self.type).strip().upper()
        if raw_type == "TERMINATE":
            self.type = RequestType.STOP
        elif raw_type in ("EXTEND", "STOP"):
            self.type = RequestType(raw_type)
        else:
            raise ValueError("Chỉ có thể gửi đề xuất gia hạn hoặc dừng thực tập.")

        if self.type == RequestType.EXTEND and not self.requested_end_date:
            raise ValueError("Ngày kết thúc đề xuất là bắt buộc khi yêu cầu gia hạn (EXTEND).")
        return self


class InternshipStatusHistoryItem(BaseSchema):
    id: uuid.UUID
    action: str  # INITIAL | EXTEND | STOP | COMPLETE
    from_status: str | None = None
    to_status: str
    requested_by_name: str | None = None
    reviewed_by_name: str | None = None
    changed_at: datetime
    reason: str | None = None
    review_note: str | None = None
    proposal_status: str | None = None  # PENDING | APPROVED | REJECTED
    requested_end_date: date | None = None


class InternshipRequestRead(BaseSchema):
    id: uuid.UUID
    internship_member_id: uuid.UUID
    requested_by: uuid.UUID
    type: str  # EXTEND | STOP | COMPLETE
    reason: str
    requested_end_date: date | None = None
    status: str  # PENDING | APPROVED | REJECTED
    reviewed_by: uuid.UUID | None = None
    review_note: str | None = None
    created_at: datetime
    reviewed_at: datetime | None = None
    intern_id: uuid.UUID | None = None
    intern_name: str | None = None
    intern_email: str | None = None
    mentor_name: str | None = None
    internship_id: uuid.UUID | None = None
    internship_name: str | None = None


class InternshipApplicationCreate(BaseSchema):
    position: InternshipPosition
    reason: str | None = Field(
        None, max_length=2000, description="Lý do / nguyện vọng đăng ký thực tập (tùy chọn)"
    )


class InternshipApplicationReview(BaseSchema):
    status: Literal["APPROVED", "REJECTED"]
    review_note: str | None = Field(
        None, max_length=2000, description="Ghi chú duyệt hoặc lý do từ chối"
    )


class InternshipApplicationRead(BaseSchema):
    position: InternshipPosition | None = None
    id: uuid.UUID
    internship_id: uuid.UUID
    intern_id: uuid.UUID
    status: str
    reason: str | None = None
    reviewed_by: uuid.UUID | None = None
    review_note: str | None = None
    created_at: datetime
    reviewed_at: datetime | None = None
    internship_name: str | None = None
    intern_name: str | None = None
    intern_email: str | None = None
    reviewer_name: str | None = None


class BatchReviewPayload(BaseSchema):
    ids: list[uuid.UUID]
    status: Literal["APPROVED", "REJECTED"]
    review_note: str | None = Field(None, max_length=2000)


class BatchResult(BaseSchema):
    processed_count: int
    message: str
