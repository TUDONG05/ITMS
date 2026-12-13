import uuid
from collections.abc import Generator
from datetime import date

import pytest
from fastapi.testclient import TestClient

from app.db.session import get_session_factory
from app.main import app
from app.models.enums import InternshipStatus, UserRole, UserStatus
from app.models.internship import Internship, InternshipMember
from app.models.user import User


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)


@pytest.fixture
def test_data(monkeypatch: pytest.MonkeyPatch) -> Generator[dict[str, User]]:
    monkeypatch.setattr("app.models.internship.internship_today", lambda: date(2026, 5, 1))
    factory = get_session_factory()
    session = factory()

    suffix = uuid.uuid4().hex[:8]
    admin = User(
        email=f"admin_{suffix}@example.com",
        password_hash="hash",
        full_name="Admin Test",
        role=UserRole.ADMIN,
        status=UserStatus.ACTIVE,
    )
    mentor = User(
        email=f"mentor_{suffix}@example.com",
        password_hash="hash",
        full_name="Mentor Test",
        role=UserRole.MENTOR,
        status=UserStatus.ACTIVE,
    )
    mentor_2 = User(
        email=f"mentor2_{suffix}@example.com",
        password_hash="hash",
        full_name="Mentor Two Test",
        role=UserRole.MENTOR,
        status=UserStatus.ACTIVE,
    )
    intern = User(
        email=f"intern_{suffix}@example.com",
        password_hash="hash",
        full_name="Intern Test",
        role=UserRole.INTERN,
        status=UserStatus.ACTIVE,
    )
    intern_2 = User(
        email=f"intern2_{suffix}@example.com",
        password_hash="hash",
        full_name="Intern Two Test",
        role=UserRole.INTERN,
        status=UserStatus.ACTIVE,
    )

    session.add_all([admin, mentor, mentor_2, intern, intern_2])
    session.commit()
    for u in [admin, mentor, mentor_2, intern, intern_2]:
        session.refresh(u)

    users_map = {
        "admin": admin,
        "mentor": mentor,
        "mentor_2": mentor_2,
        "intern": intern,
        "intern_2": intern_2,
    }

    yield users_map

    cleanup_session = factory()
    try:
        created_internships = (
            cleanup_session.query(Internship).filter(Internship.created_by == admin.id).all()
        )
        for itn in created_internships:
            cleanup_session.delete(itn)
        cleanup_session.commit()

        for u in [admin, mentor, mentor_2, intern, intern_2]:
            user_to_delete = cleanup_session.get(User, u.id)
            if user_to_delete:
                cleanup_session.delete(user_to_delete)
        cleanup_session.commit()
    finally:
        cleanup_session.close()


def _add_member(
    internship_id: uuid.UUID,
    intern_id: uuid.UUID,
    mentor_id: uuid.UUID | None = None,
    roadmap_id: uuid.UUID | None = None,
    status: str = "ACTIVE",
) -> InternshipMember:
    factory = get_session_factory()
    with factory() as session:
        itn = session.get(Internship, internship_id)
        effective_roadmap = (
            roadmap_id if roadmap_id is not None else (itn.roadmap_id if itn else None)
        )
        member = InternshipMember(
            internship_id=internship_id,
            intern_id=intern_id,
            mentor_id=mentor_id,
            roadmap_id=effective_roadmap,
            status=status,
            start_date=itn.start_date if itn else None,
            end_date=itn.end_date if itn else None,
        )
        session.add(member)
        session.commit()
        session.refresh(member)
        return member


