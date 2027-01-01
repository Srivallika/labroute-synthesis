"""Loader for the Ahneman et al. (2018) Buchwald-Hartwig high-throughput screen.

Source file: ``data/Buchwald-Hartwig/Dreher_and_Doyle_input_data.xlsx`` in
https://github.com/rxn4chemistry/rxn_yields (code there is MIT licensed; the
underlying screen is from Ahneman, Estrada, Lin, Dreher and Doyle, *Science* 360
(2018) 186-190). Confirm the terms attached to the data itself before
redistributing it: this module reads a copy you obtain yourself and the
repository stores no dataset files.

What the data is
----------------
3,955 Pd-catalysed C-N couplings: 4 ligands x 22 isoxazole additives x 3 bases
x 15 aryl halides (3,960 combinations, 5 of them absent). Each row is one
well, and every combination appears exactly once.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable, Iterator, Optional

from ..models import Outcome, SuccessCriterion

#: Columns the source spreadsheet must provide.
COLUMNS = ("Ligand", "Additive", "Base", "Aryl halide", "Output")

#: Coarse reaction class: every row is the same named transformation.
REACTION_FAMILY = "buchwald_hartwig"

#: Sheets in the source workbook. All hold the same rows in a different order.
SHEETS = tuple(
    [f"FullCV_{i:02d}" for i in range(1, 11)]
    + ["Test1", "Test2", "Test3", "Test4", "Plates1-3", "Plate2_new"]
)

GRANULARITIES = ("family", "ligand", "ligand_base", "ligand_base_halide")


@dataclass
class LoadReport:
    """How many rows were read, kept, and dropped, and why."""

    total: int = 0
    loaded: int = 0
    excluded: dict = field(default_factory=dict)

    def note(self, reason: str) -> None:
        self.excluded[reason] = self.excluded.get(reason, 0) + 1

    @property
    def excluded_total(self) -> int:
        return sum(self.excluded.values())


def reaction_key(row: dict, granularity: str = "family") -> str:
    """Reaction class key for one row.

    ``docs/PHASE1_PLAN.md`` step 4 asks for a coarse key first and a finer one
    chosen *before* looking at test results; these are the options, not a
    recommendation.
    """
    if granularity not in GRANULARITIES:
        raise ValueError(f"granularity must be one of {GRANULARITIES}, got {granularity!r}")
    if granularity == "family":
        return REACTION_FAMILY
    parts = [REACTION_FAMILY, f"ligand={row['Ligand']}"]
    if granularity in ("ligand_base", "ligand_base_halide"):
        parts.append(f"base={row['Base']}")
    if granularity == "ligand_base_halide":
        parts.append(f"halide={row['Aryl halide']}")
    return "|".join(parts)


def group_key(row: dict) -> str:
    """Held-out group for a non-random split: the isoxazole additive.

    Not a plate identifier; see the module docstring.
    """
    return f"additive={row['Additive']}"


def _clean_yield(value) -> tuple[Optional[float], Optional[str]]:
    """Return ``(yield_pct, exclusion_reason)``; exactly one of them is None."""
    if value is None or (isinstance(value, str) and not value.strip()):
        return None, "missing_yield"
    try:
        y = float(value)
    except (TypeError, ValueError):
        return None, "non_numeric_yield"
    if y != y:  # NaN
        return None, "missing_yield"
    if y < 0:
        return None, "negative_yield"
    if y > 100:
        return None, "yield_over_100"
    return y, None


def rows_to_outcomes(
    rows: Iterable[dict],
    criterion: Optional[SuccessCriterion] = None,
    granularity: str = "family",
    sheet: Optional[str] = None,
) -> tuple[list, LoadReport]:
    """Convert spreadsheet rows to :class:`~labroute.models.Outcome` records.

    Rows whose yield is missing or impossible are dropped and counted in the
    returned report rather than given an invented label.
    """
    criterion = criterion or SuccessCriterion()
    report = LoadReport()
    out: list = []
    for i, row in enumerate(rows):
        report.total += 1
        missing = [c for c in COLUMNS if c not in row]
        if missing:
            raise ValueError(f"row {i} is missing column(s): {', '.join(missing)}")
        if any(row[c] in (None, "") for c in COLUMNS[:4]):
            report.note("missing_reagent")
            continue
        y, reason = _clean_yield(row["Output"])
        if reason is not None:
            report.note(reason)
            continue
        out.append(
            Outcome.from_yield(
                reaction_key(row, granularity),
                y,
                criterion,
                source="public",
                conditions={
                    "ligand": row["Ligand"],
                    "additive": row["Additive"],
                    "base": row["Base"],
                    "aryl_halide": row["Aryl halide"],
                    "group": group_key(row),
                    "sheet": sheet,
                    "row": i,
                },
                notes="Ahneman 2018 Buchwald-Hartwig HTE; GC assay yield, not isolated yield",
            )
        )
        report.loaded += 1
    return out, report


def read_xlsx_rows(path, sheet: str = "FullCV_01") -> Iterator[dict]:
    """Yield rows from the source workbook. Needs ``pip install labroute[data]``."""
    try:
        import pandas as pd
    except ImportError as exc:  # pragma: no cover - depends on the environment
        raise ImportError(
            "Reading the .xlsx needs pandas and openpyxl: pip install 'labroute[data]'"
        ) from exc
    frame = pd.read_excel(path, sheet_name=sheet)
    missing = [c for c in COLUMNS if c not in frame.columns]
    if missing:
        raise ValueError(
            f"sheet {sheet!r} of {path} is missing column(s): {', '.join(missing)}. "
            f"Expected the Dreher_and_Doyle_input_data.xlsx layout {COLUMNS}."
        )
    for record in frame[list(COLUMNS)].to_dict("records"):
        yield record


def load_xlsx(
    path,
    sheet: str = "FullCV_01",
    criterion: Optional[SuccessCriterion] = None,
    granularity: str = "family",
) -> tuple[list, LoadReport]:
    """Read the workbook and return ``(outcomes, report)``."""
    if sheet not in SHEETS:
        raise ValueError(f"unknown sheet {sheet!r}; expected one of {SHEETS}")
    return rows_to_outcomes(
        read_xlsx_rows(path, sheet), criterion=criterion, granularity=granularity, sheet=sheet
    )
