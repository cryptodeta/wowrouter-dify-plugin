"""Fallback routing tests with a stubbed dify_plugin SDK."""

import sys
import types


def _install_sdk_stub() -> None:
    if "dify_plugin" in sys.modules:
        return
    sdk = types.ModuleType("dify_plugin")

    class OAICompatLargeLanguageModel:
        calls: list = []
        fail_models: set = set()

        def _invoke(self, model, credentials, prompt_messages, model_parameters,
                    tools=None, stop=None, stream=True, user=None):
            type(self).calls.append((model, credentials, model_parameters, stream))
            if model in type(self).fail_models:
                raise InvokeError(f"{model} unavailable")
            if stream:
                return iter([f"chunk-from-{model}"])
            return f"result-from-{model}"

    class InvokeError(Exception):
        pass

    sdk.OAICompatLargeLanguageModel = OAICompatLargeLanguageModel
    entities = types.ModuleType("dify_plugin.entities")
    model_pkg = types.ModuleType("dify_plugin.entities.model")
    llm_mod = types.ModuleType("dify_plugin.entities.model.llm")
    llm_mod.LLMResult = object
    llm_mod.LLMResultChunk = object
    msg_mod = types.ModuleType("dify_plugin.entities.model.message")
    msg_mod.PromptMessage = object
    msg_mod.PromptMessageTool = object
    errors = types.ModuleType("dify_plugin.errors")
    errors_model = types.ModuleType("dify_plugin.errors.model")
    errors_model.InvokeError = InvokeError
    sys.modules.update({
        "dify_plugin": sdk,
        "dify_plugin.entities": entities,
        "dify_plugin.entities.model": model_pkg,
        "dify_plugin.entities.model.llm": llm_mod,
        "dify_plugin.entities.model.message": msg_mod,
        "dify_plugin.errors": errors,
        "dify_plugin.errors.model": errors_model,
    })
    sdk._InvokeError = InvokeError


_install_sdk_stub()
from models.llm.llm import WowRouterLargeLanguageModel, pop_fallback_model  # noqa: E402


def _model():
    cls = WowRouterLargeLanguageModel
    cls.calls = []
    cls.fail_models = set()
    return cls()


def test_pop_fallback_model() -> None:
    params, fallback = pop_fallback_model({"temperature": 0.7, "fallback_model": " a/b "})
    assert params == {"temperature": 0.7}
    assert fallback == "a/b"
    assert pop_fallback_model({}) == ({}, None)
    assert pop_fallback_model({"fallback_model": ""}) == ({}, None)


def test_no_fallback_passes_through_with_default_endpoint() -> None:
    model = _model()
    result = model._invoke("a/b", {"api_key": "k"}, [], {}, stream=False)
    assert result == "result-from-a/b"
    assert model.calls[0][1]["endpoint_url"] == "https://api.wowrouter.org/v1"


def test_fallback_retries_once_on_failure() -> None:
    model = _model()
    type(model).fail_models = {"a/b"}
    result = model._invoke(
        "a/b", {"api_key": "k"}, [], {"fallback_model": "c/d"}, stream=False
    )
    assert result == "result-from-c/d"
    assert [call[0] for call in model.calls] == ["a/b", "c/d"]
    assert all("fallback_model" not in call[2] for call in model.calls)


def test_stream_fallback_before_first_chunk() -> None:
    model = _model()
    type(model).fail_models = {"a/b"}
    chunks = list(
        model._invoke("a/b", {"api_key": "k"}, [], {"fallback_model": "c/d"}, stream=True)
    )
    assert chunks == ["chunk-from-c/d"]
