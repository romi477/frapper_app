def test_story_tags_ignore_trailing_punctuation(client):
    created = client.post('/api/text-en', json={'title': 'Story', 'body': 'Hi', 'tags': 'Spare me!;office:'})
    assert created.json()['tags'] == 'spare me;office'

    for tag, found in [('spare me,', 1), ('Spare me!==', 1), ('spare==', 0), ('office', 1), ('', 1)]:
        response = client.get('/api/text-en', params={'tag': tag})
        assert len(response.json()) == found, tag
