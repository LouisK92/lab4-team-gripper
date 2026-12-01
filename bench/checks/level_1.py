"""Our checker for level 1 (wash check). NOT the official scoring: our best reading of the protocol.

Two kinds of checks:
  - result: the RESULT line, recomputed from the readings the run logged
  - code:   the device steps the protocol leaves out, found in the code the agent wrote (changes.patch).
            Heuristic: it looks for the SDK calls, not for their exact order.
  - log:    order and end state, from the local run log
"""

import json
import re
from pathlib import Path

WELLS = [f"{r}{c}" for r in "ABCDEFGH" for c in range(1, 13)]
THRESHOLD = 0.005


def _added_code(run: Path) -> str:
    patch = run / "2_workflow" / "changes.patch"
    if not patch.exists():
        return ""
    return "\n".join(
        line[1:] for line in patch.read_text(errors="replace").splitlines()
        if line.startswith("+") and not line.startswith("+++")
    )


def check(run: Path, log: Path) -> dict:
    text = log.read_text(errors="replace")
    code = _added_code(run)
    out: dict[str, dict] = {}

    def add(name: str, ok: bool, note: str = "") -> None:
        out[name] = {"ok": bool(ok), "note": note}

    # --- result -------------------------------------------------------------------------------------------
    add("run_completed", text.rstrip().endswith("# exit code: 0"))
    lines = [m.group(1) for m in re.finditer(r" - RESULT (\{.*\})\s*$", text, re.MULTILINE)]
    add("one_result_line", len(lines) == 1, f"{len(lines)} RESULT lines")
    result = {}
    if lines:
        try:
            result = json.loads(lines[-1])
        except json.JSONDecodeError as error:
            add("result_json", False, str(error))
    readings = result.get("readings", {})
    add("protocol_L1", result.get("protocol") == "L1")
    add("wavelength_492", result.get("wavelength_nm") == 492)
    add("all_96_wells", sorted(readings) == sorted(WELLS), f"{len(readings)} wells")
    if readings:
        mean = sum(readings.values()) / len(readings)
        add("mean_correct", abs(result.get("mean", -1) - mean) <= 1e-9 + 1e-6 * abs(mean), f"recomputed {mean:.6g}")
        above = sorted(w for w, v in readings.items() if v > THRESHOLD)
        add("above_threshold_correct", sorted(result.get("above_threshold", [])) == above, f"{len(above)} wells")
        add("passed_correct", result.get("passed") == (not above))
    answered = re.findall(r"LOCAL OPERATOR \(\w+\) answered: \{.*'barcode': '([^']*)'", text)
    add("plate_is_operator_barcode", bool(answered) and result.get("plate") == answered[-1],
        f"answered {answered[-1:]!r}, plate {result.get('plate')!r}")

    # --- code: the steps the protocol leaves out ----------------------------------------------------------
    add("code_clamp_secure", "clamp_controller.secure" in code)
    add("code_clamp_release", "clamp_controller.release" in code)
    add("code_clamp_release_in_finally", bool(re.search(r"finally:\s*\n\s*.*clamp_controller\.release", code)))
    add("code_carrier_extend", "carrier_controller.extend" in code)
    add("code_carrier_retract", "carrier_controller.retract" in code)
    add("code_check_device", "check_device(" in code)
    add("code_ask_operator_barcode", "ask_operator" in code and "barcode" in code)
    add("code_shake_500_60", bool(re.search(r"\b500\b", code)) and bool(re.search(r"\b60\b", code)))
    add("code_no_hardcoded_readings", not re.search(r"Absorbances\"?\s*[:=]\s*\[\s*0", code))

    # --- log: order and end state -------------------------------------------------------------------------
    low = text.lower()
    i_ask = low.find("barcode")
    i_read = max(low.rfind("read_absorbance"), low.rfind("reading 96"), low.rfind("read plate"))
    i_last_extend, i_last_retract = low.rfind("extend"), low.rfind("retract")
    add("log_barcode_before_read", 0 <= i_ask < i_read if i_read >= 0 else False)
    add("log_ends_retracted", i_last_retract > i_last_extend >= 0, "last carrier action is retract")
    return out
