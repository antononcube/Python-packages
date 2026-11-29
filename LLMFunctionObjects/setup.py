import setuptools

with open("README.md", "r") as fh:
    long_description = fh.read()

setuptools.setup(
    name="LLMFunctionObjects",
    version="0.3.0",
    author="Anton Antonov",
    author_email="antononcube@posteo.net",
    description="Large Language Models (LLMs) functions package.",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/antononcube/Python-packages/tree/main/LLMFunctionObjects",
    packages=setuptools.find_packages(),
    install_requires=[],
    extras_require={
        "openai": ["openai>=3.60.0,<4"],
        "gemini": ["google-genai>=3.6.1,<4"],
        "ollama": ["ollama>=0.6.3,<0.7"],
        "all": [
            "openai>=3.60.0,<4",
            "google-genai>=3.6.1,<4",
            "ollama>=0.6.3,<0.7",
        ],
    },
    classifiers=[
        "Intended Audience :: Science/Research",
        "Intended Audience :: Developers",
        "Programming Language :: Python :: 3",
        "Intended Audience :: Science/Research",
        "Intended Audience :: Developers",
        "Operating System :: OS Independent",
    ],
    license = "MIT AND (Apache-2.0 OR BSD-3-Clause)",
    keywords=["llm", "llm functions", "llm functors", "large language models", "openai", "chatgpt", 'gemini',
              "ml", "machine learning"],
    python_requires='>=3.11',
)
