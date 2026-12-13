from collections.abc import Generator

from dify_plugin import OAICompatLargeLanguageModel
from dify_plugin.entities.model.llm import LLMResult, LLMResultChunk
from dify_plugin.entities.model.message import PromptMessage, PromptMessageTool
from dify_plugin.errors.model import InvokeError

DEFAULT_ENDPOINT_URL = "https://api.wowrouter.org/v1"
FALLBACK_PARAMETER = "fallback_model"


def pop_fallback_model(model_parameters: dict) -> tuple[dict, str | None]:
    """Split the plugin-only ``fallback_model`` parameter out of the request.

    The value is a second WowRouter model ID. It is never sent to the API;
    the plugin uses it to retry once when the primary model fails before
    producing output (see ``WowRouterLargeLanguageModel._invoke``).
    """
    parameters = dict(model_parameters or {})
    fallback = parameters.pop(FALLBACK_PARAMETER, None)
    if isinstance(fallback, str):
        fallback = fallback.strip() or None
    else:
        fallback = None
    return parameters, fallback


class WowRouterLargeLanguageModel(OAICompatLargeLanguageModel):
    """Chat models served by WowRouter (https://wowrouter.org).

    WowRouter is OpenAI-compatible, so the shared base class handles chat
    completions, streaming and tool calls. This subclass adds the two things
    a plain endpoint wrapper does not: the WowRouter endpoint as the default,
    and an optional fallback model. When ``fallback_model`` is set and the
    primary model fails before producing output, the same request is retried
    once against the fallback model on the same API key, so a rate-limited or
    unavailable route does not fail the Dify workflow.
    """

    def _invoke(
        self,
        model: str,
        credentials: dict,
        prompt_messages: list[PromptMessage],
        model_parameters: dict,
        tools: list[PromptMessageTool] | None = None,
        stop: list[str] | None = None,
        stream: bool = True,
        user: str | None = None,
    ) -> LLMResult | Generator[LLMResultChunk, None, None]:
        credentials = {
            **credentials,
            "endpoint_url": credentials.get("endpoint_url") or DEFAULT_ENDPOINT_URL,
        }
        parameters, fallback = pop_fallback_model(model_parameters)
        if not fallback or fallback == model:
            return super()._invoke(
                model=model,
                credentials=credentials,
                prompt_messages=prompt_messages,
                model_parameters=parameters,
                tools=tools,
                stop=stop,
                stream=stream,
                user=user,
            )
        if not stream:
            try:
                return super()._invoke(
                    model=model,
                    credentials=credentials,
                    prompt_messages=prompt_messages,
                    model_parameters=parameters,
                    tools=tools,
                    stop=stop,
                    stream=False,
                    user=user,
                )
            except InvokeError:
                return super()._invoke(
                    model=fallback,
                    credentials=credentials,
                    prompt_messages=prompt_messages,
                    model_parameters=parameters,
                    tools=tools,
                    stop=stop,
                    stream=False,
                    user=user,
                )
        return self._invoke_stream_with_fallback(
            model, fallback, credentials, prompt_messages, parameters, tools, stop, user
        )

    def _invoke_stream_with_fallback(
        self,
        model: str,
        fallback: str,
        credentials: dict,
        prompt_messages: list[PromptMessage],
        parameters: dict,
        tools: list[PromptMessageTool] | None,
        stop: list[str] | None,
        user: str | None,
    ) -> Generator[LLMResultChunk, None, None]:
        produced = False
        try:
            for chunk in super()._invoke(
                model=model,
                credentials=credentials,
                prompt_messages=prompt_messages,
                model_parameters=parameters,
                tools=tools,
                stop=stop,
                stream=True,
                user=user,
            ):
                produced = True
                yield chunk
        except InvokeError:
            if produced:
                # Output already reached the caller; restarting on another
                # model would duplicate it, so surface the original error.
                raise
            yield from super()._invoke(
                model=fallback,
                credentials=credentials,
                prompt_messages=prompt_messages,
                model_parameters=parameters,
                tools=tools,
                stop=stop,
                stream=True,
                user=user,
            )
