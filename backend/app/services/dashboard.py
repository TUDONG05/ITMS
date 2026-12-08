from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy import and_, func
from sqlalchemy.orm import Query, Session

from app.models.document import DOCUMENT_FILE_FORMATS, Document
from app.models.enums import InternshipStatus, UserRole, UserStatus
from app.models.evaluation import Evaluation
from app.models.exam import Quiz, QuizAttempt
from app.models.internship import (
    ACTIVE_MEMBER_STATUSES,
    Internship,
    InternshipApplication,
    InternshipMember,
    InternshipRoadmap,
)
from app.models.roadmap import LearningContent, LearningProgress, Phase, Roadmap
from app.models.task import Task, TaskAssignee, task_status_for_members
from app.models.user import User
from app.schemas.dashboard import (
    DashboardMetricRead,
    DashboardProgressRead,
    DashboardRead,
    DashboardRecentItemRead,
    DashboardTaskBreakdownRead,
)

OPEN_TASK_STATUSES = ("TODO", "SUBMITTED", "REVISION_REQUIRED")


class DashboardService:
    @staticmethod
    def build(
        db: Session, current_user: User, internship_id: uuid.UUID | None = None
    ) -> DashboardRead:
        if current_user.role == UserRole.ADMIN:
            return DashboardService._build_admin(db, internship_id)
        members = db.query(InternshipMember)
        if current_user.role == UserRole.MENTOR:
            return DashboardService._build_mentor(
                db, members.filter(InternshipMember.mentor_id == current_user.id)
            )
        return DashboardService._build_intern(
            db, members.filter(InternshipMember.intern_id == current_user.id)
        )

    @staticmethod
    def _build_admin(db: Session, internship_id: uuid.UUID | None) -> DashboardRead:
        internships = db.query(Internship)
        if internship_id is not None:
            internship = db.get(Internship, internship_id)
            if internship is None:
                raise LookupError("Internship not found")
            internships = internships.filter(Internship.id == internship.id)
        members = db.query(InternshipMember).filter(
            InternshipMember.internship_id.in_(internships.with_entities(Internship.id))
        )
        member_ids = members.with_entities(InternshipMember.id)
        active_members = members.filter(
            InternshipMember.effective_status.in_(ACTIVE_MEMBER_STATUSES)
        )
        tasks = DashboardService._tasks(db, member_ids)
        metrics = [
            DashboardMetricRead(
                key="active_interns",
                label="Thực tập sinh đang hoạt động",
                value=DashboardService._active_user_count(
                    active_members, InternshipMember.intern_id
                ),
            ),
            DashboardMetricRead(
                key="active_mentors",
                label="Mentor đang phụ trách",
                value=DashboardService._active_user_count(
                    active_members, InternshipMember.mentor_id
                ),
            ),
            DashboardMetricRead(
                key="ongoing_internships",
                label="Đợt thực tập đang diễn ra",
                value=internships.filter(
                    Internship.effective_status.in_(
                        (InternshipStatus.OPEN, InternshipStatus.ONGOING)
                    )
                ).count(),
            ),
            DashboardMetricRead(
                key="pending_requests",
                label="Đơn đăng ký chờ duyệt",
                value=db.query(InternshipApplication)
                .filter(
                    InternshipApplication.internship_id.in_(
                        internships.with_entities(Internship.id)
                    ),
                    InternshipApplication.status == "PENDING",
                )
                .count(),
            ),
            DashboardMetricRead(
                key="total_roadmaps", label="Lộ trình", value=db.query(Roadmap).count()
            ),
            DashboardMetricRead(
                key="total_documents",
                label="Số lượng tài liệu",
                value=db.query(Document).filter(Document.format.in_(DOCUMENT_FILE_FORMATS)).count(),
            ),
            DashboardMetricRead(key="total_tasks", label="Tổng task", value=tasks.count()),
            DashboardMetricRead(
                key="published_evaluations",
                label="Đánh giá đã công bố",
                value=db.query(Evaluation)
                .filter(
                    Evaluation.internship_member_id.in_(member_ids),
                    Evaluation.status == "PUBLISHED",
                )
                .count(),
            ),
        ]
        return DashboardRead(
            role=UserRole.ADMIN,
            metrics=metrics,
            task_breakdown=DashboardService._task_breakdown(tasks),
            progress=DashboardService._progress(db, member_ids),
            recent_items=DashboardService._recent_tasks(tasks),
        )

    @staticmethod
    def _build_mentor(db: Session, members: Query[InternshipMember]) -> DashboardRead:
        member_ids = members.with_entities(InternshipMember.id)
        active_members = members.filter(
            InternshipMember.effective_status.in_(ACTIVE_MEMBER_STATUSES)
        )
        tasks = DashboardService._tasks(db, member_ids)
        metrics = [
            DashboardMetricRead(
                key="assigned_interns", label="Intern phụ trách", value=active_members.count()
            ),
            DashboardMetricRead(key="cohort_tasks", label="Task của Intern", value=tasks.count()),
            DashboardMetricRead(
                key="pending_reviews",
                label="Bài nộp chờ review",
                value=tasks.filter(Task.status == "SUBMITTED").count(),
            ),
            DashboardMetricRead(
                key="pending_quiz_gradings",
                label="Bài kiểm tra chờ chấm",
                value=db.query(QuizAttempt)
                .filter(
                    QuizAttempt.internship_member_id.in_(member_ids),
                    QuizAttempt.submitted_at.is_not(None),
                    QuizAttempt.grading_status == "PENDING_GRADING",
                )
                .count(),
            ),
            DashboardMetricRead(
                key="draft_evaluations",
                label="Đánh giá cần hoàn tất",
                value=db.query(Evaluation)
                .filter(
                    Evaluation.internship_member_id.in_(member_ids), Evaluation.status == "DRAFT"
                )
                .count(),
            ),
        ]
        return DashboardRead(
            role=UserRole.MENTOR,
            metrics=metrics,
            task_breakdown=DashboardService._task_breakdown(tasks),
            progress=DashboardService._progress(db, member_ids),
            recent_items=DashboardService._recent_tasks(tasks),
        )

    @staticmethod
    def _build_intern(db: Session, members: Query[InternshipMember]) -> DashboardRead:
        member_ids = members.with_entities(InternshipMember.id)
        active_members = members.filter(
            InternshipMember.effective_status.in_(ACTIVE_MEMBER_STATUSES)
        )
        # Tasks of closed internships stay in the task history, not in the live overview.
        active_member_ids = active_members.with_entities(InternshipMember.id)
        tasks = DashboardService._tasks(db, active_member_ids)
        status_column = task_status_for_members(active_member_ids)
        completed_quizzes = DashboardService._current_roadmap_rows(
            db.query(QuizAttempt).join(Quiz, Quiz.id == QuizAttempt.quiz_id),
            Quiz.phase_id,
            QuizAttempt.internship_member_id,
        ).filter(
            QuizAttempt.internship_member_id.in_(member_ids),
            QuizAttempt.submitted_at.is_not(None),
        )
        latest_score = (
            db.query(Evaluation.total_score)
            .filter(
                Evaluation.internship_member_id.in_(member_ids),
                Evaluation.status == "PUBLISHED",
                Evaluation.total_score.is_not(None),
            )
            .order_by(Evaluation.published_at.desc())
            .first()
        )
        metrics = [
            DashboardMetricRead(
                key="active_memberships",
                label="Đợt thực tập đang tham gia",
                value=active_members.count(),
            ),
            DashboardMetricRead(key="assigned_tasks", label="Task được giao", value=tasks.count()),
            DashboardMetricRead(
                key="unsubmitted_tasks",
                label="Task chưa nộp",
                value=tasks.filter(status_column == "TODO").count(),
            ),
            DashboardMetricRead(
                key="tasks_needing_action",
                label="Task cần xử lý",
                value=tasks.filter(status_column.in_(("SUBMITTED", "REVISION_REQUIRED"))).count(),
            ),
            DashboardMetricRead(
                key="completed_quizzes",
                label="Quiz đã hoàn thành",
                value=completed_quizzes.count(),
            ),
            DashboardMetricRead(
                key="latest_evaluation_score",
                label="Điểm đánh giá gần nhất",
                value=round(float(latest_score[0]), 2)
                if latest_score and latest_score[0] is not None
                else "—",
            ),
        ]
        return DashboardRead(
            role=UserRole.INTERN,
            metrics=metrics,
            task_breakdown=DashboardService._task_breakdown(tasks, status_column),
            progress=DashboardService._progress(db, member_ids, current_roadmap_only=True),
            recent_items=DashboardService._recent_tasks(tasks, status_column),
        )

    @staticmethod
    def _active_user_count(members: Query[InternshipMember], user_column) -> int:
        return (
            members.join(User, User.id == user_column)
            .filter(User.status == UserStatus.ACTIVE, user_column.is_not(None))
            .with_entities(func.count(func.distinct(user_column)))
            .scalar()
            or 0
        )

    @staticmethod
    def _tasks(db: Session, member_ids) -> Query[Task]:
        return db.query(Task).filter(
            Task.assignees.any(TaskAssignee.internship_member_id.in_(member_ids))
        )

    @staticmethod
    def _task_breakdown(
        tasks: Query[Task], status_column=Task.status
    ) -> DashboardTaskBreakdownRead:
        statuses = ("TODO", "SUBMITTED", "REVISION_REQUIRED", "COMPLETED")
        counts = {status: 0 for status in statuses}
        for status, count in tasks.with_entities(status_column, func.count(Task.id)).group_by(
            status_column
        ):
            if status in counts:
                counts[status] = count
        overdue = tasks.filter(
            status_column.in_(OPEN_TASK_STATUSES),
            Task.deadline.is_not(None),
            Task.deadline < datetime.now(UTC),
        ).count()
        return DashboardTaskBreakdownRead(
            todo=counts["TODO"],
            submitted=counts["SUBMITTED"],
            revision_required=counts["REVISION_REQUIRED"],
            completed=counts["COMPLETED"],
            overdue=overdue,
        )

    @staticmethod
    def _current_roadmap_rows(query: Query, phase_id_column, member_id_column) -> Query:
        return (
            query.join(Phase, Phase.id == phase_id_column)
            .join(InternshipMember, InternshipMember.id == member_id_column)
            .join(Roadmap, Roadmap.id == Phase.roadmap_id)
            .join(
                InternshipRoadmap,
                and_(
                    InternshipRoadmap.internship_id == InternshipMember.internship_id,
                    InternshipRoadmap.position == InternshipMember.position,
                    InternshipRoadmap.roadmap_id == Roadmap.id,
                ),
            )
            .filter(
                Roadmap.id == InternshipMember.roadmap_id,
                Roadmap.position == InternshipMember.position,
                Roadmap.status == "ACTIVE",
                InternshipMember.status.in_(ACTIVE_MEMBER_STATUSES),
            )
        )

    @staticmethod
    def _progress(
        db: Session, member_ids, *, current_roadmap_only: bool = False
    ) -> DashboardProgressRead | None:
        progress = db.query(LearningProgress).filter(
            LearningProgress.internship_member_id.in_(member_ids)
        )
        if current_roadmap_only:
            progress = DashboardService._current_roadmap_rows(
                progress.join(LearningContent, LearningContent.id == LearningProgress.content_id),
                LearningContent.phase_id,
                LearningProgress.internship_member_id,
            )
        total = progress.count()
        if total == 0:
            return None
        completed = progress.filter(LearningProgress.status == "COMPLETED").count()
        return DashboardProgressRead(
            percent=round(completed / total * 100, 2),
            completed=completed,
            total=total,
        )

    @staticmethod
    def _recent_tasks(
        tasks: Query[Task], status_column=Task.status
    ) -> list[DashboardRecentItemRead]:
        rows = (
            tasks.with_entities(Task, status_column)
            .order_by(Task.deadline.asc().nulls_last(), Task.created_at.desc())
            .limit(5)
            .all()
        )
        return [
            DashboardRecentItemRead(
                title=task.title,
                subtitle=f"Ưu tiên: {task.priority}" if task.priority else None,
                status=effective_status,
                due_at=task.deadline,
            )
            for task, effective_status in rows
        ]
