import os
import asyncio
import unittest
from types import SimpleNamespace
from LLMFunctionObjects.LLMFunctions import llm_chat
from LLMFunctionObjects.LLMFunctions import llm_configuration
from LLMFunctionObjects.Chat import Chat
from LLMFunctionObjects.EvaluatorChatGPT import EvaluatorChatGPT


class ChatGPTChats(unittest.TestCase):
    prompt = """
    You are Yoda. 
    Respond to ALL inputs in the voice of Yoda from Star Wars. 
    Be sure to ALWAYS use his distinctive style and syntax. Vary sentence length.
    """

    @unittest.skipUnless(
        os.getenv("LLM_LIVE_TESTS") == "1" and os.getenv("OPENAI_API_KEY"),
        "Set LLM_LIVE_TESTS=1 and OPENAI_API_KEY to run live provider tests.",
    )
    def test_chat1(self):
        chatObj = llm_chat(self.prompt, conf="ChatGPT")

        self.assertTrue(chatObj, Chat)

        self.assertTrue(chatObj.prompt(), self.prompt)

        self.assertTrue(isinstance(chatObj.eval("Hi! Who are you?"), str))

        self.assertTrue(isinstance(chatObj.eval("How many students did you have?"), str))

    def test_responses_request_and_streaming(self):
        class Responses:
            def __init__(self):
                self.calls = []

            def create(self, **kwargs):
                self.calls.append(kwargs)
                if kwargs.get('stream'):
                    return iter([
                        SimpleNamespace(type='response.output_text.delta', delta='hel'),
                        SimpleNamespace(type='response.output_text.delta', delta='lo'),
                    ])
                return SimpleNamespace(output_text='done', output=[])

        responses = Responses()
        client = SimpleNamespace(responses=responses)
        evaluator = EvaluatorChatGPT(conf=llm_configuration('ChatGPT'), client=client)
        self.assertEqual(evaluator.eval(['hello']), 'done')
        self.assertEqual(responses.calls[0]['input'][0]['content'], 'hello')
        self.assertIn('max_output_tokens', responses.calls[0])
        self.assertEqual(evaluator.eval(['hello'], stream=True), 'hello')

    def test_responses_tool_loop(self):
        call = SimpleNamespace(type='function_call', name='double', arguments='{"n": 4}', call_id='call_1')
        first = SimpleNamespace(id='response_1', output=[call], output_text='')
        second = SimpleNamespace(id='response_2', output=[], output_text='8')

        class Responses:
            def __init__(self):
                self.calls = []

            def create(self, **kwargs):
                self.calls.append(kwargs)
                return first if len(self.calls) == 1 else second

        responses = Responses()
        evaluator = EvaluatorChatGPT(
            conf=llm_configuration('ChatGPT'), client=SimpleNamespace(responses=responses)
        )
        result = evaluator.eval(['calculate'], tools=[{'type': 'function'}],
                                tool_handlers={'double': lambda n: n * 2})
        self.assertEqual(result, '8')
        self.assertEqual(responses.calls[1]['input'][0]['output'], '8')

    def test_async_responses_client(self):
        class Responses:
            async def create(self, **kwargs):
                return SimpleNamespace(output_text='async result', output=[])

        evaluator = EvaluatorChatGPT(
            conf=llm_configuration('ChatGPT'), client=SimpleNamespace(responses=Responses())
        )
        self.assertEqual(asyncio.run(evaluator.aeval(['hello'])), 'async result')


if __name__ == '__main__':
    unittest.main()
