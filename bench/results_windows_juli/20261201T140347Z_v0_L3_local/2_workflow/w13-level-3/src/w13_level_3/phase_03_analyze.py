"""Compare the reads and quantify the samples."""

from statistics import linear_regression, mean, stdev
from typing import Literal

from prefect.input import RunInput
from shared.utils.operator_input import ask_operator
from unitelabs.sdk import phase

STANDARDS = {
    f"{row}{column}": 10 * (column - 1)
    for row in "AB"
    for column in range(2, 10)
}


class ReadChoice(RunInput):
    read: Literal["A", "B"]


def relative_difference(a: float, b: float) -> float | None:
    midpoint = mean((a, b))
    return abs(a - b) / midpoint if midpoint else None


@phase(name="03: Compare reads and quantify samples")
async def phase_analyze(barcode: str, raw: dict[str, dict[str, float]]) -> dict:
    read_a, read_b = raw["A"], raw["B"]
    differences = [relative_difference(read_a[well], read_b[well]) for well in STANDARDS]
    defined = [difference for difference in differences if difference is not None]
    difference_pct = 100 * mean(defined) if len(defined) == len(STANDARDS) else None

    used = "mean"
    if difference_pct is not None and difference_pct > 5:
        answer = await ask_operator(
            f"Plate {barcode}: standard wells differ by {difference_pct:.2f}% between reads. "
            "Choose read A (first) or B (second) for quantification.",
            ReadChoice,
        )
        used = answer.read
    readings = raw[used] if used != "mean" else {
        well: mean((value, read_b[well])) for well, value in read_a.items()
    }

    blank = mean(readings[f"{row}1"] for row in "ABCDEFGH")
    corrected = {well: value - blank for well, value in readings.items()}
    concentrations = list(STANDARDS.values())
    absorbances = [corrected[well] for well in STANDARDS]
    slope, intercept = linear_regression(concentrations, absorbances)
    if slope == 0:
        raise ValueError("The standard curve has zero slope and cannot quantify samples")
    residuals = sum(
        (value - (intercept + slope * concentration)) ** 2
        for concentration, value in zip(concentrations, absorbances, strict=True)
    )
    absorbance_mean = mean(absorbances)
    total = sum((value - absorbance_mean) ** 2 for value in absorbances)
    r2 = 1 - residuals / total

    samples = {}
    for column in range(2, 12, 2):
        for row in "CDEFGH":
            sample_number = (column - 2) // 2 * 6 + "CDEFGH".index(row) + 1
            replicates = [
                (corrected[f"{row}{well_column}"] - intercept) / slope
                for well_column in (column, column + 1)
            ]
            concentration = mean(replicates)
            cv = 100 * stdev(replicates) / concentration if concentration else None
            flags = []
            if concentration < 10:
                flags.append("below")
            if concentration > 80:
                flags.append("above")
            if cv is not None and cv > 20:
                flags.append("cv")
            samples[f"S{sample_number:02d}"] = {
                "conc_ng_ml": concentration, "cv_pct": cv, "flags": flags
            }

    return {
        "protocol": "L3",
        "plate": barcode,
        "raw": raw,
        "read_difference_pct": difference_pct,
        "used": used,
        "blank": blank,
        "fit": {"slope": slope, "intercept": intercept, "r2": r2},
        "samples": samples,
    }
