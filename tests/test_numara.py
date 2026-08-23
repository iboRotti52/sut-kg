import pytest

from sut_kg import numara


@pytest.mark.parametrize(
    "no, beklenen",
    [
        ("4", ["4"]),
        ("4.2", ["4", "2"]),
        ("4.2.6.A", ["4", "2", "6", "A"]),
        ("4.2.6.A-1", ["4", "2", "6", "A", "1"]),
        ("2.4.4.İ-1-3", ["2", "4", "4", "İ", "1", "3"]),
    ],
)
def test_bilesenler(no, beklenen):
    assert numara.bilesenler(no) == beklenen


@pytest.mark.parametrize(
    "no, beklenen",
    [("4", 1), ("4.2", 2), ("4.2.6.A", 4), ("4.2.6.A-1", 5), ("2.4.4.İ-1-3", 6)],
)
def test_seviye(no, beklenen):
    assert numara.seviye(no) == beklenen


@pytest.mark.parametrize(
    "no, beklenen",
    [
        ("4", None),
        ("4.2", "4"),
        ("4.2.6", "4.2"),
        ("4.2.6.A", "4.2.6"),
        ("4.2.6.A-1", "4.2.6.A"),
        ("2.4.4.İ-1-3", "2.4.4.İ-1"),
        ("2.4.4.İ.1-4", "2.4.4.İ.1"),
    ],
)
def test_ust_madde_no(no, beklenen):
    assert numara.ust_madde_no(no) == beklenen


def test_atalar_kokten_uzaga_siralanir():
    assert numara.atalar("4.2.6.A-1") == ["4.2.6.A", "4.2.6", "4.2", "4"]


def test_kokun_atasi_yoktur():
    assert numara.atalar("4") == []
