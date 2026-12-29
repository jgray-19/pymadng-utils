"""PSB-specific accelerator implementation."""

from __future__ import annotations

import re
from pathlib import Path

from pymadng_utils.accelerators.base import (
    Accelerator,
)
from pymadng_utils.physics import particle_mass

PSB_FLAT_BOTTOM_GEV = 0.160


def _infer_psb_ring_number(sequence_path: Path) -> int:
    match = re.search(r"psb(\d+)", sequence_path.name, re.IGNORECASE)
    if match is not None:
        return int(match.group(1))
    raise ValueError(
        f"Could not infer PSB ring number from sequence file name: {sequence_path.name}"
    )


class PSB(Accelerator):
    """Proton Synchrotron Booster accelerator configuration."""

    BPM_PATTERN_TEMPLATE = "^BR{ring}%.BPM.*{ring}$"
    SEXTUPOLE_PATTERN = r"^BR%d+%.XNO.*"

    def __init__(
        self,
        sequence_file: Path | str,
        ring: int | None = None,
        kinetic_energy: float = PSB_FLAT_BOTTOM_GEV,
        bpm_pattern: str | None = None,
        particle: str = "proton",
        quadrupole_fringe: bool = True,
        **kwargs,
    ) -> None:
        if ring is None:
            ring = _infer_psb_ring_number(Path(sequence_file))
        if ring not in (1, 2, 3, 4):
            raise ValueError(f"PSB ring must be 1, 2, 3, or 4, got {ring}")

        self.ring = ring
        super().__init__(
            sequence_file=sequence_file,
            energy=float(kinetic_energy) + particle_mass(particle),
            bpm_pattern=bpm_pattern or self.BPM_PATTERN_TEMPLATE.format(ring=ring),
            particle=particle,
            quadrupole_fringe=quadrupole_fringe,
            **kwargs,
        )

    @property
    def seq_name(self) -> str:
        """Return the sequence name for the selected PSB ring."""
        return f"psb{self.ring}"

    @property
    def ac_dipole_name(self) -> str:
        """Return the PSB AC-dipole installation element."""
        return "HACMAP"  # marker installed by the model-creation workflow

    @property
    def tune_variables(self) -> tuple[str, str]:
        """Return PSB tune variable names."""
        return "kBRQF", "kBRQD"

    @property
    def tune_integers(self) -> tuple[int, int]:
        """Return PSB integer tunes."""
        return 4, 4

    @staticmethod
    def infer_monitor_plane(bpm_name: str) -> str:
        """Return ``"HV"`` (both planes) for a PSB monitor name; raise for other names."""
        name = bpm_name.upper()
        if any(token in name for token in (".BPM", ".BWS", ".BPP", ".BPT")):
            return "HV"
        raise ValueError(f"Unsupported PSB monitor name for plane inference: {bpm_name}")
