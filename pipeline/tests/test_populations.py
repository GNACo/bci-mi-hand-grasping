"""Shuqfa and PhysioNet share subject ids and are not a transfer pair."""

from pipeline.research.populations import (
    assert_transfer_pair,
    physionet_subject_id,
    same_population,
)


def test_shuqfa_and_physionet_are_one_population() -> None:
    assert same_population("shuqfa2024", "PN_FULL")
    assert same_population("eegmmidb", "PN_LEGACY")
    try:
        assert_transfer_pair("shuqfa2024", "PN_FULL")
    except ValueError:
        return
    raise AssertionError("Shuqfa to PhysioNet was accepted as transfer")


def test_lee_and_cho_are_other_populations() -> None:
    assert not same_population("shuqfa2024", "lee2019_mi")
    assert not same_population("lee2019_mi", "cho2017")
    assert_transfer_pair("PN_FULL", "lee2019_mi")
    assert_transfer_pair("cho2017", "LEE_MI")


def test_physionet_subject_ids_match() -> None:
    assert physionet_subject_id("SUB_001") == "S001"
    assert physionet_subject_id("S001") == "S001"
    assert physionet_subject_id("1") == "S001"
    assert physionet_subject_id("S103") == physionet_subject_id("SUB_103")
