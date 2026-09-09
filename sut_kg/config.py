"""Proje geneli yollar, model adlari ve esik sabitleri."""

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

PROJE_KOK = Path(__file__).resolve().parent.parent
VERI = PROJE_KOK / "data"

HAM_PDF = VERI / "raw" / "sgk.pdf"
METIN = VERI / "interim" / "sut.txt"
MADDELER = VERI / "interim" / "maddeler.jsonl"
RED_RAPORU = VERI / "reports" / "reddedilen_adaylar.tsv"
DUZELTME_RAPORU = VERI / "reports" / "duzeltilen_numaralar.tsv"
CHROMA_DIZIN = VERI / "chroma"

EMBEDDING_MODELI = "intfloat/multilingual-e5-base"
EMBEDDING_BOYUT = 768

DUZ_CHUNK_BOYUT = 800
DUZ_CHUNK_OVERLAP = 100
MADDE_CHUNK_ESIK = 1200
MADDE_CHUNK_SERT_TAVAN = 2400
MADDE_CHUNK_SERT_OVERLAP = 200

BAGLAM_TAVANI = 6000
ATA_SEVIYE = 2
GRAF_SONUC_TAVANI = 20

NEO4J_URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "sutsutsut")

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen3:8b")
TEXT_TO_CYPHER_MODEL = os.getenv("TEXT_TO_CYPHER_MODEL", OLLAMA_MODEL)
TEXT_TO_CYPHER_TIMEOUT = float(os.getenv("TEXT_TO_CYPHER_TIMEOUT", "90"))
CYPHER_QUERY_TIMEOUT = float(os.getenv("CYPHER_QUERY_TIMEOUT", "10"))
