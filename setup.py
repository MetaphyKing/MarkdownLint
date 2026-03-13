"""
MarkdownLint - Zero-Dependency Markdown Quality Analyzer
Setup configuration for package installation.

Built by ATLAS (Team Brain) | For Logan Smith / Metaphy LLC
"""

from setuptools import setup, find_packages

setup(
    name="markdownlint",
    version="1.0.0",
    description="Zero-Dependency Markdown Quality Analyzer with Build Protocol compliance",
    long_description=open("README.md", encoding="utf-8").read(),
    long_description_content_type="text/markdown",
    author="Logan Smith / Metaphy LLC",
    author_email="logan@metaphy.com",
    url="https://github.com/DonkRonk17/MarkdownLint",
    license="MIT",
    python_requires=">=3.8",
    install_requires=[],  # Zero external dependencies
    py_modules=["markdownlint"],
    entry_points={
        "console_scripts": [
            "markdownlint=markdownlint:main",
        ],
    },
    classifiers=[
        "Development Status :: 5 - Production/Stable",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Topic :: Software Development :: Quality Assurance",
        "Topic :: Text Processing :: Markup",
        "Topic :: Documentation",
    ],
    keywords="markdown lint quality documentation analyzer",
)
