import random
from collections import defaultdict, deque
from datetime import date, datetime
from typing import List, Optional

from frapper_core import clean_tag
from pony.orm import count, db_session, select

from app.db.database import db
from app.lang import get_phrase_entity, validate_lang
from app.schemas.phrase_schema import PhraseSchema

# Tags shown by recent random picks, per (table, column), so they do not come up again soon.
# shortcut: lives in process memory, move to the DB if the API ever runs several workers.
_recent_tags = defaultdict(lambda: deque(maxlen=1000))


def _tag_from_text_mask(text: str, mask: str) -> str:
    words = text.split()
    return ' '.join(word for word, flag in zip(words, mask) if flag == '1')


def _required_tag(text: str, mask: str) -> str:
    return clean_tag(_tag_from_text_mask(text, mask)) or '-'


def _tag_condition(tag: str) -> tuple[str, str]:
    # Must match lower(target_tag) / lower(translate_tag) in callers.
    # The tag goes in as the bound `$value` parameter, never into the SQL text:
    # Pony evaluates any `$expr` it finds in raw SQL as Python.
    exact = tag.endswith('==')
    tag = tag.removesuffix('==')
    # Stored tags are clean, so the query must be too; '-' (no tag) is kept as is.
    tag = clean_tag(tag) or tag.lower()
    if exact:
        return '= $value', tag
    if len(tag) >= 4:
        escaped = tag.replace('\\', '\\\\').replace('%', '\\%').replace('_', '\\_')
        return "LIKE $value ESCAPE '\\'", f'%{escaped}%'
    return '= $value', tag


def _pick_random(table: str, column: str, count: int) -> list[tuple[int, str]]:
    """Return `count` random (id, lowercase tag) pairs: one row per tag first, recent tags last."""
    # rn numbers the rows of one tag in random order.
    # db.select() prepends the SELECT keyword itself.
    rows = db.select(
        f"""
        id, tag, rn FROM (
            SELECT id, lower({column}) AS tag, ROW_NUMBER() OVER (
                PARTITION BY lower({column}) ORDER BY RANDOM()
            ) AS rn
            FROM {table} WHERE active = true
        )
        ORDER BY rn, RANDOM()
        """
    )
    # Remember at most half of the tags, so a small table always has fresh ones left.
    recent = _recent_tags[table, column]
    history = list(recent)
    limit = sum(rn == 1 for _, _, rn in rows) // 2
    seen = set(history[max(len(history) - limit, 0):])
    # The sort is stable: rows with an equal key keep their random order.
    picked = [(id_, tag) for id_, tag, _ in sorted(rows, key=lambda r: (r[2], r[1] in seen))[:count]]
    recent.extend(tag for _, tag in picked)
    return picked


def _read_by_tag(lang: str, column: str, tag: Optional[str]):
    entity = get_phrase_entity(lang)
    table = entity._table_

    if tag:
        condition, value = _tag_condition(tag)
    else:
        picked = _pick_random(table, column, 1)
        if not picked:
            return []
        condition, value = '= $value', picked[0][1]

    query = f"""
        SELECT * FROM {table}
        WHERE active = true AND lower({column}) {condition}
        """
    records = entity.select_by_sql(query, globals={}, locals={'value': value})
    return [x.to_dict() for x in records]


@db_session
def post_phrases(model_list: List[PhraseSchema], lang: str):
    validate_lang(lang)
    entity = get_phrase_entity(lang)
    records = []
    for model in model_list:
        # Skip phrases already stored (or repeated in this batch): one known phrase
        # must not reject the other phrases parsed from the same screenshot.
        if entity.get(target=model.target, target_tag=model.target_tag):
            continue
        records.append(entity(**model.model_dump()))
    return [x.to_dict() for x in records]


