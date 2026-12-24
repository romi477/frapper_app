import pytest

from frapper_core import clean_tag


@pytest.mark.parametrize(
    'raw, expected',
    [
        ('Now then,', 'now then'),
        ('zdanie.', 'zdanie'),
        ('bez trzymanki...', 'bez trzymanki'),
        ('chciałbym powiedzieć:', 'chciałbym powiedzieć'),
        ('well, then;', 'well then'),
        ('really?! no…', 'really no'),
        ('„mądre głowy”', 'mądre głowy'),
        ('(graniczące z pewnością)', 'graniczące z pewnością'),
        ('musiałbym być -', 'musiałbym być'),
        ('Żaden', 'żaden'),
        # Punctuation that belongs to the word stays.
        ("don't", "don't"),
        ("go fishin'.", "go fishin'"),
        ('well-known 1,848.5 100%', 'well-known 1,848.5 100%'),
        ('...', ''),
        ('-', ''),
    ],
)
def test_clean_tag(raw, expected):
    assert clean_tag(raw) == expected
    assert clean_tag(expected) == expected
