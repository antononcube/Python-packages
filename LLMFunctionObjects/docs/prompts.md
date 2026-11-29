
## Overview and refactoring (2026-11-29)

```text
Examine the package "LLMFunctionObjects" in "./LLMFunctionObjects" and suggest updates based on the newest package versions of OpenAI, Google, an d Ollama. Do not implement anything -- just list your suggestions.
```

### Answer

No changes made. As of 2026-11-29, the current release lines are `openai` 3.60.0, `google-genai` 3.6.1, and `ollama` 0.6.3. [OpenAI](https://github.com/openai/openai-python/releases) · [Google](https://pypi.org/project/google-genai/) · [Ollama](https://github.com/ollama/ollama-python/releases)

Suggested updates:

- Raise the package Python requirement from `>=3.7` to `>=3.11`. The latest Google SDK requires Python 3.11+, so the present metadata cannot truthfully support the newest provider set. Pin supported major ranges, e.g. `openai>=3.60,<4`, `google-genai>=3.6.1,<4`, and `ollama>=0.6.3,<0.7`, after compatibility testing.

- Make providers optional extras (`.[openai]`, `.[gemini]`, `.[ollama]`) rather than unconditional dependencies. This reduces installation size and prevents unrelated provider dependency conflicts.

- Replace the primary OpenAI implementation with the Responses API (`client.responses.create`). OpenAI calls this its primary API; the package is currently based on the legacy text-completions path and Chat Completions. Preserve Chat Completions only as an explicit compatibility mode. [OpenAI SDK guidance](https://github.com/openai/openai-python)

- Deprecate the current `"OpenAI"` text-completion configuration, including `openai.completions.create`; its parameters and result extraction are tied to an obsolete response shape. Align the default configuration, docs, and tests: code defaults `None` to ChatGPT while the README still says it defaults to `"OpenAI"`.

- Create provider-neutral interfaces for structured output, tools, streaming, and usage data. At present, `stream=True` is only fully aggregated for Gemini; OpenAI and Ollama return iterators that the generic evaluator cannot post-process correctly. The new OpenAI SDK exposes streamed Responses events. [Streaming reference](https://github.com/openai/openai-python)

- For OpenAI, map configuration to Responses-native fields (`instructions`, `input`, `max_output_tokens`, `text.format`, tools), preserve `_request_id` in diagnostic metadata, and provide `AsyncOpenAI` support. Do not select parameter sets using the current `gpt-5` name regex—model capability profiles should be explicit/configurable.

- Remove the fallback to `google.generativeai`; retain only `google-genai`. It is already marked deprecated in the code and leaves two incompatible request/configuration models to maintain.

- Upgrade Gemini integration to SDK v3 semantics. Make API version configurable via `types.HttpOptions`, default to stable `v1`, and document that `*-latest` aliases require `v1beta`. Google v3 changed the default Developer API from `v1beta` to `v1`. [Google v3 migration notes](https://github.com/googleapis/python-genai)

- Use typed Gemini objects (`types.GenerateContentConfig`, `types.Content`, `types.Part`, typed tools) at the adapter boundary. The current dictionary-only chat conversion supports text but is not a robust representation of multimodal inputs, tool calls/results, or structured JSON responses. The SDK supports both typed objects and dictionaries, but types provide earlier validation. [Google SDK usage](https://github.com/googleapis/python-genai)

- Reuse/inject and close Gemini clients rather than creating a new client on every evaluation. Support both Gemini Developer API keys and Gemini platform/Vertex configuration (`project`, `location`, `enterprise`), and expose `api_version`, timeout, proxy, and retry configuration. [Client lifecycle and API selection](https://github.com/googleapis/python-genai)

- Replace module-level `ollama.generate()` / `ollama.chat()` calls with injectable `ollama.Client` and `AsyncClient` instances. Honor the existing `base_url` configuration as Ollama’s client host, and allow headers/timeouts for local, remote, and cloud endpoints.

- Add Ollama’s current chat parameters to the configuration surface: `think`, `logprobs`, and `top_logprobs`. Implement streaming aggregation or a documented streaming callback/iterator API; current Ollama streaming returns a response iterator. [Ollama client signature](https://github.com/ollama/ollama-python/blob/main/ollama/_client.py)

- Implement actual tool-call handling for Ollama, not merely passthrough of `tools`. The latest client accepts JSON schemas, `Tool` objects, and documented Python callables; the package should execute a bounded tool loop and append tool results before requesting the next model turn. [Ollama tools reference](https://github.com/ollama/ollama-python/blob/main/ollama/_client.py)

- Promote structured output to a first-class, provider-neutral feature. Ollama supports JSON Schema/Pydantic schemas through `format`; the package currently forwards `format` but does not validate or parse the structured result itself. [Ollama structured outputs](https://github.com/ollama/ollama/blob/main/docs/capabilities/structured-outputs.mdx)

- Add mocked contract tests for each provider’s non-streaming, streaming, structured-output, tool-call, error, and async paths, plus opt-in live tests. Avoid relying on API keys in the default test suite.