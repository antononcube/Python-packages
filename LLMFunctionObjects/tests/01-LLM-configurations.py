import unittest
from LLMFunctionObjects.LLMFunctions import llm_configuration
from LLMFunctionObjects.Configuration import Configuration


class LLMConfigurations(unittest.TestCase):
    pre3 = 'Use to GitHub table specification of the result if possible.'

    def test_config1(self):
        self.assertTrue(isinstance(llm_configuration(None).to_dict(), dict))

    def test_config2(self):
        self.assertTrue(isinstance(llm_configuration("openai"), Configuration))

    def test_config3(self):
        self.assertTrue(isinstance(llm_configuration(llm_configuration('openai', prompts=self.pre3)), Configuration))

    def test_config4(self):
        self.assertTrue(isinstance(llm_configuration('openai', prompts=self.pre3), Configuration))

    def test_config5(self):
        c1 = llm_configuration('OpenAI')
        c2 = llm_configuration('openai')
        self.assertTrue(c1.to_dict() == c2.to_dict())

    def test_config6(self):
        c6 = llm_configuration('openai', prompts=self.pre3)
        self.assertEqual(c6.prompts, [self.pre3, ])

    def test_config7(self):
        c7 = llm_configuration('chatgpt', temperature=1.1)
        self.assertEqual(c7.temperature, 1.1)
        self.assertEqual(c7.name, 'chatgpt')
        self.assertEqual(c7.model, 'gpt-5.5')

    def test_default_is_responses_configuration(self):
        conf = llm_configuration(None)
        self.assertEqual(conf.name, 'chatgpt')
        self.assertEqual(conf.argument_renames['max_tokens'], 'max_output_tokens')
        self.assertIsNone(conf.function)

    def test_provider_options_are_preserved(self):
        conf = llm_configuration('Gemini', api_version='v1beta', project='project', location='global')
        self.assertEqual(conf.api_version, 'v1beta')
        self.assertEqual(conf.project, 'project')
        self.assertEqual(conf.location, 'global')

    def test_config8(self):
        base_url = 'http://127.0.0.1:8080/v1'
        conf_llama = llm_configuration("ChatGPT", base_url=base_url)
        self.assertEqual(conf_llama.base_url, base_url)


if __name__ == '__main__':
    unittest.main()
