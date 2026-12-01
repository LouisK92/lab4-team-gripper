from unitelabs.sdk import phase

from shared.steps.infinite import extend_carrier, read_absorbance, retract_carrier
from shared.utils.operator_input import operator_confirm


@phase(name="04: Read and return sample plate")
async def phase_read(barcode: str, wavelength_nm: int) -> dict[str, float]:
    await extend_carrier()
    try:
        await operator_confirm(f"Place sample plate {barcode} on the extended reader carrier with A1 at the back left.")
    finally:
        await retract_carrier()
    try:
        return await read_absorbance(wavelength_nm)
    finally:
        await extend_carrier()
        try:
            await operator_confirm(
                f"Remove sample plate {barcode} from the reader and keep it with the counterweight on the operator bench."
            )
        finally:
            await retract_carrier()
