"""OpenAI Responses API evaluator."""

import json
import inspect

from LLMFunctionObjects.EvaluatorChat import EvaluatorChat


class EvaluatorChatGPT(EvaluatorChat):
    """Evaluate chat messages through an injected or lazily-created OpenAI client."""

    def __init__(self, client=None, **kwargs):
        super().__init__(**kwargs)
        self.client = client
        self._owns_client = client is None

    def _client(self):
        if self.client is None:
            try:
                from openai import OpenAI
            except ImportError as exc:
                raise ImportError(
                    "OpenAI support requires the optional dependency. "
                    "Install LLMFunctionObjects[openai]."
                ) from exc
            client_args = {}
            if self.conf.api_key is not None:
                client_args["api_key"] = self.conf.api_key
            if self.conf.base_url is not None:
                client_args["base_url"] = self.conf.base_url
            if self.conf.timeout is not None:
                client_args["timeout"] = self.conf.timeout
            if self.conf.max_retries is not None:
                client_args["max_retries"] = self.conf.max_retries
            self.client = OpenAI(**client_args)
        return self.client

    def close(self):
        """Close an internally-created HTTP client, if the SDK exposes ``close``."""
        if self._owns_client and self.client is not None and hasattr(self.client, "close"):
            self.client.close()

    def prompt_texts_combiner(self, prompt, texts, **kwargs):
        messages = super().prompt_texts_combiner(prompt, texts, **kwargs)
        result = []
        for message in messages:
            for role, content in message.items():
                # Responses uses ``developer`` rather than ``system`` for app instructions.
                result.append({"role": "developer" if role == self.system_role else role,
                               "content": content})
        return result

    @staticmethod
    def _response_text(response):
        text = getattr(response, "output_text", None)
        if text is not None:
            return text
        if isinstance(response, dict):
            return response.get("output_text", response)
        return response

    @staticmethod
    def _stream_text(stream):
        chunks = []
        last_event = None
        for event in stream:
            last_event = event
            event_type = getattr(event, "type", None)
            delta = getattr(event, "delta", None)
            if event_type == "response.output_text.delta" and isinstance(delta, str):
                chunks.append(delta)
            elif isinstance(event, dict) and event.get("type") == "response.output_text.delta":
                chunks.append(event.get("delta", ""))
        return last_event, "".join(chunks)

    @staticmethod
    def _field(item, name, default=None):
        return item.get(name, default) if isinstance(item, dict) else getattr(item, name, default)

    def _function_calls(self, response):
        output = self._field(response, "output", [])
        return [item for item in output or [] if self._field(item, "type") == "function_call"]

    def _run_tools(self, response, request, handlers, max_rounds):
        """Execute explicitly provided local functions for Responses tool calls."""
        for _ in range(max_rounds):
            calls = self._function_calls(response)
            if not calls:
                return response
            outputs = []
            for call in calls:
                name = self._field(call, "name")
                handler = handlers.get(name)
                if handler is None:
                    raise ValueError(f"No tool handler registered for OpenAI function {name!r}.")
                arguments = self._field(call, "arguments", "{}")
                value = handler(**(json.loads(arguments) if isinstance(arguments, str) else arguments))
                outputs.append({"type": "function_call_output",
                                "call_id": self._field(call, "call_id"),
                                "output": json.dumps(value, default=str)})
            continuation = {"model": request["model"], "input": outputs,
                            "previous_response_id": self._field(response, "id")}
            for key in ("tools", "tool_choice"):
                if key in request:
                    continuation[key] = request[key]
            response = self._client().responses.create(**continuation)
        raise RuntimeError("OpenAI tool loop exceeded max_tool_rounds.")

    def _request(self, texts, args):
        conf_dict = self.conf.to_dict()
        args2 = {**conf_dict, **args}
        messages = self.prompt_texts_combiner(
            conf_dict["prompt_delimiter"].join(conf_dict["prompts"]), texts
        )
        request = {"model": args2.get("model", self.conf.model), "input": messages}
        for source, target in (("max_tokens", "max_output_tokens"), ("stop_tokens", "stop")):
            value = args2.get(target, args2.get(source))
            if value is not None:
                request[target] = value
        for key in ("temperature", "top_p", "tools", "tool_choice", "text", "reasoning",
                    "verbosity", "metadata", "store", "previous_response_id", "user"):
            value = args2.get(key)
            if value is not None and value != []:
                request[key] = value
        return args2, request

    def eval(self, texts, **args):
        args2, request = self._request(texts, args)

        if args2.get("stream", False):
            request["stream"] = True
            last_event, text = self._stream_text(self._client().responses.create(**request))
            self.llm_result = last_event
            return self.post_process(text, form=args.get("form", None))

        response = self._client().responses.create(**request)
        handlers = args.get("tool_handlers")
        if handlers:
            response = self._run_tools(response, request, handlers, args.get("max_tool_rounds", 8))
        self.llm_result = response
        return self.post_process(self._response_text(response), form=args.get("form", None))

    async def aeval(self, texts, **args):
        """Async counterpart for an injected :class:`openai.AsyncOpenAI` client."""
        args2, request = self._request(texts, args)
        if args2.get("stream", False):
            request["stream"] = True
            stream = await self._client().responses.create(**request)
            chunks = []
            last_event = None
            async for event in stream:
                last_event = event
                if self._field(event, "type") == "response.output_text.delta":
                    chunks.append(self._field(event, "delta", ""))
            self.llm_result = last_event
            return self.post_process("".join(chunks), form=args.get("form", None))

        response = await self._client().responses.create(**request)
        handlers = args.get("tool_handlers")
        if handlers:
            for _ in range(args.get("max_tool_rounds", 8)):
                calls = self._function_calls(response)
                if not calls:
                    break
                outputs = []
                for call in calls:
                    name = self._field(call, "name")
                    handler = handlers.get(name)
                    if handler is None:
                        raise ValueError(f"No tool handler registered for OpenAI function {name!r}.")
                    arguments = self._field(call, "arguments", "{}")
                    value = handler(**(json.loads(arguments) if isinstance(arguments, str) else arguments))
                    if inspect.isawaitable(value):
                        value = await value
                    outputs.append({"type": "function_call_output",
                                    "call_id": self._field(call, "call_id"),
                                    "output": json.dumps(value, default=str)})
                response = await self._client().responses.create(
                    model=request["model"], input=outputs,
                    previous_response_id=self._field(response, "id"),
                )
            else:
                if self._function_calls(response):
                    raise RuntimeError("OpenAI tool loop exceeded max_tool_rounds.")
        self.llm_result = response
        return self.post_process(self._response_text(response), form=args.get("form", None))
