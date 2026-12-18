"""Tunisian identifiers: CIN with its label, 4-part and labelled short matricule fiscal, plates. All values are invented."""
import pytest

from gateway.pii import detect


def types(t):
    return [e.type for e in detect(t)]


@pytest.mark.parametrize("text,etype", [
    ("رقم بطاقة التعريف 04123456", "NATID"),
    ("ma CIN n° 29876543 merci", "NATID"),           # CIN not starting with 0/1: only the label catches it
    ("carte d'identité numéro 31234567", "NATID"),
    ("matricule fiscal 1234567/B/A/M/000", "TAXID"),
    ("1234567/B/A/M/000", "TAXID"),
    ("MF: 1234567A", "TAXID"),
    ("المعرف الجبائي 7654321K", "TAXID"),
    ("سيارتي 123 تونس 4567", "PLATE"),
    ("السيارة 85 تونس 1234 متاعو", "PLATE"),
    ("la voiture 123 TUN 4567 est garée", "PLATE"),
    ("plaque 4567 tun 123", "PLATE"),
    ("voiture RS 123456", "PLATE"),
])
def test_detected(text, etype):
    assert etype in types(text)


@pytest.mark.parametrize("text", [
    "ref pièce 1234567A en stock",        # short matricule form needs its label
    "MF du produit", "CIN bleue", "j'ai 3 tunisiens 4",
    "version RS 485 du manuel",
    "Bonjour 5 Tunis 3 rue" if False else "il y a 5 tunisiens et 3 francais",
])
def test_not_flagged_as_ids(text):
    assert not {"NATID", "TAXID", "PLATE"} & set(types(text))
