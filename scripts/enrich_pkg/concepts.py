# scripts/enrich_pkg/concepts.py
"""Canonical topical-tag -> readable concept-note-title vocabulary.

The enrichment summaries link concepts inline as wikilinks. Targets must be
*readable* note titles (not CamelCase tags). This module maps every topical tag
in the paper-note vocabulary to a canonical readable concept-note title, so:

  * the inline-link safety net (links.py) can allow links to these titles even
    when the note does not exist YET (a dangling link that goes live once the
    note is created later); and
  * the stub-creation step (make_concept_stubs) and alias step know the exact
    title to use.

Resolution order for a tag:
  1. OVERRIDES (curated abbreviation expansions / object & class names);
  2. an EXISTING root concept note whose normalized name matches the tag;
  3. an algorithmic CamelCase/token split fallback.

Author-surname tags and the structural Papers/Bibtex tags are NOT concepts and
are excluded by `topical_tags()`.
"""
import glob
import re
from pathlib import Path

from newpaper_pkg import config

# --- curated readable names: abbreviations, object names, spectral classes ---
# Values are the canonical concept-note titles (existing or to-be-created).
OVERRIDES = {
    # core white-dwarf / binary vocabulary
    "WD": "White dwarf",
    "DD": "Double degenerate",
    "DWD": "Double white dwarf",
    "WDMS": "WD+MS binary",
    "WD+BD": "WD+brown dwarf binary",
    "Ia": "Type Ia Supernovae",            # existing note
    "SD": "Single degenerate",
    "BPS": "Binary population synthesis",
    "PCEB": "Post-common-envelope binary",
    "RLOF": "Roche-lobe overflow",
    "ELM": "Extremely low-mass white dwarf",
    "IFMR": "Initial-final mass relation",
    "InitialFinalMassRelation": "Initial-final mass relation",
    "SPY": "SPY survey",
    # spectral classes
    "DA": "DA",                            # existing note
    "DB": "DB",                            # existing note
    "DZ": "DZ white dwarf",
    "DQ": "DQ white dwarf",
    "DAZ": "DAZ white dwarf",
    "DAV": "DAV",                          # existing note
    "sdB": "Hot subdwarf B",
    "sdO": "Hot subdwarf O",
    # observational quantities / bands
    "RV": "Radial velocity",
    "UV": "Ultraviolet",
    "IR": "Infrared",
    "Xrays": "X-rays",
    "HRD": "Hertzsprung-Russell diagram",
    # objects & classes
    "WD1145-017": "WD 1145+017",           # existing note
    "AMCVn": "AM CVn star",
    "ZZCeti": "ZZ Ceti",
    "IKPeg": "IK Peg",                     # existing note
    "Mdwarf": "M dwarf",
    "CV": "Cataclysmic variable",
    "LMXB": "Low-mass X-ray binary",       # existing note
    "ECSN": "Electron-capture supernova",  # existing note
    "GW": "Gravitational waves",           # existing note
    "AGB": "Asymptotic giant branch",
    "100pc": "100 pc sample",
    "Disc": "Debris disc",
    # surveys / instruments / missions / codes
    "HST": "Hubble Space Telescope",
    "SDSS": "Sloan Digital Sky Survey",
    "COS": "Cosmic Origins Spectrograph",
    "K2": "K2 mission",
    "DR3": "Gaia DR3",
    "DR4": "Gaia DR4",                     # existing note
    "NSS": "Gaia non-single stars",
    "CSM": "Circumstellar medium",
    "IMF": "Initial mass function",
    # methods / misc abbreviations kept as-is (already readable to an astronomer)
    "AMRF": "AMRF",                        # existing note
    "NLTE": "NLTE",                        # existing note
    "MCMC": "MCMC",
    "MESA": "MESA",
    "LISA": "LISA",
    "TESS": "TESS",
    "NSE": "Nuclear statistical equilibrium",
    # cleanups / consolidations
    "SNIaProgenitors": "SN Ia progenitors",
    "PostCommonEnvelope": "Post-common-envelope binary",
    "PCEB": "Post-common-envelope binary",
    "Disintegrating": "Disintegrating planetesimals",
    "DoubleLined": "Double-lined binary",
    # proper-noun / consolidation polish
    "MilkyWay": "Milky Way",
    "HotJupiters": "Hot Jupiters",
    "Eclipsing": "Eclipsing binaries",     # merge with EclipsingBinaries
    "EclipsingBinary": "Eclipsing binaries",
    "VolumeLimited": "Volume-limited sample",
    "Magnetic": "Magnetic fields",
    "Irradiated": "Irradiated companion",
    # FRB / compact-object-channel vocabulary (added 2026-09-14)
    "FRB": "Fast radio burst",
    "AIC": "Accretion-induced collapse",
    "GlobularClusters": "Globular cluster",
    "MillisecondPulsar": "Millisecond pulsar",   # added 2026-11-26
    # NOTE: the bare "Triples" tag intentionally keeps resolving to the user's
    # own [[Triples]] research note (existing-note rule), not to this concept.
    "TripleSystems": "Triple systems",
    "DTD": "Delay-time distribution",
    "DelayTimeDistribution": "Delay-time distribution",
}

