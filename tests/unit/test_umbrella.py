"""Tests for the lazy umbrella import contract and consumer layout examples."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_import_package_is_lazy_and_examples_work() -> None:
    code = (
        "import sys\n"
        "import pyseed\n"
        "assert 'pyseed._private.core' not in sys.modules\n"
        "assert 'pyseed._private.version' not in sys.modules\n"
        "assert 'pyseed.hello' not in sys.modules\n"
        "assert 'pyseed.hello_module' not in sys.modules\n"
        "assert pyseed.greet('Ada') == 'Hello, Ada!'\n"
        "assert pyseed.hello_package() == 'Hello from a package!'\n"
        "assert pyseed.hello_pyseed() == 'Hello from a single module!'\n"
        "try:\n"
        "    pyseed.__definitely_missing__\n"
        "except AttributeError:\n"
        "    pass\n"
        "else:\n"
        "    raise AssertionError('unknown attribute must raise AttributeError')\n"
    )
    env = dict(os.environ)
    env["PYTHONPATH"] = str(ROOT / "src")
    done = subprocess.run(  # noqa: S603
        [sys.executable, "-c", code],
        cwd=str(ROOT),
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert done.returncode == 0, done.stdout + done.stderr


def test_direct_example_module_imports() -> None:
    from pyseed.hello import hello_package
    from pyseed.hello.greeting import hello_package as greeting_hello
    from pyseed.hello_module import hello_pyseed

    assert hello_package is greeting_hello
    assert hello_package() == "Hello from a package!"
    assert hello_pyseed() == "Hello from a single module!"
