# Changelog

All notable changes are listed here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/); the package is alpha and the API may change in any release.

## [0.0.7]

### Changed
- **Breaking:** `LHC` and `FCC` (and the `Accelerator` base) take `energy`, the total beam energy in GeV, instead of `kinetic_energy`. `PSB` still takes `kinetic_energy`.

## [0.0.6]

### Added
- `Accelerator(quadrupole_fringe=..., dipole_fshift=...)`: applied by every MAD interface after the sequence loads. `PSB` defaults `quadrupole_fringe=True`.

## [0.0.5]

### Added
- `AcceleratorMadInterface.enable_quadrupole_fringe()`: hard-edge fringe on every quadrupole.
- `AcceleratorMadInterface.disable_dipole_fshift()`: sets `fshift = fshiftx = 0` on all bends, with a warning.

### Removed
- `Accelerator.QUADRUPOLE_FRINGE` flag.

## [0.0.4]

### Added
- `Accelerator.QUADRUPOLE_FRINGE` flag; `True` for PSB.

### Changed
- PSB sequences track the quadrupoles with their hard-edge fringe.

## [0.0.3]

### Changed
- Require `pymadng>=1.0.0` and update the MAD-NG scripts for v1.2.0 syntax and behaviour.
- Use `dz` for magnet misalignment strengths instead of `ds`.
- Update momentum-conversion checks for the cancellation-free MAD-NG calculation.
- Correct the documented misalignment fields and refresh testing configuration.

## [0.0.2]

### Added
- `perform_orbit_correction(bpms=..., correctors=..., plane=...)`: restrict the monitors and kickers used and correct in `"x"`, `"y"` or `"xy"` (default `"x"`).

### Removed
- SPS accelerator descriptor.

## [0.0.1]

### Added
- LHC, PSB and FCC-ee accelerator descriptors.
- `AcceleratorMadInterface`, `AcceleratorErrorsMadInterface`, `KnobMadInterface` and `ModelCreatorMadInterface` for MAD-NG sessions: observation, TWISS, tune matching, AC dipole and AC kickers, orbit correction, magnet strengths and perturbations.
- Top-level exports (`LHC`, `PSB`, `FCC`, the MAD interfaces) and `pymadng_utils.__version__`.
- `make_madx_sequence` (LHC, PSB) and TFS MAD-NG to MAD-X conversion.
- `create_lhc_model`, `create_psb_model` and `create_fcc_model`.
- `LHC(seq_dir=...)`: mandatory for beam 2 (`-1` for the MAD-X beam-2 sequence, `1` for the beam-4 tracking sequence).
- `create_lhc_model(energy=...)` is the total energy (omc3/MAD-X convention); the MAD-NG model is built at exactly that energy.

### Changed
- `apply_magnet_perturbations(rel_error=None)` is the default: relative errors come from the descriptor's per-family tables; a number overrides them for every magnet.
