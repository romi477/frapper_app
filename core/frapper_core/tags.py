# Apostrophes are kept: they belong to words (don't, fishin').
_TAG_PUNCTUATION = '.,:;!?…"“”„«»()[]-–—'


def clean_tag(text: str) -> str:
    """Return the searchable form of a tag: lowercase words without punctuation around them."""
    words = (word.strip(_TAG_PUNCTUATION) for word in text.lower().split())
    return ' '.join(word for word in words if word)
