"""SGK SUT -- Duz RAG ve GraphRAG yan yana."""

import streamlit as st

from sut_kg.embedding import Gomucu
from sut_kg.generation import uretici_sec
from sut_kg.pipelines.fabrika import pipeline_kur

st.set_page_config(page_title="SUT: Düz RAG vs GraphRAG", layout="wide")


@st.cache_resource
def gomucu_yukle():
    return Gomucu()


@st.cache_resource
def pipeline_yukle(mod: str):
    # NOT: "graph" modu icin bu, Neo4jDeposu uzerinden acilan bir Neo4j driver'i
    # dondurur. st.cache_resource sayesinde bu cagri Streamlit sureci basina bir
    # kez calisir ve driver, surec canli oldugu surece acik kalir. Bu bir sizinti
    # degil, bilincli bir tercih: CLI kisa omurlu oldugu icin her calistirmada
    # yeniden baglanir, ama Streamlit uzun omurlu bir surec oldugundan her
    # sorguda yeniden baglanmak pahali olurdu. Driver, surec sonlaninca (veya
    # Streamlit onbellegi temizlenince) isletim sistemi tarafindan kapatilir.
    return pipeline_kur(mod, gomucu_yukle())


st.title("SGK SUT — Düz RAG vs GraphRAG")
st.caption(
    "Aynı soru, iki bağımsız pipeline. Sol taraf metni yapıdan bağımsız kesip Chroma'da "
    "arar. Sağ taraf madde hiyerarşisini Neo4j'de tutar ve bulduğu parçanın bağlamını "
    "soruya özel üretilen Cypher ile graf üzerinden genişletir."
)

with st.sidebar:
    st.header("Ayarlar")
    generator_adi = st.radio("Yanıt üretici", ["extractive", "ollama"], index=0)
    k = st.slider("Getirilecek parça (k)", 1, 10, 5)
    graf_genislet = st.toggle(
        "Text-to-Cypher graf genişletmesi",
        value=True,
        help=(
            "Açıldığında soru Ollama'ya yalnızca Cypher üretimi için gönderilir. "
            "Yanıt üretici ayrıca extractive kalabilir."
        ),
    )
    if graf_genislet and generator_adi == "extractive":
        st.caption("Ollama yalnızca Cypher üretir; nihai yanıt extractive kalır.")

soru = st.text_input(
    "Soru",
    value="Büyüme hormonu tedavisi için rapor kim tarafından düzenlenmeli?",
)

if st.button("Sor", type="primary") and soru.strip():
    uretici = uretici_sec(generator_adi)
    sol, sag = st.columns(2)

    with sol:
        st.subheader("Düz RAG (Chroma)")
        try:
            baglam = pipeline_yukle("duz").ara(soru, k=k)
        except Exception as hata:
            st.error(f"Çalıştırılamadı: {hata}\n\n`sut build-flat` çalıştırdınız mı?")
        else:
            st.markdown("**Cevap**")
            # Uretim ayri bir hata kaynagi: Ollama olurse yalnizca bu kolonun
            # cevabi kaybolsun, getirilen parcalar ve karsi kolon ayakta kalsin.
            try:
                st.write(uretici.uret(soru, baglam))
            except Exception as hata:
                st.error(f"Üretim başarısız ({uretici.ad}): {hata}")
            st.markdown("**Getirilen parçalar**")
            for getirilen in baglam.getirilenler:
                with st.expander(f"{getirilen.chunk.chunk_id} — skor {getirilen.skor:.3f}"):
                    st.text(getirilen.chunk.metin)
            st.info(
                "Bu pipeline madde kimliğini **yapısal olarak** taşımaz: chunk'ın "
                "etiketi `duz-N`'dir. Madde numarası chunk metninde tesadüfen "
                "görünebilir (düz chunk'ların %24'ünde bir madde başlığı var) ve "
                "o zaman LLM alıntılayabilir — ama bu garantili değildir; chunk "
                "sınırı başlığı kestiyse kaybolur."
            )

    with sag:
        st.subheader("GraphRAG (Neo4j)")
        try:
            baglam = pipeline_yukle("graph").ara(
                soru, k=k, graf_genislet=graf_genislet
            )
        except Exception as hata:
            st.error(
                f"Çalıştırılamadı: {hata}\n\n"
                "Neo4j ve Ollama açık mı? `docker compose up -d`, `ollama serve` "
                "ve `sut build-graph` adımlarını kontrol edin."
            )
        else:
            if not graf_genislet:
                st.info(
                    "Text-to-Cypher kapalı: yalnızca Neo4j vektör retrieval "
                    "sonuçları gösteriliyor; Ollama çağrılmadı."
                )
            st.markdown("**Cevap**")
            try:
                st.write(uretici.uret(soru, baglam))
            except Exception as hata:
                st.error(f"Üretim başarısız ({uretici.ad}): {hata}")
            st.markdown("**Getirilen parçalar ve graf bağlamı**")
            for getirilen in baglam.getirilenler:
                madde_no = getirilen.chunk.madde_no
                with st.expander(f"{madde_no} — skor {getirilen.skor:.3f}"):
                    st.text(getirilen.chunk.metin)
            if baglam.graf_maddeleri:
                st.caption(
                    "Text-to-Cypher ile eklenen maddeler: "
                    + ", ".join(baglam.graf_maddeleri)
                )
            if baglam.cypher_sorgusu:
                with st.expander("Üretilen Cypher"):
                    st.code(baglam.cypher_sorgusu, language="cypher")
            with st.expander("LLM'e verilen tam bağlam"):
                st.text(baglam.metin)
