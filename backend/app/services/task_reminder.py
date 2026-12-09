from datetime import UTC, datetime, timedelta, timezone
from uuid import NAMESPACE_URL, uuid5

from sqlalchemy import and_, or_, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.models.enums import UserRole, UserStatus
from app.models.interaction import Notification
from app.models.internship import ACTIVE_MEMBER_STATUSES, InternshipMember
from app.models.task import Task, TaskAssignee, TaskSubmission
from app.models.user import User

VIETNAM_TIME = timezone(timedelta(hours=7))


def send_overdue_task_reminders(db: Session, now: datetime | None = None) -> int:
    now = now or datetime.now(UTC)
    reminder_date = now.astimezone(VIETNAM_TIME).date()

    has_submission = (
        select(TaskSubmission.id)
        .where(
            TaskSubmission.task_id == Task.id,
            or_(
                and_(
                    Task.assignment_mode == "GROUP", TaskSubmission.internship_member_id.is_(None)
                ),
                and_(
                    Task.assignment_mode == "INDIVIDUAL",
                    TaskSubmission.internship_member_id == TaskAssignee.internship_member_id,
                ),
            ),
        )
        .exists()
    )
    eligible = (
        select(Task.id, Task.title, Task.deadline, Task.created_by, InternshipMember.intern_id)
        .select_from(Task)
        .join(TaskAssignee, TaskAssignee.task_id == Task.id)
        .join(InternshipMember, InternshipMember.id == TaskAssignee.internship_member_id)
        .join(User, User.id == InternshipMember.intern_id)
        .where(
            Task.deadline < now,
            Task.status.not_in(("COMPLETED", "CANCELLED")),
            TaskAssignee.status.not_in(("COMPLETED", "CANCELLED")),
            InternshipMember.effective_status.in_(ACTIVE_MEMBER_STATUSES),
            User.role == UserRole.INTERN,
            User.status == UserStatus.ACTIVE,
            ~has_submission,
        )
    )

    # Task changes and submissions take the same row lock. Recheck eligibility
    # after taking it in case a change committed while the reminder job waited.
    task_ids = db.scalars(
        select(Task.id)
        .where(Task.id.in_(eligible.with_only_columns(Task.id)))
        .order_by(Task.id)
        .with_for_update()
    ).all()
    reminders = []
    if task_ids:
        for task_id, title, deadline, creator_id, intern_id in db.execute(
            eligible.where(Task.id.in_(task_ids))
        ):
            local_deadline = deadline.astimezone(VIETNAM_TIME).strftime("%H:%M %d/%m/%Y")
            reminder_key = f"itms:overdue-task:{task_id}:{intern_id}:{reminder_date}"
            reminders.append(
                {
                    "id": uuid5(NAMESPACE_URL, reminder_key),
                    "title": "Nhắc nộp công việc quá hạn",
                    "content": (
                        f'Hệ thống nhắc bạn chưa nộp công việc "{title}". '
                        f"Hạn nộp là {local_deadline} (giờ Việt Nam). "
                        "Vui lòng mở mục Task của tôi để nộp bài."
                    ),
                    "target_type": "USER",
                    "target_data": [str(intern_id)],
                    "created_by": creator_id,
                    "created_at": now,
                }
            )

    inserted = []
    if reminders:
        statement = (
            insert(Notification)
            .on_conflict_do_nothing(index_elements=[Notification.id])
            .returning(Notification.id)
        )
        inserted = db.scalars(statement, reminders).all()
    db.commit()
    return len(inserted)
