from datetime import date
from pathlib import Path

import yaml

CONFIG = Path(__file__).resolve().parents[1] / "config" / "forecast" / "risk.yaml"


def _config():
    return yaml.safe_load(CONFIG.read_text())


def test_risk_components_weights_and_inputs_agree():
    config = _config()
    components = config["risk"]["components"]
    weights = config["risk"]["weights"]

    assert set(components) == set(weights) == set(config["inputs"])
    assert set(components.values()) <= {-1, 1}
    assert abs(sum(weights.values()) - 1.0) < 1e-9


def test_forecast_model_and_tuning_sections_are_coherent():
    config = _config()
    model = config["model"]

    assert config["selected_forecast"] in {
        "kalman",
        "persistence",
        "climatology",
        "anomaly_ar1",
    }
    if config["selected_forecast"] == "anomaly_ar1":
        assert config["anomaly"]["stratum_variable"] in {
            spec["key"] for spec in config["static_inputs"]
        }
    assert model["harmonics"] >= 1
    assert isinstance(model["trend"], bool)
    for key in (
        "level_variance",
        "trend_variance",
        "seasonal_variance",
        "observation_variance",
    ):
        assert model[key] > 0

    train_end = date.fromisoformat(config["tuning"]["train_end"])
    assert train_end.month == 12
    assert config["tuning"]["validation_months"] >= 1
    assert config["observed"]["validation_dir"]
    assert config["observed"]["output"].endswith(".nc")
