# How good should we get? Reference estimates for the scored ρR̄

Status 2026-12-01: best verified (scoring zoning) at **351 nm: ρR̄ = 0.841 g/cm²** (run #392: Kidder ramp,
R_DT 795 µm, Be 70 µm, MULTI incident energy 0.9966 MJ). 527 / 1053 nm not run yet.

## 1. Our metric vs. the literature's ρR

Papers quote the **line integral** ∫ρ dr through the dense fuel. The brief scores the **volume average**
ρR̄ = 3M(R)/(4πR²) (≥ 50 % of the DT mass).
- Uniform sphere: ρR̄ = ρR, same number.
- Thin dense shell of radius R, thickness Δ: ρR̄ = 3ρΔ, i.e. **3×** the shell's line integral.
- Our runs: ρR̄ / line-ρR(DT) at the peak = **1.43–1.52** (dense outer fuel around a less dense centre).

So literature line-ρR values map to roughly **1.4–2× higher** on our metric, provided the stagnated fuel is
similarly structured.

## 2. Literature anchors (line-integral, dense fuel)

| System | Laser energy | Fuel ρR | Notes |
|---|---|---|---|
| OMEGA cryogenic direct drive (LLE) | ~26–30 kJ, 351 nm | ~0.2–0.3 g/cm² | 0.3 g/cm² = "hydro-equivalent ignition" goal |
| Hydro-equivalent scaling of OMEGA (ρR ∝ E^1/3, same velocity/adiabat) | 1.0 / 1.5 / 2.0 MJ | **~1.0 / 1.15 / 1.25 g/cm²** | 0.3 × (E/26 kJ)^1/3; assumes 351 nm-like coupling |
| HiPER fast-ignition fuel assembly (all-DT shell, 0.6 mg) | ~180–250 kJ compression | ~1.3–1.6 g/cm², ρ > 500 g/cm³ | optimized isentropic shell compression |
| Osaka solid-sphere (no shell) fast-ignition targets | FIREX scale (kJ – 10s kJ) | 0.28–0.46 g/cm² | closest to our "massive sphere" geometry |
| NIF ignition (indirect drive) | ~2 MJ | order 1 g/cm² (not verified here) | shells, x-ray drive: different coupling |

Caveat: these are mostly **hollow shells** (hot spot + dense shell). A **solid** sphere is harder to compress
isentropically: converging shocks heat the centre, and there is no low-density cavity to stagnate against.

## 3. Energy ceiling (1D, ideal)

For DT at Fermi-degenerate pressure × adiabat α, compressed uniformly:
e_int = 3.26·10⁵ · α · ρ^(2/3) J/g, and ρR̄ = 0.620 ρ^(2/3) M^(1/3), so

  **ρR̄ ≈ 1.9·10⁻⁶ · E_fuel / (α · M^(2/3))**   (E_fuel in J, M in g)

- Run #392: M = 0.525 mg, ρR̄ = 0.84 → E_fuel/α ≈ **2.9 kJ = 0.3 % of the laser energy**.
- Direct drive typically puts ~50–70 % of the laser into absorption and ~5–10 % into imploding-shell kinetic energy.
  If even 1 % of 1 MJ ended up as compression at α ≈ 2, ρR̄ ≈ 1.5 g/cm² for this mass; at 3 %, ≈ 4.4 g/cm².
- The ceiling is therefore well above where we are. The practical limit is entropy (shock heating) and the
  0–15 ns window / 330 TW cap, not energy.

## 4. Targets for this hackathon

| Level | 351 nm (1 MJ) | 527 nm (1.5 MJ) | 1053 nm (2 MJ) | Why |
|---|---|---|---|---|
| Now | 0.84 | – | – | Kidder ramp + 2 SDM-1 calls |
| Solid result | **1.0–1.3** | ~1.0–1.4 | ~0.8–1.3 | hydro-equivalent scaling, on our metric |
| Stretch | **1.5–2.0** | similar | lower | HiPER-class assembly, ×1.5 metric bonus |
| Suspicious, double-check | > 3 | > 3 | > 3 | needs > 3 % of laser energy into cold compressed fuel |

Wavelength expectations inside MULTI (inverse bremsstrahlung + 3D ray tracing, **no** laser-plasma instabilities):
- Ablation pressure P_a ∝ (I/λ)^(2/3): at fixed intensity, 1053 nm gives ~0.5× the pressure of 351 nm. Light is
  absorbed at lower density (n_c ∝ λ⁻²), further from the ablation front.
- More energy (1.5 / 2 MJ) partly compensates. Expect 527 nm ≈ 351 nm, and 1053 nm lower or similar.
- In reality, 1053 nm would be further penalised by SRS/TPD hot-electron preheat, which MULTI does not model. Say this in
  the efficiency answer.

## 5. "Physically sensible" checks to apply before submitting

- Peak density ≲ 1000 g/cm³ (HiPER-class ~500), and fuel temperature consistent with a low adiabat.
- MULTI's IFAR output is very large for our solid-sphere designs (~400). Its definition (density e-folding around
  the peak) is built for shells, so we need our own in-flight-thickness check. 1D cannot show Rayleigh-Taylor breakup.
- Robustness: ρR̄ under ±5 % pulse timing/power and ±5 µm thickness; coarse vs. scoring zoning (one design moved
  0.80 → 0.71).

Sources:
[LLE Review 145](https://www.lle.rochester.edu/media/publications/lle_review/documents/v145/145_04_Demonstrating.pdf),
[OSTI 1262304](https://www.osti.gov/servlets/purl/1262304),
[arXiv 1803.10276](https://arxiv.org/pdf/1803.10276),
[LLE Review 137](https://www.lle.rochester.edu/media/publications/lle_review/documents/v137/137_01_Theory.pdf),
[HiPER, IAEA FEC 2008 IF/P7-3](https://www-pub.iaea.org/MTCD/Meetings/FEC2008/if_p7-3.pdf),
[EPS 2006 P1.001](https://lac913.epfl.ch/epsppd3/2006/pdf/P1_001.pdf),
[Nagatomo, IAEA 2021 poster](https://conferences.iaea.org/event/214/contributions/17397/attachments/9918/13941/2021IAEA_Nagatomo_-_Poster.pdf),
[Nagatomo summary](https://conferences.iaea.org/event/151/contributions/5697/attachments/7014/8490/Nagatomo_summary.pdf),
[Phys. Rev. E 109, 025204](https://link.aps.org/accepted/10.1103/PhysRevE.109.025204),
[arXiv 2505.03834](https://arxiv.org/pdf/2505.03834)