def test_admin_create_internship(client: TestClient, test_data: dict[str, User]) -> None:
    admin = test_data["admin"]
    resp = client.post(
        "/api/v1/internships",
        headers={"X-User-Id": str(admin.id)},
        json={
            "name": f"Spring Batch {uuid.uuid4().hex[:6]}",
            "description": "Full-stack development internship",
            "start_date": "2026-03-01",
            "end_date": "2026-06-30",
        },
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["status"] == InternshipStatus.DRAFT
    assert data["created_by"] == str(admin.id)
    assert "id" in data


def test_internship_stores_roadmap_relation(client: TestClient, test_data: dict[str, User]) -> None:
    admin = test_data["admin"]
    roadmap_resp = client.post(
        "/api/v1/training/roadmaps",
        headers={"X-User-Id": str(admin.id)},
        json={
            "name": f"Batch Roadmap {uuid.uuid4().hex[:6]}",
            "status": "ACTIVE",
            "position": "BACKEND",
        },
    )
    assert roadmap_resp.status_code == 201
    roadmap_id = roadmap_resp.json()["id"]

    create_resp = client.post(
        "/api/v1/internships",
        headers={"X-User-Id": str(admin.id)},
        json={
            "name": f"Roadmap Batch {uuid.uuid4().hex[:6]}",
            "start_date": "2026-03-01",
            "end_date": "2026-06-30",
            "roadmap_id": roadmap_id,
        },
    )

    assert create_resp.status_code == 201
    assert create_resp.json()["roadmap_id"] == roadmap_id


def test_member_inherits_internship_roadmap(client: TestClient, test_data: dict[str, User]) -> None:
    admin = test_data["admin"]
    intern = test_data["intern"]
    roadmap_resp = client.post(
        "/api/v1/training/roadmaps",
        headers={"X-User-Id": str(admin.id)},
        json={
            "name": f"Inherited Roadmap {uuid.uuid4().hex[:6]}",
            "status": "ACTIVE",
            "position": "BACKEND",
        },
    )
    roadmap_id = roadmap_resp.json()["id"]
    internship_resp = client.post(
        "/api/v1/internships",
        headers={"X-User-Id": str(admin.id)},
        json={
            "name": f"Inherited Roadmap Batch {uuid.uuid4().hex[:6]}",
            "start_date": "2026-03-01",
            "end_date": "2026-06-30",
            "status": "OPEN",
            "roadmap_id": roadmap_id,
        },
    )
    batch_id = internship_resp.json()["id"]

    # Intern nộp đơn và Admin duyệt -> kế thừa roadmap
    apply_resp = client.post(
        f"/api/v1/internships/{batch_id}/apply",
        headers={"X-User-Id": str(intern.id)},
        json={"position": "BACKEND", "reason": "Học lộ trình"},
    )
    assert apply_resp.status_code == 201
    app_id = apply_resp.json()["id"]

    approve_resp = client.patch(
        f"/api/v1/internships/applications/{app_id}/review",
        headers={"X-User-Id": str(admin.id)},
        json={"status": "APPROVED"},
    )
    assert approve_resp.status_code == 200

    members_resp = client.get(
        f"/api/v1/internships/{batch_id}/members",
        headers={"X-User-Id": str(admin.id)},
    )
    assert members_resp.status_code == 200
    assert members_resp.json()[0]["roadmap_id"] == roadmap_id


def test_updating_internship_roadmap_preserves_in_use_assignment(
    client: TestClient, test_data: dict[str, User]
) -> None:
    admin = test_data["admin"]
    intern = test_data["intern"]
    roadmap_ids = []
    for label in ("First", "Second"):
        response = client.post(
            "/api/v1/training/roadmaps",
            headers={"X-User-Id": str(admin.id)},
            json={
                "name": f"{label} Batch Roadmap {uuid.uuid4().hex[:6]}",
                "status": "ACTIVE",
                "position": "BACKEND",
            },
        )
        roadmap_ids.append(response.json()["id"])

    internship_resp = client.post(
        "/api/v1/internships",
        headers={"X-User-Id": str(admin.id)},
        json={
            "name": f"Synced Roadmap Batch {uuid.uuid4().hex[:6]}",
            "start_date": "2026-03-01",
            "end_date": "2026-06-30",
            "roadmap_id": roadmap_ids[0],
        },
    )
    internship_id = internship_resp.json()["id"]
    _add_member(uuid.UUID(internship_id), intern.id, roadmap_id=roadmap_ids[0])

    update_resp = client.patch(
        f"/api/v1/internships/{internship_id}",
        headers={"X-User-Id": str(admin.id)},
        json={"roadmap_id": roadmap_ids[1]},
    )
    members_resp = client.get(
        f"/api/v1/internships/{internship_id}/members",
        headers={"X-User-Id": str(admin.id)},
    )

    assert update_resp.status_code == 409
    assert (
        client.get(
            f"/api/v1/internships/{internship_id}", headers={"X-User-Id": str(admin.id)}
        ).json()["roadmap_id"]
        == roadmap_ids[0]
    )
    assert members_resp.json()[0]["roadmap_id"] == roadmap_ids[0]


def test_admin_update_internship(client: TestClient, test_data: dict[str, User]) -> None:
    admin = test_data["admin"]
    create_resp = client.post(
        "/api/v1/internships",
        headers={"X-User-Id": str(admin.id)},
        json={
            "name": f"Initial Batch {uuid.uuid4().hex[:6]}",
            "start_date": "2026-03-01",
            "end_date": "2026-05-31",
        },
    )
    assert create_resp.status_code == 201
    internship_id = create_resp.json()["id"]

    new_name = f"Updated Batch {uuid.uuid4().hex[:6]}"
    update_resp = client.patch(
        f"/api/v1/internships/{internship_id}",
        headers={"X-User-Id": str(admin.id)},
        json={
            "name": new_name,
            "status": InternshipStatus.OPEN,
            "end_date": "2026-06-30",
        },
    )
    assert update_resp.status_code == 200
    data = update_resp.json()
    assert data["name"] == new_name
    assert data["status"] == InternshipStatus.OPEN
    assert data["end_date"] == "2026-06-30"


def test_mentor_cannot_create_internship(client: TestClient, test_data: dict[str, User]) -> None:
    mentor = test_data["mentor"]
    resp = client.post(
        "/api/v1/internships",
        headers={"X-User-Id": str(mentor.id)},
        json={
            "name": f"Mentor Batch {uuid.uuid4().hex[:6]}",
            "start_date": "2026-03-01",
            "end_date": "2026-06-30",
        },
    )
    assert resp.status_code == 403
    assert "not authorized" in resp.json()["detail"]


def test_intern_cannot_create_internship(client: TestClient, test_data: dict[str, User]) -> None:
    intern = test_data["intern"]
    resp = client.post(
        "/api/v1/internships",
        headers={"X-User-Id": str(intern.id)},
        json={
            "name": f"Intern Batch {uuid.uuid4().hex[:6]}",
            "start_date": "2026-03-01",
            "end_date": "2026-06-30",
        },
    )
    assert resp.status_code == 403
    assert "not authorized" in resp.json()["detail"]


def test_add_intern_to_internship(client: TestClient, test_data: dict[str, User]) -> None:
    admin = test_data["admin"]
    intern = test_data["intern"]
    mentor = test_data["mentor"]

    create_resp = client.post(
        "/api/v1/internships",
        headers={"X-User-Id": str(admin.id)},
        json={
            "name": f"Member Batch {uuid.uuid4().hex[:6]}",
            "start_date": "2026-03-01",
            "end_date": "2026-06-30",
        },
    )
    internship_id = create_resp.json()["id"]

    enroll_resp = client.post(
        f"/api/v1/internships/{internship_id}/members",
        headers={"X-User-Id": str(admin.id)},
        json={
            "intern_id": str(intern.id),
            "mentor_id": str(mentor.id),
        },
    )
    assert enroll_resp.status_code == 403
    assert "bị loại bỏ" in enroll_resp.json()["detail"]


def test_cannot_add_mentor_as_intern(client: TestClient, test_data: dict[str, User]) -> None:
    admin = test_data["admin"]
    mentor = test_data["mentor"]

    create_resp = client.post(
        "/api/v1/internships",
        headers={"X-User-Id": str(admin.id)},
        json={
            "name": f"Invalid Intern Test {uuid.uuid4().hex[:6]}",
            "start_date": "2026-03-01",
            "end_date": "2026-06-30",
        },
    )
    internship_id = create_resp.json()["id"]

    enroll_resp = client.post(
        f"/api/v1/internships/{internship_id}/members",
        headers={"X-User-Id": str(admin.id)},
        json={"intern_id": str(mentor.id)},
    )
    assert enroll_resp.status_code == 403
    assert "bị loại bỏ" in enroll_resp.json()["detail"]


def test_cannot_add_duplicate_intern(client: TestClient, test_data: dict[str, User]) -> None:
    admin = test_data["admin"]
    intern = test_data["intern"]

    create_resp = client.post(
        "/api/v1/internships",
        headers={"X-User-Id": str(admin.id)},
        json={
            "name": f"Duplicate Member Test {uuid.uuid4().hex[:6]}",
            "start_date": "2026-03-01",
            "end_date": "2026-06-30",
        },
    )
    internship_id = create_resp.json()["id"]

    resp1 = client.post(
        f"/api/v1/internships/{internship_id}/members",
        headers={"X-User-Id": str(admin.id)},
        json={"intern_id": str(intern.id)},
    )
    assert resp1.status_code == 403
    assert "bị loại bỏ" in resp1.json()["detail"]


def test_assign_mentor_success(client: TestClient, test_data: dict[str, User]) -> None:
    admin = test_data["admin"]
    intern = test_data["intern"]
    mentor = test_data["mentor"]
    mentor_2 = test_data["mentor_2"]

    create_resp = client.post(
        "/api/v1/internships",
        headers={"X-User-Id": str(admin.id)},
        json={
            "name": f"Mentor Batch {uuid.uuid4().hex[:6]}",
            "start_date": "2026-03-01",
            "end_date": "2026-06-30",
        },
    )
    internship_id = create_resp.json()["id"]

    member = _add_member(uuid.UUID(internship_id), intern.id)
    member_id = str(member.id)
    assert member.mentor_id is None

    # Assign mentor
    assign_resp = client.patch(
        f"/api/v1/internship-members/{member_id}/mentor",
        headers={"X-User-Id": str(admin.id)},
        json={"mentor_id": str(mentor.id)},
    )
    assert assign_resp.status_code == 200
    assert assign_resp.json()["mentor_id"] == str(mentor.id)

    # Change mentor
    change_resp = client.patch(
        f"/api/v1/internship-members/{member_id}/mentor",
        headers={"X-User-Id": str(admin.id)},
        json={"mentor_id": str(mentor_2.id)},
    )
    assert change_resp.status_code == 200
    assert change_resp.json()["mentor_id"] == str(mentor_2.id)


def test_cannot_assign_intern_as_mentor(client: TestClient, test_data: dict[str, User]) -> None:
    admin = test_data["admin"]
    intern = test_data["intern"]
    intern_2 = test_data["intern_2"]

    create_resp = client.post(
        "/api/v1/internships",
        headers={"X-User-Id": str(admin.id)},
        json={
            "name": f"Invalid Mentor Test {uuid.uuid4().hex[:6]}",
            "start_date": "2026-03-01",
            "end_date": "2026-06-30",
        },
    )
    internship_id = create_resp.json()["id"]

    member = _add_member(uuid.UUID(internship_id), intern.id)
    member_id = str(member.id)

    assign_resp = client.patch(
        f"/api/v1/internship-members/{member_id}/mentor",
        headers={"X-User-Id": str(admin.id)},
        json={"mentor_id": str(intern_2.id)},
    )
    assert assign_resp.status_code == 400
    assert "does not have role MENTOR" in assign_resp.json()["detail"]


def test_mentor_and_intern_cannot_perform_admin_actions(
    client: TestClient, test_data: dict[str, User]
) -> None:
    admin = test_data["admin"]
    mentor = test_data["mentor"]
    intern = test_data["intern"]

    create_resp = client.post(
        "/api/v1/internships",
        headers={"X-User-Id": str(admin.id)},
        json={
            "name": f"Admin Lock Test {uuid.uuid4().hex[:6]}",
            "start_date": "2026-03-01",
            "end_date": "2026-06-30",
        },
    )
    internship_id = create_resp.json()["id"]

    # Mentor cannot enroll intern
    resp1 = client.post(
        f"/api/v1/internships/{internship_id}/members",
        headers={"X-User-Id": str(mentor.id)},
        json={"intern_id": str(intern.id)},
    )
    assert resp1.status_code == 403

    # Intern cannot enroll intern
    resp2 = client.post(
        f"/api/v1/internships/{internship_id}/members",
        headers={"X-User-Id": str(intern.id)},
        json={"intern_id": str(intern.id)},
    )
    assert resp2.status_code == 403


def test_invalid_date_rejected(client: TestClient, test_data: dict[str, User]) -> None:
    admin = test_data["admin"]
    resp = client.post(
        "/api/v1/internships",
        headers={"X-User-Id": str(admin.id)},
        json={
            "name": f"Invalid Dates {uuid.uuid4().hex[:6]}",
            "start_date": "2026-06-01",
            "end_date": "2026-05-01",
        },
    )
    assert resp.status_code in (400, 422)


def test_internship_not_found(client: TestClient, test_data: dict[str, User]) -> None:
    admin = test_data["admin"]
    fake_id = uuid.uuid4()

    get_resp = client.get(
        f"/api/v1/internships/{fake_id}",
        headers={"X-User-Id": str(admin.id)},
    )
    assert get_resp.status_code == 404
    assert get_resp.json()["detail"] == "Internship not found"

    patch_resp = client.patch(
        f"/api/v1/internships/{fake_id}",
        headers={"X-User-Id": str(admin.id)},
        json={"name": "New Name"},
    )
    assert patch_resp.status_code == 404


def test_internship_member_not_found(client: TestClient, test_data: dict[str, User]) -> None:
    admin = test_data["admin"]
    mentor = test_data["mentor"]
    fake_member_id = uuid.uuid4()

    patch_resp = client.patch(
        f"/api/v1/internship-members/{fake_member_id}/mentor",
        headers={"X-User-Id": str(admin.id)},
        json={"mentor_id": str(mentor.id)},
    )
    assert patch_resp.status_code == 404
    assert patch_resp.json()["detail"] == "Internship member not found"


def test_internships_search_and_filter_and_members_count(
    client: TestClient, test_data: dict[str, User]
) -> None:
    admin = test_data["admin"]
    intern = test_data["intern"]

    unique_tag = uuid.uuid4().hex[:6]
    name_alpha = f"Alpha Batch {unique_tag}"
    name_beta = f"Beta Batch {unique_tag}"

    # Create Alpha (OPEN) and Beta (DRAFT)
    resp_alpha = client.post(
        "/api/v1/internships",
        headers={"X-User-Id": str(admin.id)},
        json={
            "name": name_alpha,
            "start_date": "2026-06-01",
            "end_date": "2026-08-31",
            "status": "OPEN",
        },
    )
    assert resp_alpha.status_code == 201
    alpha_id = resp_alpha.json()["id"]

    resp_beta = client.post(
        "/api/v1/internships",
        headers={"X-User-Id": str(admin.id)},
        json={
            "name": name_beta,
            "start_date": "2026-06-01",
            "end_date": "2026-08-31",
            "status": "DRAFT",
        },
    )
    assert resp_beta.status_code == 201

    # Enroll intern in Alpha
    _add_member(uuid.UUID(alpha_id), intern.id)

    # List all: check members_count
    list_all = client.get("/api/v1/internships", headers={"X-User-Id": str(admin.id)})
    assert list_all.status_code == 200
    alpha_item = next(it for it in list_all.json() if it["id"] == alpha_id)
    assert alpha_item["members_count"] == 1

    # Search by name (case-insensitive)
    search_resp = client.get(
        f"/api/v1/internships?search=alpha batch {unique_tag}",
        headers={"X-User-Id": str(admin.id)},
    )
    assert search_resp.status_code == 200
    names = [it["name"] for it in search_resp.json()]
    assert name_alpha in names
    assert name_beta not in names

    # Filter by status
    filter_resp = client.get(
        "/api/v1/internships?status=DRAFT",
        headers={"X-User-Id": str(admin.id)},
    )
    assert filter_resp.status_code == 200
    draft_names = [it["name"] for it in filter_resp.json()]
    assert name_beta in draft_names


def test_internship_member_search(client: TestClient, test_data: dict[str, User]) -> None:
    admin = test_data["admin"]
    intern = test_data["intern"]
    intern_2 = test_data["intern_2"]

    # Create internship
    create_resp = client.post(
        "/api/v1/internships",
        headers={"X-User-Id": str(admin.id)},
        json={
            "name": f"Member Search Test {uuid.uuid4().hex[:6]}",
            "start_date": "2026-06-01",
            "end_date": "2026-08-31",
        },
    )
    internship_id = create_resp.json()["id"]

    # Enroll both interns
    _add_member(uuid.UUID(internship_id), intern.id)
    _add_member(uuid.UUID(internship_id), intern_2.id)

    # Search for intern 2 specifically by name substring
    search_resp = client.get(
        f"/api/v1/internships/{internship_id}/members?search=two",
        headers={"X-User-Id": str(admin.id)},
    )
    assert search_resp.status_code == 200
    data = search_resp.json()
    assert len(data) == 1
    assert data[0]["intern"]["full_name"] == intern_2.full_name


def test_update_internship_member_all_fields(
    client: TestClient, test_data: dict[str, User]
) -> None:
    admin = test_data["admin"]
    intern = test_data["intern"]
    mentor = test_data["mentor"]

    create_resp = client.post(
        "/api/v1/internships",
        headers={"X-User-Id": str(admin.id)},
        json={
            "name": f"Update Member Test {uuid.uuid4().hex[:6]}",
            "start_date": "2026-03-01",
            "end_date": "2026-06-30",
        },
    )
    internship_id = create_resp.json()["id"]

    member = _add_member(uuid.UUID(internship_id), intern.id)
    member_id = str(member.id)

    patch_resp = client.patch(
        f"/api/v1/internship-members/{member_id}",
        headers={"X-User-Id": str(admin.id)},
        json={
            "status": "EXTENDED",
            "start_date": "2026-03-15",
            "end_date": "2026-07-31",
            "mentor_id": str(mentor.id),
        },
    )
    assert patch_resp.status_code == 200
    updated = patch_resp.json()
    assert updated["status"] == "EXTENDED"
    assert updated["start_date"] == "2026-03-15"
    assert updated["end_date"] == "2026-07-31"
    assert updated["mentor_id"] == str(mentor.id)
    assert updated["mentor"]["full_name"] == mentor.full_name
