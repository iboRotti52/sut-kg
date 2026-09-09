"""Iki pipeline'in paylastigi veri modelleri ve protokoller."""

from dataclasses import dataclass, field
from typing import Protocol


@dataclass(frozen=True)
class Madde:
    madde_no: str
    baslik: str
    ham_metin: str
    ust_madde_no: str | None
    seviye: int
    sayfa: int


@dataclass(frozen=True)
class Chunk:
    chunk_id: str
    metin: str
    sira: int
    madde_no: str | None = None
    baslik: str | None = None


@dataclass(frozen=True)
class GetirilenChunk:
    chunk: Chunk
    skor: float


@dataclass(frozen=True)
class Baglam:
    getirilenler: list[GetirilenChunk]
    metin: str
    ata_zincirleri: dict[str, list[str]] = field(default_factory=dict)
    kardes_basliklari: dict[str, list[str]] = field(default_factory=dict)
    graf_maddeleri: list[str] = field(default_factory=list)
    cypher_sorgusu: str | None = None


@dataclass(frozen=True)
class RedKaydi:
    satir_no: int
    aday: str
    gerekce: str
    satir: str


class Pipeline(Protocol):
    ad: str

    def ara(self, soru: str, k: int = 5) -> Baglam: ...


class Uretici(Protocol):
    ad: str

    def uret(self, soru: str, baglam: Baglam) -> str: ...
