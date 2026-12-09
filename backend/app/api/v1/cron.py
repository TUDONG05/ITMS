import logging
from hmac import compare_digest

from fastapi import APIRouter, Depends, Header, HTTPException, status
from sqlalchemy.orm import Session

from app.core.settings import get_settings
from app.db.session import get_db
from app.services.task_reminder import send_overdue_task_reminders

router = APIRouter(prefix="/cron")
logger = logging.getLogger(__name__)


def require_cron_secret(authorization: str = Header(default="")) -> None:
    secret = get_settings().cron_secret
    if not secret or not compare_digest(authorization.encode(), f"Bearer {secret}".encode()):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Unauthorized")


@router.get(
    "/overdue-task-reminders",
    include_in_schema=False,
    dependencies=[Depends(require_cron_secret)],
)
def run_overdue_task_reminders(db: Session = Depends(get_db)) -> dict[str, int]:
    created = send_overdue_task_reminders(db)
    logger.info("Overdue task reminders created: %d", created)
    return {"created": created}
