import unittest
from types import SimpleNamespace

from LLMFunctionObjects.EvaluatorChatOllama import EvaluatorChatOllama
from LLMFunctionObjects.LLMFunctions import llm_configuration


class OllamaProviderTests(unittest.TestCase):
    def test_streaming_and_current_parameters(self):
        class Client:
            def __init__(self):
                self.calls = []

            def chat(self, **kwargs):
                self.calls.append(kwargs)
                return iter([
                    SimpleNamespace(message=SimpleNamespace(content='hel')),
                    SimpleNamespace(message=SimpleNamespace(content='lo')),
                ])

        client = Client()
        evaluator = EvaluatorChatOllama(conf=llm_configuration('ChatOllama'), client=client)
        schema = {'type': 'object', 'properties': {'answer': {'type': 'string'}}}
        self.assertEqual(evaluator.eval(['hi'], stream=True, think='low', logprobs=True, format=schema), 'hello')
        self.assertEqual(client.calls[0]['think'], 'low')
        self.assertTrue(client.calls[0]['logprobs'])
        self.assertEqual(client.calls[0]['format'], schema)

    def test_python_tool_loop(self):
        tool_call = SimpleNamespace(function=SimpleNamespace(name='add', arguments={'a': 2, 'b': 3}))
        first = SimpleNamespace(message=SimpleNamespace(content='', tool_calls=[tool_call]))
        second = SimpleNamespace(message=SimpleNamespace(content='5', tool_calls=[]))

        class Client:
            def __init__(self):
                self.calls = []

            def chat(self, **kwargs):
                self.calls.append(kwargs)
                return first if len(self.calls) == 1 else second

        def add(a, b):
            return a + b

        client = Client()
        evaluator = EvaluatorChatOllama(conf=llm_configuration('ChatOllama'), client=client)
        self.assertEqual(evaluator.eval(['add'], tools=[add]), '5')
        self.assertEqual(client.calls[1]['messages'][-1]['content'], '5')


if __name__ == '__main__':
    unittest.main()
