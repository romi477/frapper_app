import sqlite3
from contextlib import closing

import pytest

from migrate_db import clean_phrase_tags, create_empty_db, ensure_db, migrate


def test_migrate_restores_truncated_window_closing_tag(tmp_path):
    db_path = tmp_path / 'frapper.db'
    create_empty_db(db_path)
    with closing(sqlite3.connect(db_path)) as conn, conn:
        conn.execute(
            'INSERT INTO text_en (title, body, tags, created_at, updated_at) '
            "VALUES ('story', ?, '', '2026-01-01 00:00:00', '2026-01-01 00:00:00')",
            ('<div class="window">Hi</div',),
        )

    migrate(db_path)

    with closing(sqlite3.connect(db_path)) as conn:
        assert conn.execute('SELECT body FROM text_en').fetchone()[0] == '<div class="window">Hi</div>'


def test_ensure_db_rejects_directory_path(tmp_path):
    with pytest.raises(IsADirectoryError):
        ensure_db(tmp_path)


def test_clean_phrase_tags_fixes_stored_rows(tmp_path):
    db_path = tmp_path / 'frapper.db'
    create_empty_db(db_path)
    rows = [
        ('Now then, go', 'Now then,', '...'),
        ('same', 'same', 'x'),
        ('same', 'same.', 'y'),  # its clean form is taken by the row above
        ('none', '-', '-'),
    ]
    with closing(sqlite3.connect(db_path)) as conn, conn:
        conn.executemany(
            'INSERT INTO phrase_en (state, active, target, target_tag, translate, translate_tag, target_mask, '
            'translate_mask, message_id, message_date, metadata, created_at) '
            "VALUES ('done', 1, ?, ?, 't', ?, '1', '1', 0, '2026-01-01', '{}', '2026-01-01')",
            rows,
        )

    clean_phrase_tags(db_path)
    clean_phrase_tags(db_path)

    with closing(sqlite3.connect(db_path)) as conn:
        stored = conn.execute('SELECT target, target_tag, translate_tag FROM phrase_en ORDER BY id').fetchall()
    assert stored == [('Now then, go', 'now then', '-'), rows[1], rows[2], rows[3]]
