from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent


def _load(relative: str) -> dict:
    return yaml.safe_load((ROOT / relative).read_text(encoding="utf-8"))


def test_manifest_points_at_existing_files() -> None:
    manifest = _load("manifest.yaml")
    assert manifest["name"] == "wowrouter"
    assert manifest["author"] == "wowrouter"
    assert manifest["plugins"]["models"] == ["provider/wowrouter.yaml"]
    assert manifest["resource"]["permission"]["model"]["llm"] is True
    assert (ROOT / manifest["privacy"]).is_file()
    assert (ROOT / "_assets" / manifest["icon"]).is_file()
    assert (ROOT / "_assets" / manifest["icon_dark"]).is_file()


def test_provider_declares_predefined_and_customizable_llm() -> None:
    provider = _load("provider/wowrouter.yaml")
    assert provider["provider"] == "wowrouter"
    assert provider["configurate_methods"] == ["predefined-model", "customizable-model"]
    assert provider["supported_model_types"] == ["llm"]
    for source in [provider["extra"]["python"]["provider_source"]] + provider["extra"]["python"][
        "model_sources"
    ]:
        assert (ROOT / source).is_file()
    for key in ("icon_small", "icon_small_dark", "icon_large", "icon_large_dark"):
        assert (ROOT / "_assets" / provider[key]["en_US"]).is_file()


def test_endpoint_defaults_to_wowrouter() -> None:
    provider = _load("provider/wowrouter.yaml")
    for schema in ("provider_credential_schema", "model_credential_schema"):
        fields = {f["variable"]: f for f in provider[schema]["credential_form_schemas"]}
        assert fields["endpoint_url"]["default"] == "https://api.wowrouter.org/v1"
        assert fields["api_key"]["type"] == "secret-input"
        assert fields["api_key"]["required"] is True


def test_predefined_models_are_consistent() -> None:
    position = _load("models/llm/_position.yaml")
    assert position
    for slug in position:
        model = _load(f"models/llm/{slug}.yaml")
        assert model["model_type"] == "llm"
        assert model["model_properties"]["context_size"] > 0
        rules = {rule["name"] for rule in model["parameter_rules"]}
        assert {"max_tokens", "fallback_model"} <= rules
        assert float(model["pricing"]["input"]) >= 0
        assert float(model["pricing"]["output"]) >= 0
