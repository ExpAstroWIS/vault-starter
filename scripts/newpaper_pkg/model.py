# scripts/newpaper_pkg/model.py
"""The single metadata object passed between modules."""
from dataclasses import dataclass, field


@dataclass
class PaperMeta:
    title: str
    authors: list[str]            # ADS "Last, First" form, in order
    year: int
    abstract: str
    bibtex: str
    bibcode: str | None = None
    doi: str | None = None
    arxiv_id: str | None = None
    esources: list[str] = field(default_factory=list)  # e.g. ["PUB_PDF","EPRINT_PDF"]
    bibtex_pending: bool = False  # True when arXiv-only (not yet in ADS)

    @property
    def ads_url(self) -> str | None:
        if not self.bibcode:
            return None
        return f"https://ui.adsabs.harvard.edu/abs/{self.bibcode}/abstract"

    @property
    def publisher_url(self) -> str | None:
        if self.doi:
            return f"https://doi.org/{self.doi}"
        return None
