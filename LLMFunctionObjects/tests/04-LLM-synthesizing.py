import os
import unittest
from LLMFunctionObjects.LLMFunctions import llm_synthesize
from LLMFunctionObjects.LLMFunctions import llm_configuration
from LLMFunctionObjects.LLMFunctions import llm_evaluator


@unittest.skipUnless(
    os.getenv("LLM_LIVE_TESTS") == "1",
    "Set LLM_LIVE_TESTS=1 to run live provider tests.",
)
class LLMFunctionsTests(unittest.TestCase):

    def test_synth1(self):
        s1 = llm_synthesize(["Answer as the character Yoda from Star Wars.", "Who are you?"])
        self.assertTrue(isinstance(s1, str))

    def test_synth2(self):
        s2 = llm_synthesize([lambda x: f"What is the short biography and discography of the artist {x}?", "Boris Brejcha"], e='Gemini')
        self.assertTrue(isinstance(s2, str))

    def test_synth3(self):
        s3 = llm_synthesize("What is the population of Brazil?")
        self.assertTrue(isinstance(s3, str))


if __name__ == '__main__':
    unittest.main()
