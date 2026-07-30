# scripts/enrich_pkg/linkcase.py
"""Lowercase the DISPLAY text of a wikilink when a common-noun concept is linked
mid-sentence, so `... a [[White dwarf]] mass ...` renders "white dwarf" rather
than "White dwarf". Sentence-initial mentions, proper nouns, and acronyms keep
their capital.

Only the rendered display changes (via an alias); the link TARGET is untouched,
so resolution is unaffected.
"""
import re

_LINK = re.compile(r"\[\[([^\]]+?)\]\]")

# proper-noun concept titles whose first word must stay capitalized mid-sentence
_PROPER_FIRST = {
    "Gaia", "Spitzer", "Kepler", "Milky", "Roche-lobe", "Hubble", "Sloan",
    "Cosmic", "Hertzsprung-Russell", "Type", "Ba", "Hot",
}


def _first_word(s: str) -> str:
    return s.split()[0] if s.split() else s


_PAPER = re.compile(r"\(\d{4}\)|\bet al\b| - BibTeX")


def _keeps_capital(display: str, target: str) -> bool:
    """True if a link should stay capitalized even mid-sentence."""
    if _PAPER.search(target):                # paper/author note: never lowercase
        return True
    fw = _first_word(display)
    if len(fw) >= 2 and fw.isupper():       # acronym: DA, SED, IFMR, LISA, WD ...
        return True
    if fw in _PROPER_FIRST:                  # proper noun
        return True
    return False


def _sentence_initial(prefix: str) -> bool:
    """Is a link starting right after `prefix` at the start of a sentence?"""
    p = prefix.rstrip()
    if not p:
        return True
    # after sentence punctuation, a colon, a callout '>' or a bold label like '**'
    return p[-1] in ".:!?>" or p.endswith("**")


def fix_text(text: str) -> tuple[str, int]:
    """Return (text_with_lowercased_midsentence_links, n_changed)."""
    n = [0]

    def repl(m):
        inner = m.group(1)
        target, _, alias = inner.partition("|")
        display = alias if alias else target.split("#", 1)[0]
        if _sentence_initial(text[:m.start()]):
            return m.group(0)
        if _keeps_capital(display, target):
            return m.group(0)
        if not (display[:1].isupper() and (len(display) < 2 or display[1].islower())):
            return m.group(0)                # already lowercase / not a simple word
        new_display = display[0].lower() + display[1:]
        n[0] += 1
        return f"[[{target}|{new_display}]]"

    return _LINK.sub(repl, text), n[0]
