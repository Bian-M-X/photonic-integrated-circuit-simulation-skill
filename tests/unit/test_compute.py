"""Numerical invariants and adverse cases, with a fully synthetic workload."""

import json
import math
from pathlib import Path

import numpy as np
import pytest

from photonic_workflow.compute.__main__ import OPERATIONS, main

SAMPLE = Path(__file__).resolve().parents[2] / "examples" / "compute" / "synthetic.json"


def fixture(name):
    return json.loads(SAMPLE.read_text(encoding="utf8"))[name]


def evaluate(name, **changes):
    return OPERATIONS[name](**(fixture(name) | changes)).run()


def test_suite_and_schema(capsys):
    assert main(["suite", str(SAMPLE)]) == 0
    out = json.loads(capsys.readouterr().out)
    assert set(out["results"]) == set(OPERATIONS)
    assert out["kind"] == "diagnostic"
    assert main(["suite", "--schema"]) == 0
    assert set(json.loads(capsys.readouterr().out)) == set(OPERATIONS)


@pytest.mark.parametrize(
    "text", ['{"unknown":{}}', "{}", '{"phase":{},"phase":{}}', '{"photons":{"signal_sq":NaN}}', "[1]"]
)
def test_bad_suite(tmp_path, text, capsys):
    path = tmp_path / "x.json"
    path.write_text(text, encoding="utf8")
    assert main(["suite", str(path)]) == 2
    assert capsys.readouterr().out == ""


def test_geometry_is_not_equal_phase():
    a = evaluate("phase")
    assert a["length_span_um"] == 0
    settled = 1 - math.exp(-1)
    assert a["frames"][0]["relative_rad"][1] == pytest.approx(1 + settled)
    assert a["frames"][1]["state_rad"][1] == pytest.approx(settled / math.e)
    assert a["field_transmission"][1] ** 2 == pytest.approx(10 ** (-0.02 / 10))


def test_correlated_demodulation():
    r = evaluate("demodulate")
    assert r["mean"] == [8, 6]
    np.testing.assert_allclose(r["covariance"], [[26, 9], [9, 20]])
    # A global additive common mode cancels on these masks.
    np.testing.assert_allclose(
        evaluate("demodulate", joint_extra_cov=np.ones((6, 6)).tolist())["covariance"], r["covariance"]
    )


def test_frozen_pilots_do_not_fit_test():
    out = evaluate("calibrate")
    assert out["checks"][0]["peak_abs"] < 1e-12
    assert out["checks"][1]["peak_abs"] == pytest.approx(0.25)
    fit = fixture("calibrate")["fit"]
    fit["targets"] = [[0, 0]] * 4
    with pytest.raises(ValueError, match="independent pilots"):
        evaluate("calibrate", fit=fit)


def test_rank_loss_and_refit():
    a, b, c = evaluate("receiver")["corners"]
    np.testing.assert_allclose(a["refit_covariance"], [[2, 1], [1, 2]])
    assert b["held_gain_error_2norm"] == pytest.approx(0.1)
    assert b["refit_noise_rms"][0] == pytest.approx(math.sqrt(2) / 1.1)
    assert not c["identifiable"] and "refit_decoder" not in c
    assert not evaluate("receiver", projection=[[1, -1, 0]])["corners"][0]["identifiable"]


def test_negative_correlation_can_be_valid():
    c = [[1, -0.5, 0], [-0.5, 1, 0], [0, 0, 1]]
    assert evaluate("receiver", raw_covariance=c)["projected_covariance"][0][0] == 3


def test_shot_allocation_and_optical_energy():
    x = evaluate("photons")
    assert x["uniform"]["total_photons"] == pytest.approx(100)
    assert x["oracle_lower_bound"]["total_photons"] == pytest.approx(80)
    assert 80 < x["weighted"]["total_photons"] < 100
    assert x["uniform"]["source_fj_per_mac"] == pytest.approx(4 * x["uniform"]["input_fj_per_mac"])
    assert "uniform" not in evaluate("photons", deterministic_error_sq=1)
    assert evaluate("photons", variance_coefficients=[0, 0])["status"] == "no_shot_noise_information"


