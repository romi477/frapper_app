def _fetch(client, path, **params):
    response = client.get(f'/api/phrase/{path}', params={'lang': 'en', **params})
    assert response.status_code == 200, response.text
    return response.json()


def test_random_tag_is_not_weighted_by_row_count(client, insert_phrase):
    for i in range(20):
        insert_phrase(target=f'common {i}', target_tag='common')
    insert_phrase(target='rare one', target_tag='rare')

    rare = sum(_fetch(client, 'target-tag')[0]['target_tag'] == 'rare' for _ in range(200))

    # Each tag is picked half of the time (~100 of 200); row-weighted it was 1 of 21 (~10).
    assert rare > 60


def test_fetch_count_gives_one_row_per_tag_first(client, insert_phrase):
    for i in range(5):
        insert_phrase(target=f'common {i}', target_tag='common')
    insert_phrase(target='rare one', target_tag='rare')
    insert_phrase(target='other one', target_tag='other')

    for _ in range(10):
        tags = sorted(row['target_tag'] for row in _fetch(client, 'fetch-count', count=3))
        assert tags == ['common', 'other', 'rare']


def test_fetch_count_tops_up_with_repeated_tags(client, insert_phrase):
    for i in range(5):
        insert_phrase(target=f'common {i}', target_tag='common')
    insert_phrase(target='rare one', target_tag='rare')

    rows = _fetch(client, 'fetch-count', count=100)

    assert len(rows) == 6
    assert len({row['id'] for row in rows}) == 6


def test_random_picks_do_not_repeat_recent_tags(client, insert_phrase):
    for i in range(40):
        insert_phrase(target=f'phrase {i}', target_tag=f'tag {i}')

    # History covers half of the 40 tags and is shared by Count and Tag modes.
    shown = [row['target_tag'] for _ in range(2) for row in _fetch(client, 'fetch-count', count=5)]
    shown += [_fetch(client, 'target-tag')[0]['target_tag'] for _ in range(10)]

    assert len(set(shown)) == 20


def test_random_picks_on_empty_table(client):
    assert _fetch(client, 'target-tag') == []
    assert _fetch(client, 'fetch-count') == []
