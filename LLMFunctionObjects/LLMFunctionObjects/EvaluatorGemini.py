import importlib
import os

from LLMFunctionObjects.Evaluator import Evaluator


def _extract_gemini_text(res):
    if hasattr(res, "text") and res.text is not None:
        return res.text
    if isinstance(res, dict):
        if "text" in res and res["text"] is not None:
            return res["text"]
    if hasattr(res, "candidates") and res.candidates:
        cand = res.candidates[0]
        if hasattr(cand, "content") and hasattr(cand.content, "parts"):
            parts = cand.content.parts
            if parts:
                if isinstance(parts[0], str):
                    return "".join(parts)
                if hasattr(parts[0], "text"):
                    return "".join([p.text for p in parts if hasattr(p, "text")])
    return res


def _import_google_genai():
    try:
        return importlib.import_module("google.genai")
    except ImportError:
        return None


def _gemini_config_from_args(args2, system_instruction=None, tools=None, tool_config=None):
    config = {}
    generation_config = args2.get("generation_config", None)
    if isinstance(generation_config, dict):
        config.update(generation_config)

    if args2.get("temperature", None) is not None:
        config["temperature"] = args2.get("temperature")
    if args2.get("max_tokens", None) is not None and "max_output_tokens" not in config:
        config["max_output_tokens"] = args2.get("max_tokens")
    if args2.get("stop_tokens", None) and "stop_sequences" not in config:
        config["stop_sequences"] = args2.get("stop_tokens")
    if args2.get("safety_settings", None) is not None:
        config["safety_settings"] = args2.get("safety_settings")
    if system_instruction:
        config["system_instruction"] = system_instruction
    if tools is not None:
        config["tools"] = tools
    if tool_config is not None:
        config["tool_config"] = tool_config

    if not config:
        return None

    # The SDK continues to accept dictionaries, but constructing the Pydantic
    # type catches misspelled or obsolete configuration values at the boundary.
    try:
        types = _import_google_genai().types
        return types.GenerateContentConfig(**config)
    except (AttributeError, TypeError, ValueError):
        return config


def _resolve_gemini_key(args2):
    return args2.get("api_key", None) or os.environ.get("GOOGLE_API_KEY", os.environ.get("GEMINI_API_KEY"))


def _make_google_genai_client(args2):
    google_genai = _import_google_genai()
    if google_genai is None:
        raise ImportError(
            "Gemini support requires the optional dependency. "
            "Install LLMFunctionObjects[gemini]."
        )

    api_key = _resolve_gemini_key(args2)
    client_args = {}
    if api_key is not None:
        client_args["api_key"] = api_key
    if args2.get("enterprise"):
        client_args["enterprise"] = True
    if args2.get("project") is not None:
        client_args["project"] = args2["project"]
    if args2.get("location") is not None:
        client_args["location"] = args2["location"]
    if args2.get("api_version") is not None:
        try:
            client_args["http_options"] = google_genai.types.HttpOptions(
                api_version=args2["api_version"]
            )
        except AttributeError:
            client_args["http_options"] = {"api_version": args2["api_version"]}
    return google_genai.Client(**client_args)


def _generate_with_google_genai(model_name, contents, args2, system_instruction=None,
                                tools=None, tool_config=None, client=None):
    client = client or _make_google_genai_client(args2)
    config = _gemini_config_from_args(args2, system_instruction=system_instruction, tools=tools, tool_config=tool_config)

    if args2.get("stream", False):
        chunks = client.models.generate_content_stream(model=model_name, contents=contents, config=config)
        text_chunks = []
        last_chunk = None
        for chunk in chunks:
            last_chunk = chunk
            chunk_text = _extract_gemini_text(chunk)
            if isinstance(chunk_text, str):
                text_chunks.append(chunk_text)
        return last_chunk, "".join(text_chunks)

    res = client.models.generate_content(model=model_name, contents=contents, config=config)
    return res, _extract_gemini_text(res)


class EvaluatorGemini(Evaluator):
    def __init__(self, client=None, **kwargs):
        super().__init__(**kwargs)
        self.client = client
        self._owns_client = client is None

    def _client(self, args2):
        if self.client is None:
            self.client = _make_google_genai_client(args2)
        return self.client

    def close(self):
        if self._owns_client and self.client is not None and hasattr(self.client, "close"):
            self.client.close()

    def eval(self, texts, **args):
        confDict = self.conf.to_dict()

        echo = args.get("echo", False)
        if echo:
            print(f"Configuration: {self.conf}")

        args2 = {**self.conf.to_dict(), **args}

        # Handle argument renames
        for k, v in confDict["argument_renames"].items():
            args2[v] = args2.get(v, args2.get(k, None))

        # Build prompt
        fullPrompt = confDict["prompt_delimiter"].join(confDict["prompts"])
        prompt = self.prompt_texts_combiner(fullPrompt, texts)

        if echo:
            print(f"Prompt: {prompt}")

        # Configure model
        model_name = args2.get("model", self.conf.model)
        system_instruction = args2.get("system_instruction", None)
        tools = args2.get("tools", None)
        tool_config = args2.get("tool_config", None)

        # Invoke Gemini
        self.llm_result = None
        res, text = _generate_with_google_genai(
            model_name=model_name,
            contents=prompt,
            args2=args2,
            system_instruction=system_instruction,
            tools=tools,
            tool_config=tool_config,
            client=self._client(args2),
        )
        self.llm_result = res

        if echo:
            print(f"LLM result: {res}")

        return self.post_process(text, form=args.get("form", None))
