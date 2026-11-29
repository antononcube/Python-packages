import importlib
import json

from LLMFunctionObjects.Evaluator import Evaluator


def _extract_ollama_text(res):
    if isinstance(res, dict):
        if "response" in res:
            return res["response"]
        if "message" in res and isinstance(res["message"], dict):
            return res["message"].get("content", res)
    if hasattr(res, "response"):
        return res.response
    if hasattr(res, "message") and hasattr(res.message, "content"):
        return res.message.content
    return res


def _import_ollama():
    try:
        return importlib.import_module("ollama")
    except ImportError as exc:
        raise ImportError(
            "Ollama support requires the optional dependency. "
            "Install LLMFunctionObjects[ollama]."
        ) from exc


def _make_ollama_client(conf):
    ollama = _import_ollama()
    client_args = {}
    if conf.base_url is not None:
        client_args["host"] = conf.base_url
    if conf.timeout is not None:
        client_args["timeout"] = conf.timeout
    return ollama.Client(**client_args)


def _field(value, name, default=None):
    return value.get(name, default) if isinstance(value, dict) else getattr(value, name, default)


def _ollama_tool_handlers(tools, supplied_handlers):
    handlers = dict(supplied_handlers or {})
    for tool in tools or []:
        if callable(tool):
            handlers.setdefault(tool.__name__, tool)
    return handlers


def _run_ollama_tools(client, response, messages, request, tools, handlers, max_rounds):
    """Execute Python tool callables and feed their results back to Ollama."""
    handlers = _ollama_tool_handlers(tools, handlers)
    for _ in range(max_rounds):
        message = _field(response, "message", {})
        calls = _field(message, "tool_calls", []) or []
        if not calls:
            return response
        if hasattr(message, "model_dump"):
            message = message.model_dump(exclude_none=True)
        elif not isinstance(message, dict):
            message = {
                "content": _field(message, "content", ""),
                "tool_calls": calls,
            }
        messages.append({"role": "assistant", **message})
        for call in calls:
            function = _field(call, "function", {})
            name = _field(function, "name")
            arguments = _field(function, "arguments", {})
            if isinstance(arguments, str):
                arguments = json.loads(arguments)
            handler = handlers.get(name)
            if handler is None:
                raise ValueError(f"No tool handler registered for Ollama function {name!r}.")
            value = handler(**arguments)
            messages.append({"role": "tool", "tool_name": name,
                             "content": json.dumps(value, default=str)})
        response = client.chat(messages=messages, tools=tools, **request)
    raise RuntimeError("Ollama tool loop exceeded max_tool_rounds.")


class EvaluatorOllama(Evaluator):
    def __init__(self, client=None, **kwargs):
        super().__init__(**kwargs)
        self.client = client
        self._owns_client = client is None

    def _client(self):
        if self.client is None:
            self.client = _make_ollama_client(self.conf)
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

        fullPrompt = confDict["prompt_delimiter"].join(confDict["prompts"])
        prompt = self.prompt_texts_combiner(fullPrompt, texts)

        if echo:
            print(f"Prompt: {prompt}")

        model_name = args2.get("model", self.conf.model)

        known_params = set(self.conf.known_params or [])
        args3 = {k: v for k, v in args2.items() if k in known_params}
        args3["model"] = model_name
        args3["prompt"] = prompt

        self.llm_result = None
        res = self._client().generate(**args3)
        if args3.get("stream", False):
            chunks = list(res)
            self.llm_result = chunks[-1] if chunks else None
            return self.post_process("".join(str(_extract_ollama_text(chunk)) for chunk in chunks),
                                     form=args.get("form", None))
        self.llm_result = res

        if echo:
            print(f"LLM result: {res}")

        return self.post_process(_extract_ollama_text(res), form=args.get("form", None))
