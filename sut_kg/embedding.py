"""E5 tabanli gomme katmani."""

import numpy as np

from sut_kg import config

# E5 ailesi asimetrik onek ister; atlanirsa geri getirme kalitesi ciddi duser.
DOKUMAN_ONEKI = "passage: "
SORGU_ONEKI = "query: "


class Gomucu:
    def __init__(self, model_adi: str = config.EMBEDDING_MODELI) -> None:
        from sentence_transformers import SentenceTransformer

        self.model_adi = model_adi
        self._model = SentenceTransformer(model_adi)

    def dokumanlari_gom(self, metinler: list[str]) -> np.ndarray:
        return self._model.encode(
            [DOKUMAN_ONEKI + m for m in metinler],
            normalize_embeddings=True,
            show_progress_bar=True,
            batch_size=32,
        )

    def soruyu_gom(self, soru: str) -> np.ndarray:
        return self._model.encode(SORGU_ONEKI + soru, normalize_embeddings=True)
