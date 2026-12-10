import os
import re
import pytest
import shutil
import subprocess
from types import ModuleType
from beancount import loader
from importlib.metadata import version


@pytest.fixture(scope="session")
def beancount_loader() -> ModuleType:
    """Validate the reference package once before loading differential scenarios."""
    if version("beancount") != "3.2.0":
        raise RuntimeError("Differential tests require beancount==3.2.0")
    return loader


@pytest.fixture(scope="session")
def hledger_binary() -> str:
    """Resolve and validate the reference executable once per test session."""
    binary = os.environ.get("HLEDGER") or shutil.which("hledger")
    if binary is None:
        raise RuntimeError("Mandatory reference engine hledger 1.42.1 is missing; set HLEDGER")
    release = subprocess.run([binary, "--version"], check=True, capture_output=True, text=True, timeout=10).stdout
    if not re.match(r"hledger 1\.42\.1(?:,|\s)", release):
        raise RuntimeError(f"Expected hledger 1.42.1, got {release}")
    return binary
