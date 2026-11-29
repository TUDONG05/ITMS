"""Rename three tables and their columns to Vietnamese identifiers.

Revision ID: 0021_vietnamese_table_names
Revises: 0020_quiz_manual_grading
"""

from alembic import op

revision = "0021_vietnamese_table_names"
down_revision = "0020_quiz_manual_grading"
branch_labels = None
depends_on = None

TABLE_RENAMES = (
    ("document_library", "tai_lieu"),
    ("learning_content_documents", "tai_lieu_noi_dung_dao_tao"),
    ("internship_roadmaps", "lo_trinh_thuc_tap"),
)

COLUMN_RENAMES = {
    "tai_lieu": (
        ("title", "tieu_de"),
        ("description", "mo_ta"),
        ("url", "duong_dan"),
        ("format", "dinh_dang"),
        ("positions", "vi_tri_ap_dung"),
        ("original_filename", "ten_tep_goc"),
        ("size_bytes", "kich_thuoc_byte"),
    ),
    "tai_lieu_noi_dung_dao_tao": (
        ("content_id", "noi_dung_id"),
        ("document_id", "tai_lieu_id"),
    ),
    "lo_trinh_thuc_tap": (
        ("internship_id", "dot_thuc_tap_id"),
        ("position", "vi_tri"),
        ("roadmap_id", "lo_trinh_id"),
    ),
}


def upgrade() -> None:
    for old_name, new_name in TABLE_RENAMES:
        op.rename_table(old_name, new_name)

    for table, renames in COLUMN_RENAMES.items():
        for old_name, new_name in renames:
            op.alter_column(table, old_name, new_column_name=new_name)

    op.execute(
        "ALTER TABLE tai_lieu RENAME CONSTRAINT document_library_url_key TO tai_lieu_duong_dan_key"
    )


def downgrade() -> None:
    op.execute(
        "ALTER TABLE tai_lieu RENAME CONSTRAINT tai_lieu_duong_dan_key TO document_library_url_key"
    )

    for table, renames in COLUMN_RENAMES.items():
        for old_name, new_name in reversed(renames):
            op.alter_column(table, new_name, new_column_name=old_name)

    for old_name, new_name in reversed(TABLE_RENAMES):
        op.rename_table(new_name, old_name)
