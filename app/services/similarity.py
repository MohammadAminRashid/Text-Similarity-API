from unicodedata import normalize

from app import config


def text_units(text: str) -> set[str]:
    
    normalized = normalize(config.UNICODE_FORM, text)
    normalized = normalized.translate(config.PERSIAN_LETTERS).casefold()
    normalized = " ".join(normalized.split())
    
    l=len(normalized)

    size = config.GRAM_SIZE
    
    if l<size:
        return {normalized}

    return {normalized[i : i + size] for i in range(l-size +1)}


def jaccard(left: set[str], right: set[str]) -> float:
    
    common = len(left & right)
    total = len(left) + len(right) - common
    return common / total