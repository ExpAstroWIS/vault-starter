# scripts/newpaper_pkg/naming.py
"""Pure functions: surnames, author prefixes, tags, filenames, sanitization."""


def surname(author: str) -> str:
    """ADS author 'Last, First' -> 'Last'. No comma -> whole string."""
    return author.split(",", 1)[0].strip()


def author_prefix(authors: list[str]) -> str:
    """1 -> 'S1'; 2 -> 'S1 and S2'; 3+ -> 'S1 et al'."""
    names = [surname(a) for a in authors]
    if len(names) == 1:
        return names[0]
    if len(names) == 2:
        return f"{names[0]} and {names[1]}"
    return f"{names[0]} et al"


def tag_token(name: str) -> str:
    """Surname -> valid Obsidian tag token: drop spaces, keep letters/hyphens."""
    return name.replace(" ", "")


def base_tags(authors: list[str], special_surname: str = "") -> list[str]:
    """['Papers', first-author surname], plus special_surname if any author matches it."""
    first = tag_token(surname(authors[0]))
    tags = ["Papers", first]
    if special_surname:
        want = special_surname.replace(" ", "").lower()
        if any(surname(a).replace(" ", "").lower() == want for a in authors):
            if special_surname not in tags:
                tags.append(special_surname)
    return tags


_NOTE_ILLEGAL = ':/\\*?"<>|'   # sanitized in note filenames
_PDF_ILLEGAL = '/\\*?"<>|'     # sanitized in PDF filenames (colon kept)


def base(prefix: str, year: int, letter: str = "") -> str:
    return f"{prefix} ({year}{letter})"


def _sanitize(text: str, illegal: str) -> str:
    for ch in illegal:
        text = text.replace(ch, "_")
    return text


def note_filename(stem: str) -> str:
    return _sanitize(stem, _NOTE_ILLEGAL) + ".md"


def pdf_filename(stem: str) -> str:
    return _sanitize(stem, _PDF_ILLEGAL) + ".pdf"


def needs_alias(stem: str) -> bool:
    """True if the note filename stem differs from the real stem (a char was sanitized)."""
    return _sanitize(stem, _NOTE_ILLEGAL) != stem
