"""
Setup script for Simple Agent - Multi-Agent Collaboration System
"""
from pathlib import Path
from setuptools import setup, find_packages

# Read version from package
VERSION = "1.0.0"

# Read README for long description
README_PATH = Path(__file__).parent / "README.md"
if README_PATH.exists():
    LONG_DESCRIPTION = README_PATH.read_text(encoding="utf-8")
else:
    LONG_DESCRIPTION = ""

setup(
    name="simple-agent",
    version=VERSION,
    description="Multi-Agent collaboration system with swarm intelligence, task decomposition, and intelligent scheduling",
    long_description=LONG_DESCRIPTION,
    long_description_content_type="text/markdown",
    author="song",
    license="Apache-2.0",
    license_files=["LICENSE"],
    url="https://github.com/song/simple-agent",
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: Apache Software License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Topic :: Scientific/Engineering :: Artificial Intelligence",
        "Topic :: Software Development :: Libraries :: Python Modules",
    ],
    python_requires=">=3.10",
    packages=find_packages(where="server"),
    package_dir={"": "server"},
    include_package_data=True,
    package_data={
        "simple_agent": ["configs/**/*.yaml"],
    },
    install_requires=[
        "fastapi>=0.100.0",
        "uvicorn[standard]>=0.23.0",
        "requests>=2.28.0",
        "httpx>=0.24.0",
        "pydantic>=2.0.0",
        "python-multipart>=0.0.6",
        "openai>=1.0.0",
        "tiktoken>=0.5.0",
        "python-dotenv>=1.0.0",
        "pyyaml>=6.0",
        "rich>=13.0.0",
        "websockets>=11.0",
    ],
    extras_require={
        "dev": [
            "pytest>=7.0.0",
            "pytest-asyncio>=0.21.0",
            "pytest-cov>=4.0.0",
            "ruff>=0.1.0",
        ],
    },
    entry_points={
        "console_scripts": [
            "simple-agent=cli.main:main",
        ],
    },
)
