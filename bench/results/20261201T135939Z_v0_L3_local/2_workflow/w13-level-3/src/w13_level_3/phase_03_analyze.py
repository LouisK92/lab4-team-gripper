from statistics import linear_regression, mean, stdev
from typing import Literal

from prefect.input import RunInput
from unitelabs.sdk import phase

from shared.utils.operator_input import ask_operator

STANDARDS = {
    f"{row}{column}": (column - 1) * 10
    for column in range(2, 10)
    for row in "AB"
}


class ReadSelection(RunInput):
    read: Literal["A", "B"]


def mean_read_difference(read_a: dict[str, float], read_b: dict[str, float]) -> float | None:
    differences = []
    for well in STANDARDS:
        average = mean((read_a[well], read_b[well]))
        if average == 0:
            return None
        differences.append(abs(read_a[well] - read_b[well]) / average)
    return 100 * mean(differences)


def quantify(readings: dict[str, float]) -> dict:
    blank = mean(readings[f"{row}1"] for row in "ABCDEFGH")
    corrected = {well: value - blank for well, value in readings.items()}
    concentrations = list(STANDARDS.values())
    response = [corrected[well] for well in STANDARDS]
    slope, intercept = linear_regression(concentrations, response)
    if slope == 0:
        raise ValueError("The standard curve is flat and cannot quantify samples")
    residual_sum = sum(
        (observed - (slope * concentration + intercept)) ** 2
        for concentration, observed in zip(concentrations, response, strict=True)
    )
    response_mean = mean(response)
    r2 = 1 - residual_sum / sum((observed - response_mean) ** 2 for observed in response)

    samples = {}
    for group, column in enumerate(range(2, 12, 2)):
        for index, row in enumerate("CDEFGH", start=1):
            duplicates = [
                (corrected[f"{row}{well_column}"] - intercept) / slope
                for well_column in (column, column + 1)
            ]
            concentration = mean(duplicates)
            cv = 100 * stdev(duplicates) / concentration if concentration else None
            flags = []
            if concentration < 10:
                flags.append("below")
            if concentration > 80:
                flags.append("above")
            if cv is not None and cv > 20:
                flags.append("cv")
            samples[f"S{group * 6 + index:02d}"] = {
                "conc_ng_ml": concentration,
                "cv_pct": cv,
                "flags": flags,
            }
    return {"blank": blank, "fit": {"slope": slope, "intercept": intercept, "r2": r2}, "samples": samples}


@phase(name="03: Analyze standard curve")
async def phase_analyze(barcode: str, raw: dict[str, dict[str, float]]) -> dict:
    read_a, read_b = raw["A"], raw["B"]
    difference = mean_read_difference(read_a, read_b)
    used = "mean"
    if difference is not None and difference > 5:
        choice = await ask_operator(
            f"Reads A and B for plate {barcode} differ by {difference:.2f}% across the standards. "
            "Choose read A (first) or B (second) for quantification.",
            ReadSelection,
        )
        used = choice.read
    readings = {well: mean((value, read_b[well])) for well, value in read_a.items()} if used == "mean" else raw[used]
    return {
        "protocol": "L3",
        "plate": barcode,
        "raw": raw,
        "read_difference_pct": difference,
        "used": used,
        **quantify(readings),
    }
