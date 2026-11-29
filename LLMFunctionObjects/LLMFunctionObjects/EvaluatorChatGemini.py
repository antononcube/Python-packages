from LLMFunctionObjects.EvaluatorChat import EvaluatorChat
from LLMFunctionObjects.EvaluatorGemini import (
    _generate_with_google_genai,
    _make_google_genai_client,
)


class EvaluatorChatGemini(EvaluatorChat):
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

        # Build context
        delim = confDict["prompt_delimiter"] or "\n"
        context = self.context or ""
        fullPrompt = delim.join(confDict["prompts"])
        if fullPrompt and context:
            context = delim.join([fullPrompt, context])
        elif fullPrompt:
            context = fullPrompt

        if echo:
            print(f"Context: {context}")

        # Form messages
        messages = self.prompt_texts_combiner(prompt="", texts=texts, context=context)

        if echo:
            print(f"Messages: {messages}")

        # Extract system instruction if present
        system_instruction = None
        if messages and list(messages[0].keys())[0] == self.system_role:
            system_instruction = list(messages[0].values())[0]
            messages = messages[1:]

        # Map roles to Gemini format
        res_messages = []
        for d in messages:
            role, content = list(d.items())[0]
            if role == self.assistant_role:
                role = "model"
            elif role == self.user_role:
                role = "user"
            res_messages.append({"role": role, "parts": content if isinstance(content, list) else [content]})

        model_name = args2.get("model", self.conf.model)
        tools = args2.get("tools", None)
        tool_config = args2.get("tool_config", None)

        self.llm_result = None
        res, text = _generate_with_google_genai(
            model_name=model_name,
            contents=res_messages,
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