def test_resource_collision_and_duplicate_work():
    a = evaluate("budget")
    assert a["macs_per_group"] == 512
    assert a["issued_groups"] == 8
    assert a["array_peak_tops"] == pytest.approx(1.024)
    assert a["limiting_resources"] == ["link/external"]
    assert a["batch_floor_ms"] == pytest.approx(0.000128)
    assert a["useful_tops_ceiling"] == pytest.approx(0.064)
    b = evaluate("budget", wavelengths_per_dot=4)
    assert b["array_peak_tops"] == a["array_peak_tops"] / 2
    assert b["batch_floor_ms"] == a["batch_floor_ms"]
    assert len(b["limiting_resources"]) == 2
    assert evaluate("budget", mapped_groups=48)["occupancy"] == pytest.approx(1 / 6)
    assert evaluate("budget", converters=1)["limiting_resources"] == ["converters"]


def test_quality_normalization_and_zero_signal():
    a = evaluate("quality")
    assert a["pooled_relative_rms"] == pytest.approx(math.sqrt(0.05 / 101))
    assert a["worst_layer"] == "weak"
    assert a["baseline_ppl"] == pytest.approx(math.exp(70 / 40))
    assert a["delta_ppl_ci95"] == evaluate("quality")["delta_ppl_ci95"]
    layers = fixture("quality")["layers"]
    layers[1]["signal_sq"] = 0
    b = evaluate("quality", layers=layers)
    assert b["zero_signal_layers"] == ["weak"]
    assert b["pooled_relative_rms"] == pytest.approx(math.sqrt(0.05 / 100))


def test_feedback_distinguishes_modes_and_exit():
    steps = fixture("feedback")["steps"]
    assert evaluate("feedback")["streams"]["u"]["ended"]
    steps[0]["selected"] = 1
    with pytest.raises(ValueError, match="feedback"):
        evaluate("feedback", steps=steps)
    for step, token in zip(steps, [4, 9, 8], strict=True):
        step["forced_next"] = token
    assert not evaluate("feedback", mode="teacher", steps=steps)["streams"]["u"]["ended"]
    with pytest.raises(ValueError, match="forced"):
        evaluate("feedback", steps=steps)
    steps = fixture("feedback")["steps"]
    steps[-1].update(stream="v", context=2, consumed=[9])
    with pytest.raises(ValueError, match="EOS"):
        evaluate("feedback", steps=steps)


def test_all_offered_requests_count_and_energy_stays():
    a = evaluate("service")
    assert a["success"] == pytest.approx(1 / 3)
    assert a["good_tokens_s"] == 3
    assert a["joules_per_good_token"] == pytest.approx(5 / 3)
    assert evaluate("service", max_gap_ms=19)["joules_per_good_token"] is None
    r = fixture("service")["requests"]
    r[0]["token_times_ms"] = [300, 299]
    with pytest.raises(ValueError):
        evaluate("service", requests=r)


@pytest.mark.parametrize(
    ("name", "changes"),
    [
        ("receiver", {"raw_covariance": [[1, 2, 0], [2, 1, 0], [0, 0, 1]]}),
        ("receiver", {"projection": [[0, 1]]}),
        ("budget", {"mapped_groups": 1}),
        ("budget", {"wavelengths": 3}),
        ("budget", {"ready": True}),
        ("budget", {"baud_gbd": float("nan")}),
        ("photons", {"wall_to_chip": 1.1}),
        ("photons", {"allocation_weights": [1]}),
        ("demodulate", {"read_noise_var": [-1, 0, 1]}),
        ("phase", {"tau_us": [1]}),
        ("phase", {"tau_us": [1, 0]}),
        ("service", {"extra_cost": 0}),
    ],
)
def test_invalid_units_shapes_and_fields(name, changes):
    with pytest.raises(ValueError):
        evaluate(name, **changes)


def test_wdm_aperture_and_coherence():
    a = evaluate("aperture")
    assert a["mean_power_mw"] == pytest.approx([2 + 4 / math.pi, 2 - 4 / math.pi, 2 - 4 / math.pi])
    assert a["peak_beat_deviation_mw"] <= a["worst_phase_bound_mw"]
    assert evaluate("aperture", width_ns=1)["peak_beat_deviation_mw"] < 1e-12
    assert evaluate("aperture", coherence=[[1, 0], [0, 1]])["mean_power_mw"] == pytest.approx([2] * 3)
    with pytest.raises(ValueError):
        evaluate("aperture", coherence=[[1, 2], [2, 1]])