# tags that are structural (never concepts)
STRUCTURAL = {"Papers", "Bibtex"}

# document-type / venue tags that are not science concepts: never linked, never
# given a concept note (kept as plain tags).
EXCLUDE = {
    "Review", "Catalog", "Survey", "survey", "UsefulStuff", "NumericalStuff",
    "AstroCoffee", "Tutorials", "Fit",
}


def _read(p) -> str:
    return Path(p).read_text(encoding="utf-8")


def _norm(s: str) -> str:
    return s.lower().replace(" ", "").replace("-", "").replace("_", "").replace("+", "")


def author_surnames() -> set:
    """Every author surname appearing in any paper note's `paper_authors`,
    plus a whitespace-collapsed variant (e.g. 'van Kerkwijk' -> 'vanKerkwijk').
    These are excluded from the topical-concept vocabulary."""
    out = set()
    for p in glob.glob(str(config.NOTES_DIR / "papers" / "*.md")):
        if "- BibTeX" in p:
            continue
        m = re.search(r"^paper_authors:\n((?:\s*-\s.*\n)+)", _read(p), re.M)
        if not m:
            continue
        for line in m.group(1).splitlines():
            a = line.strip().lstrip("-").strip().strip('"')
            if not a or a in ("et al.", "et al"):
                continue
            sn = a.split(",", 1)[0].strip() if "," in a else a.split()[-1]
            out.add(sn)
            out.add(re.sub(r"\s+", "", sn))
    return out


def tag_counts() -> dict:
    """Topical-tag -> count across all paper notes (raw, before exclusions)."""
    counts = {}
    for p in glob.glob(str(config.NOTES_DIR / "papers" / "*.md")):
        if "- BibTeX" in p:
            continue
        m = re.search(r"^tags:\n((?:\s*-\s.*\n)+)", _read(p), re.M)
        if not m:
            continue
        for line in m.group(1).splitlines():
            tag = line.strip().lstrip("-").strip().strip('"')
            if not tag or "," in tag:
                continue
            counts[tag] = counts.get(tag, 0) + 1
    return counts


def existing_notes() -> dict:
    """normalized title -> exact root concept-note stem."""
    return {_norm(Path(p).stem): Path(p).stem
            for p in glob.glob(str(config.NOTES_DIR / "*.md"))}


def _autosplit(tag: str) -> str:
    s = tag.replace("-", " ").replace("_", " ")
    s = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", s)
    s = re.sub(r"(?<=[A-Z])(?=[A-Z][a-z])", " ", s)
    words = s.split()
    if not words:
        return tag

    def cap(w: str, first: bool) -> str:
        if w.isupper() and len(w) >= 2:      # acronym token (WD, SO, SED, ISM) -> keep
            return w
        return (w[:1].upper() + w[1:]) if first else w.lower()

    return " ".join(cap(w, i == 0) for i, w in enumerate(words))


def readable_name(tag: str, notes: dict | None = None) -> str:
    """Canonical readable concept title for a tag."""
    if tag in OVERRIDES:
        return OVERRIDES[tag]
    notes = existing_notes() if notes is None else notes
    if _norm(tag) in notes:
        return notes[_norm(tag)]
    return _autosplit(tag)


def topical_tags(min_count: int = 3) -> dict:
    """tag -> count for genuine topical concepts (author/structural excluded)."""
    counts = tag_counts()
    authors = author_surnames()
    return {t: c for t, c in counts.items()
            if c >= min_count and t not in STRUCTURAL and t not in EXCLUDE
            and t not in authors}


def vocabulary(min_count: int = 3) -> dict:
    """tag -> readable concept title, for the full topical vocabulary."""
    notes = existing_notes()
    return {t: readable_name(t, notes) for t in topical_tags(min_count)}


def readable_titles(min_count: int = 3) -> set:
    """Set of all readable concept titles (link-allow vocabulary)."""
    return set(vocabulary(min_count).values())
