from __future__ import annotations

import contextlib
from typing import TYPE_CHECKING

import numpy as np
import pytest
import tfs

from pymadng_utils.accelerators import PSB
from pymadng_utils.mad.accelerator_mad_interface import AcceleratorMadInterface
from pymadng_utils.model_creator.create_models import create_psb_model

if TYPE_CHECKING:
    from pathlib import Path

PSB_NAT_TUNES = (0.17, 0.225)
PSB_DRV_TUNES = (0.162, 0.232)


@pytest.fixture(scope="module")
def psb_model_dir(tmp_path_factory: pytest.TempPathFactory, acc_models_psb_path: Path) -> Path:
    """Create a full PSB model from the committed minimal PSB acc-models snapshot."""
    model_dir = tmp_path_factory.mktemp("psb_model") / "ring3_model"
    create_psb_model(
        ring=3,
        output_dir=model_dir,
        year="2026",
        fetch="path",
        path=acc_models_psb_path,
        nat_tunes=list(PSB_NAT_TUNES),
    )
    return model_dir


@pytest.fixture(scope="module")
def psb_model_dir_with_acd(
    tmp_path_factory: pytest.TempPathFactory, acc_models_psb_path: Path
) -> Path:
    """Create a PSB model with explicit driven tunes and ACD excitation."""
    model_dir = tmp_path_factory.mktemp("psb_model_acd") / "ring3_model"
    create_psb_model(
        ring=3,
        output_dir=model_dir,
        year="2026",
        fetch="path",
        path=acc_models_psb_path,
        nat_tunes=list(PSB_NAT_TUNES),
        drv_tunes=list(PSB_DRV_TUNES),
    )
    return model_dir


def test_create_psb_model_via_omc3_api(psb_model_dir: Path) -> None:
    """PSB model creation should work without shelling out to the omc3 CLI."""
    expected_files = [
        "job.create_model_nominal.madx",
        "psb3_saved.seq",
        "twiss.dat",
        "twiss_ac.dat",
        "twiss_elements.dat",
    ]
    for file_name in expected_files:
        assert (psb_model_dir / file_name).exists(), f"Missing {file_name}"

    sequence_text = (psb_model_dir / "psb3_saved.seq").read_text()
    # If there is no ACD excitation, we should not have any ACD markers in the sequence
    assert "hacmap: hackicker" not in sequence_text
    assert "vacmap: vackicker" not in sequence_text
    assert "matrix" not in sequence_text

    twiss = tfs.read(psb_model_dir / "twiss.dat", index="NAME")
    twiss_ac = tfs.read(psb_model_dir / "twiss_ac.dat", index="NAME")
    twiss_elements = tfs.read(psb_model_dir / "twiss_elements.dat", index="NAME")

    assert twiss.headers["NAME"] == "PSB3"
    assert abs(twiss.headers["Q1"] % 1 - PSB_NAT_TUNES[0]) < 1e-6
    assert abs(twiss.headers["Q2"] % 1 - PSB_NAT_TUNES[1]) < 1e-6
    assert abs(twiss_ac.headers["Q1"] % 1 - PSB_NAT_TUNES[0]) < 1e-6
    assert abs(twiss_ac.headers["Q2"] % 1 - PSB_NAT_TUNES[1]) < 1e-6
    assert "BR3.BPM3L3" in twiss.index
    assert "HACMAP" in twiss_elements.index
    assert "VACMAP" in twiss_elements.index


def test_create_psb_model_with_explicit_acd(
    psb_model_dir_with_acd: Path,
) -> None:
    """Explicit driven tunes plus ACD excitation should produce a driven PSB model."""
    accelerator = PSB(sequence_file=psb_model_dir_with_acd / "psb3_saved.seq", ring=3)
    install_marker = accelerator.ac_dipole_name

    twiss = tfs.read(psb_model_dir_with_acd / "twiss.dat", index="NAME")
    twiss_ac = tfs.read(psb_model_dir_with_acd / "twiss_ac.dat", index="NAME")
    twiss_elements = tfs.read(psb_model_dir_with_acd / "twiss_elements.dat", index="NAME")

    assert abs(twiss.headers["Q1"] % 1 - PSB_NAT_TUNES[0]) < 1e-6
    assert abs(twiss.headers["Q2"] % 1 - PSB_NAT_TUNES[1]) < 1e-6
    assert abs(twiss_ac.headers["Q1"] % 1 - PSB_DRV_TUNES[0]) < 1e-6
    assert abs(twiss_ac.headers["Q2"] % 1 - PSB_DRV_TUNES[1]) < 1e-6
    assert install_marker in twiss_elements.index
    assert "HACMAP" in twiss_elements.index
    assert "VACMAP" in twiss_elements.index


