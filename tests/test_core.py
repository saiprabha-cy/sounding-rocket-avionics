"""Core-library tests (run from repo root:  pytest tests -q   and   pytest 06_avionics/tests -q)"""
import math, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pytest
from common import params as P, atmosphere as A, profile, cd_model, mass_budget, motor as M, sim2d, stability

def test_isa_sea_level_and_inverse():
    T, p, rho, a, mu = A.isa(0)
    assert T == pytest.approx(288.15) and p == pytest.approx(101325) and rho == pytest.approx(1.225, abs=1e-3) and a == pytest.approx(340.3, abs=0.1)
    for h in (0, 500, 3000, 9000):
        assert A.pressure_to_altitude(A.isa(h)[1]) == pytest.approx(h, abs=0.01)

def test_ogive_geometry():
    assert profile.ogive_radius(0) == pytest.approx(0, abs=1e-12)
    assert profile.ogive_radius(P.NOSE_L) == pytest.approx(P.R_OUT)
    xs = [profile.ogive_radius(P.NOSE_L * i / 50) for i in range(51)]
    assert all(b >= a for a, b in zip(xs, xs[1:]))            # monotonic

def test_geometry_consistency():
    assert P.TOTAL_L == pytest.approx(P.NOSE_L + P.BODY_L)
    assert P.FIN_LE_ROOT_X + P.FIN_ROOT == pytest.approx(P.TOTAL_L)
    assert P.BH1_X + P.BH1_T <= P.BH2_X < P.BH3_X < P.MOTOR_TUBE_X0 + 1e-9
    assert P.CR2_X + P.CR_T <= P.TOTAL_L

def test_cd_model_sane():
    for m in (0.1, 0.5, 0.9, 1.1, 1.5, 2.5):
        assert 0.2 < cd_model.cd_total(m) < 0.8
    assert cd_model.cd_total(1.1) > cd_model.cd_total(0.5)    # transonic rise
    assert cd_model.cd_total(0.5, powered=True) < cd_model.cd_total(0.5)

def test_stability_positive_and_in_band():
    sm, _ = stability.static_margin(1.19)
    assert 1.5 <= sm <= 3.0

def test_motor_integrals():
    m = M.Motor([0, 1, 2], [0, 100, 0], 0.5)
    assert m.total_impulse == pytest.approx(100.0) and m.prop_mass(2.0) == 0.0 and m.prop_mass(1.0) == pytest.approx(0.25, abs=1e-9)

def test_sim_vacuum_like_ballistic_energy():
    """no drag, no thrust: apogee from a given launch speed must match v^2/(2g) (point-mass check of the integrator)."""
    mot = M.Motor([0.0, 0.001], [0.0, 0.0], 0.0001)
    tab = ([0.0, 3.0], [0.0, 0.0], [0.0, 0.0])
    f = sim2d.Flight2D(mot, 5.0, tab, wind=0.0, elevation_deg=90.0, rail_len=0.0001)
    f.on_rail = False; f.vz = 100.0; f.th = math.pi / 2; f.z = 1.0
    while f.vz > 0: f.step(0.001)
    assert f.max_z - 1.0 == pytest.approx(100.0 ** 2 / (2 * P.GRAVITY), rel=2e-3)

def test_mass_budget_positive():
    assert 3.0 < mass_budget.total_structure() < 5.0
    assert mass_budget.dry_mass_without_propellant() > mass_budget.total_structure()
