import os
import unittest
from types import SimpleNamespace
from LLMFunctionObjects.LLMFunctions import llm_chat
from LLMFunctionObjects.LLMFunctions import llm_configuration
from LLMFunctionObjects.Chat import Chat
from LLMFunctionObjects.EvaluatorChatGemini import EvaluatorChatGemini


class GeminiChats(unittest.TestCase):
    prompt = """
    You are Yoda. 
    Respond to ALL inputs in the voice of Yoda from Star Wars. 
    Be sure to ALWAYS use his distinctive style and syntax. Vary sentence length.
    """

    @unittest.skipUnless(
        os.getenv("LLM_LIVE_TESTS") == "1" and os.getenv("GOOGLE_API_KEY", os.getenv("GEMINI_API_KEY")),
        "Set LLM_LIVE_TESTS=1 and a Gemini API key to run live provider tests.",
    )
    def test_chat1(self):
        chatObj = llm_chat(self.prompt, conf="ChatGemini")

        self.assertTrue(chatObj, Chat)

        self.assertTrue(chatObj.prompt(), self.prompt)

        self.assertTrue(isinstance(chatObj.eval("Hi! Who are you?"), str))

        self.assertTrue(isinstance(chatObj.eval("How many students did you have?"), str))

    def test_injected_client_receives_typed_chat_messages(self):
        class Models:
            def __init__(self):
                self.calls = []

            def generate_content(self, **kwargs):
                self.calls.append(kwargs)
                return SimpleNamespace(text='mock Gemini response')

        models = Models()
        evaluator = EvaluatorChatGemini(
            conf=llm_configuration('ChatGemini', api_version='v1'),
            client=SimpleNamespace(models=models),
            context='be concise',
        )
        self.assertEqual(evaluator.eval(['hello']), 'mock Gemini response')
        self.assertEqual(models.calls[0]['contents'][0]['role'], 'user')


if __name__ == '__main__':
    unittest.main()