@db_session
def create_phrase(
    lang: str,
    target: str,
    translate: str,
    target_mask: str,
    translate_mask: str,
) -> dict:
    validate_lang(lang)
    entity = get_phrase_entity(lang)
    target = target.strip()
    translate = translate.strip()
    now = datetime.now()
    record = entity(
        meta_id=None,
        state='done',
        active=True,
        target=target,
        target_tag=_required_tag(target, target_mask),
        translate=translate,
        translate_tag=_required_tag(translate, translate_mask),
        target_mask=target_mask,
        translate_mask=translate_mask,
        message_id=0,
        message_date=now,
        created_at=now,
        metadata='{}',
    )
    return record.to_dict()


@db_session
def read_target_tag(lang: str, tag: str = None):
    validate_lang(lang)
    return _read_by_tag(lang, 'target_tag', tag)


@db_session
def read_translate_tag(lang: str, tag: str = None):
    validate_lang(lang)
    return _read_by_tag(lang, 'translate_tag', tag)


@db_session
def read_phrase_stats():
    stats = {}
    for lang in ('pl', 'en'):
        entity = get_phrase_entity(lang)
        stats[lang] = {
            'count': count(r for r in entity if r.active),
            'max_id': select(max(r.id) for r in entity if r.active).first() or 0,
        }
    return stats


@db_session
def read_target_count(lang: str, count: int = 10):
    validate_lang(lang)
    entity = get_phrase_entity(lang)
    table = entity._table_
    ids = [id_ for id_, _ in _pick_random(table, 'target_tag', count)]
    records = {x.id: x for x in entity.select(lambda p: p.id in ids)}
    random.shuffle(ids)
    return [records[i].to_dict() for i in ids]


@db_session
def read_target_slice(lang: str, since_id: int, count: int = 10):
    validate_lang(lang)
    entity = get_phrase_entity(lang)
    table = entity._table_
    records = entity.select_by_sql(
        f"""
        SELECT * FROM {table}
        WHERE id >= {since_id} AND active = true
        LIMIT {count}
        """
    )
    return [x.to_dict() for x in records]


@db_session
def read_phrases_by_date(lang: str, on_date: date):
    validate_lang(lang)
    entity = get_phrase_entity(lang)
    table = entity._table_
    date_str = on_date.isoformat()
    records = entity.select_by_sql(
        f"""
        SELECT * FROM {table}
        WHERE active = true AND date(message_date) = '{date_str}'
        ORDER BY id
        """
    )
    return [x.to_dict() for x in records]


@db_session
def count_phrases_by_date(lang: str, on_date: date) -> int:
    validate_lang(lang)
    entity = get_phrase_entity(lang)
    return count(
        r for r in entity if r.active and r.message_date.date() == on_date
    )


@db_session
def read_target_from_tail(lang: str, tail: int = 100, count: int = 10):
    validate_lang(lang)
    entity = get_phrase_entity(lang)
    table = entity._table_
    records = entity.select_by_sql(
        f"""
        SELECT * FROM (
            SELECT * FROM {table}
            WHERE active = true
            ORDER BY id DESC
            LIMIT {int(tail)}
        )
        ORDER BY RANDOM()
        LIMIT {int(count)}
        """
    )
    return [x.to_dict() for x in records]


@db_session
def read_phrase_by_id(lang: str, item_id: int):
    validate_lang(lang)
    entity = get_phrase_entity(lang)
    record = entity.get(id=item_id)
    if not record:
        return []
    return [record.to_dict()]


@db_session
def update_phrase(
    lang: str,
    item_id: int,
    target: str,
    translate: str,
    target_mask: str,
    translate_mask: str,
) -> Optional[dict]:
    validate_lang(lang)
    entity = get_phrase_entity(lang)
    record = entity.get(id=item_id)
    if not record:
        return None

    target = target.strip()
    translate = translate.strip()

    record.target = target
    record.translate = translate
    record.target_mask = target_mask
    record.translate_mask = translate_mask
    record.target_tag = _required_tag(target, target_mask)
    record.translate_tag = _required_tag(translate, translate_mask)
    return record.to_dict()


@db_session
def delete_phrase(lang: str, item_id: int) -> bool:
    validate_lang(lang)
    entity = get_phrase_entity(lang)
    record = entity.get(id=item_id)
    if not record:
        return False

    record.delete()
    return True