def test_psb_saved_sequence_loads_in_madng(psb_model_dir: Path) -> None:
    """The PSB bend fringe orbit shift should measurably change the tunes."""
    interface = AcceleratorMadInterface(
        accelerator=PSB(sequence_file=psb_model_dir / "psb3_saved.seq", ring=3)
    )
    try:
        interface.observe()
        twiss_with_fshift = interface.run_twiss(coupling=True)

        # Disable the soft-edge orbit shift at both faces of every bend.
        interface.mad.send(
            "for _, elm in loaded_sequence:iter() do\n"
            "  if elm.kind == 'sbend' then\n"
            "    elm.fshift, elm.fshiftx = 0, 0\n"
            "  end\n"
            "end"
        )
        twiss_without_fshift = interface.run_twiss(coupling=True)
    finally:
        with contextlib.suppress(Exception):
            interface.close()

    # The finite-gap closed-orbit shift changes the linear optics in this ring.
    assert abs(twiss_with_fshift.q1 - twiss_without_fshift.q1) > 5e-5
    assert abs(twiss_with_fshift.q2 - twiss_without_fshift.q2) > 2e-5

    # With the additional shift disabled, MAD-NG agrees with the model tunes.
    assert abs(twiss_without_fshift.q1 % 1 - PSB_NAT_TUNES[0]) < 1e-6
    assert abs(twiss_without_fshift.q2 % 1 - PSB_NAT_TUNES[1]) < 1e-6
    assert "BR3.BPM3L3" in twiss_with_fshift.index
    assert "BR3.BPM4L3" in twiss_with_fshift.index


def test_psb_quadrupole_fringe_detunes_with_amplitude(psb_model_dir: Path) -> None:
    """The hard-edge fringe is cubic: it moves a 5 mm particle, scaling with the amplitude cubed."""
    interface = AcceleratorMadInterface(
        accelerator=PSB(sequence_file=psb_model_dir / "psb3_saved.seq", ring=3)
    )
    interface.enable_quadrupole_fringe()
    track = (
        "local _, m = MAD.track{{sequence=loaded_sequence, save=false, "
        "X0={{x={a}, px=0, y={a}, py=0, t=0, pt=0}}}} py:send({{m[1].x, m[1].y}}, true)"
    )

    def one_turn(amplitude: float) -> np.ndarray:
        interface.mad.send(track.format(a=amplitude))
        return np.array(interface.mad.recv())

    amplitudes = (2.5e-3, 5e-3)
    with_fringe = [one_turn(a) for a in amplitudes]
    interface.mad.send(
        "for _, e in loaded_sequence:iter() do if e.kind == 'quadrupole' then e.fringe = 0 end end"
    )
    small, large = (
        np.abs(on - one_turn(a)).max() for on, a in zip(with_fringe, amplitudes, strict=True)
    )
    interface.close()

    assert large > 1e-6
    assert large / small == pytest.approx(8, rel=0.1)


def _quad_fringes(interface: AcceleratorMadInterface) -> set[int]:
    interface.mad.send(
        "local f = {} for _, e in loaded_sequence:iter() do "
        "if e.kind == 'quadrupole' then f[#f + 1] = e.fringe end end py:send(f, true)"
    )
    return {int(v) for v in interface.mad.recv()}


def test_psb_applies_quadrupole_fringe_on_load(psb_model_dir: Path) -> None:
    """PSB defaults to quadrupole_fringe=True; every quadrupole carries the mult fringe flag."""
    off = PSB(sequence_file=psb_model_dir / "psb3_saved.seq", ring=3, quadrupole_fringe=False)
    on = PSB(sequence_file=psb_model_dir / "psb3_saved.seq", ring=3)
    assert on.quadrupole_fringe is True
    assert off.quadrupole_fringe is False
    results = []
    for acc in (on, off):
        interface = AcceleratorMadInterface(accelerator=acc)
        try:
            results.append(_quad_fringes(interface))
        finally:
            interface.close()
    on_flags, off_flags = results
    assert len(on_flags) == 1 and on_flags != {0}
    assert off_flags == {0}


def test_psb_dipole_fshift_false_matches_model_tunes(psb_model_dir: Path) -> None:
    """dipole_fshift=False reproduces the model tunes without any manual edit."""
    interface = AcceleratorMadInterface(
        accelerator=PSB(
            sequence_file=psb_model_dir / "psb3_saved.seq",
            ring=3,
            quadrupole_fringe=False,
            dipole_fshift=False,
        )
    )
    try:
        interface.observe()
        twiss = interface.run_twiss(coupling=True)
    finally:
        interface.close()
    assert abs(twiss.q1 % 1 - PSB_NAT_TUNES[0]) < 1e-6
    assert abs(twiss.q2 % 1 - PSB_NAT_TUNES[1]) < 1e-6
