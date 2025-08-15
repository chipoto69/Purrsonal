"""Setup script for Purrsonal"""

from setuptools import setup, find_packages
from pathlib import Path

# Read README for long description
readme_file = Path(__file__).parent / "README.md"
long_description = ""
if readme_file.exists():
    long_description = readme_file.read_text()

setup(
    name="purrsonal",
    version="0.1.0",
    author="Your Name",
    description="Terminal-based knowledge management super app",
    long_description=long_description,
    long_description_content_type="text/markdown",
    packages=find_packages(),
    python_requires=">=3.8",
    install_requires=[
        "textual>=1.0.0",
        "rich>=13.9.4",
        "toml>=0.10.2",
        "pyyaml>=6.0.2",
        "watchdog>=6.0.0",
        "aiofiles>=24.1.0",
        "python-dotenv>=1.0.1",
        "click>=8.1.8",
        "markdown>=3.7",
        "pygments>=2.18.0",
    ],
    extras_require={
        "dev": [
            "textual-dev>=1.7.0",
        ]
    },
    entry_points={
        "console_scripts": [
            "purr=scripts.purr:cli",
        ],
    },
    scripts=["scripts/purr"],
    classifiers=[
        "Development Status :: 3 - Alpha",
        "Environment :: Console",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Topic :: Text Processing :: Markup :: Markdown",
    ],
)