"""The checkout launcher lists every option of both commands in its help."""
import subprocess
import sys
from pathlib import Path

import pytest

from panos_toolbox.runtime import analyzer, capture

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "runtime_analyzer.py"


@pytest.mark.parametrize("args", [[], ["-h"], ["--help"]])
def test_launcher_help_lists_every_option_with_an_explanation(args):
    proc = subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True,
                          check=False)
    assert proc.returncode == 2
    for module in (capture, analyzer):
        for action in module.build_parser()._actions:
            assert action.help, f"{action.dest} has no help text"
            for option in action.option_strings:
                assert option in proc.stdout
