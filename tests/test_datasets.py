"""Tests for the Buchwald-Hartwig loader.

The rows below are copied from ``FullCV_01`` of Dreher_and_Doyle_input_data.xlsx,
with the long ligand and additive SMILES shortened to keep the test readable.
No dataset file is needed to run these tests.
"""

import pytest

from labroute.datasets import buchwald_hartwig as bh
from labroute.models import SuccessCriterion
from labroute.quality import quality_report, trusted_outcomes

ROWS = [
    {
        "Ligand": "L-XPhos",
        "Additive": "CC1=CC(C)=NO1",
        "Base": "P2Et",
        "Aryl halide": "ClC1=NC=CC=C1",
        "Output": 70.410458,
    },
    {
        "Ligand": "L-XPhos",
        "Additive": "O=C(OC)C1=CC=NO1",
        "Base": "P2Et",
        "Aryl halide": "BrC1=NC=CC=C1",
        "Output": 11.064457,
    },
    {
        "Ligand": "L-CyJohnPhos",
        "Additive": "O=C(OC)C1=CC=NO1",
        "Base": "BTMG",
        "Aryl halide": "IC1=CC=C(CC)C=C1",
        "Output": 0.0,
    },
]


def test_family_key_is_shared_and_finer_keys_separate():
    assert bh.reaction_key(ROWS[0]) == bh.REACTION_FAMILY
    assert bh.reaction_key(ROWS[0]) == bh.reaction_key(ROWS[2])

    by_ligand = {bh.reaction_key(r, "ligand") for r in ROWS}
    assert len(by_ligand) == 2
    assert all(k.startswith(bh.REACTION_FAMILY) for k in by_ligand)

    assert len({bh.reaction_key(r, "ligand_base") for r in ROWS}) == 2
    assert len({bh.reaction_key(r, "ligand_base_halide") for r in ROWS}) == 3


def test_unknown_granularity_rejected():
    with pytest.raises(ValueError):
        bh.reaction_key(ROWS[0], "plate")


def test_group_key_is_the_additive_not_a_plate():
    assert bh.group_key(ROWS[1]) == bh.group_key(ROWS[2])
    assert bh.group_key(ROWS[0]) != bh.group_key(ROWS[1])


def test_rows_become_public_outcomes_labelled_by_criterion():
    outcomes, report = bh.rows_to_outcomes(ROWS, SuccessCriterion(min_yield_pct=50), sheet="FullCV_01")

    assert report.total == 3 and report.loaded == 3 and report.excluded_total == 0
    assert [o.success for o in outcomes] == [True, False, False]
    assert all(o.source == "public" for o in outcomes)
    assert outcomes[0].yield_pct == pytest.approx(70.410458)
    assert outcomes[2].yield_pct == 0.0, "zero-yield wells must survive, not be dropped"
    assert outcomes[0].conditions["sheet"] == "FullCV_01"
    assert outcomes[0].conditions["base"] == "P2Et"
    assert "not isolated yield" in outcomes[0].notes


def test_threshold_changes_the_labels():
    low, _ = bh.rows_to_outcomes(ROWS, SuccessCriterion(min_yield_pct=10))
    high, _ = bh.rows_to_outcomes(ROWS, SuccessCriterion(min_yield_pct=90))
    assert sum(o.success for o in low) == 2
    assert sum(o.success for o in high) == 0


def test_bad_yields_are_excluded_with_reasons_not_relabelled():
    rows = [
        dict(ROWS[0], Output=None),
        dict(ROWS[0], Output=""),
        dict(ROWS[0], Output="n/a"),
        dict(ROWS[0], Output=-3),
        dict(ROWS[0], Output=140),
        dict(ROWS[0], Output=float("nan")),
        ROWS[0],
    ]
    outcomes, report = bh.rows_to_outcomes(rows)

    assert report.total == 7 and report.loaded == 1
    assert report.excluded == {
        "missing_yield": 3,
        "non_numeric_yield": 1,
        "negative_yield": 1,
        "yield_over_100": 1,
    }
    assert len(outcomes) == 1


def test_missing_reagent_cell_is_counted_not_loaded():
    outcomes, report = bh.rows_to_outcomes([dict(ROWS[0], Base=None)])
    assert outcomes == [] and report.excluded == {"missing_reagent": 1}


def test_missing_column_is_an_error():
    broken = {k: v for k, v in ROWS[0].items() if k != "Output"}
    with pytest.raises(ValueError, match="Output"):
        bh.rows_to_outcomes([broken])


def test_loaded_outcomes_pass_the_quality_gate():
    outcomes, _ = bh.rows_to_outcomes(ROWS)
    assert len(trusted_outcomes(outcomes)) == len(outcomes)
    assert quality_report(outcomes)["excluded"] == 0


def test_load_xlsx_rejects_an_unknown_sheet_before_reading():
    with pytest.raises(ValueError, match="unknown sheet"):
        bh.load_xlsx("does_not_exist.xlsx", sheet="Plate9")
