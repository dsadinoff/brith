"""Optional: compare Python and Perl output directly.

Runs only when BRITH_PERL_DIR points at a brith-perl checkout and its Perl
dependencies (Moo, Method::Signatures, common::sense, ...) are installed, e.g.

    BRITH_PERL_DIR=../brith-perl PERL5LIB=../brith-perl/local/lib/perl5 pytest
"""

import os
import subprocess
from pathlib import Path

import pytest

from brith.cli import encode_hebrew, summary

from .conftest import FIXTURES, run_cli

PERL_DIR = os.environ.get("BRITH_PERL_DIR")


def _perl_ok():
    if not PERL_DIR or not (Path(PERL_DIR) / "encodeHebrew").exists():
        return False
    probe = subprocess.run(
        ["perl", "-I", PERL_DIR, "-MH2BEncoder", "-e", "1"], cwd=PERL_DIR, capture_output=True
    )
    return probe.returncode == 0


pytestmark = pytest.mark.skipif(not _perl_ok(), reason="set BRITH_PERL_DIR with Perl deps installed")

INPUTS = ["pangram.ashkenaz", "Exodus.10.1-11.utf8"]
OPTION_SETS = [["-a"], ["-w"], ["-u"], ["-u", "-t", "-s"], ["-d"]]
MODES = ["ALL", "HEH_BCFT", "HEH_BGDCFT"]


def _perl(*args):
    res = subprocess.run(["perl", "./encodeHebrew", *args], cwd=PERL_DIR, capture_output=True, check=True)
    return res.stdout.decode("utf-8")


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize("opts", OPTION_SETS)
@pytest.mark.parametrize("name", INPUTS)
def test_encode_parity(name, opts, mode):
    path = str(FIXTURES / name)
    argv = ["-e", "CP", "-m", mode, *opts, path]
    assert run_cli(encode_hebrew.main, argv) == _perl(*argv)


@pytest.mark.parametrize("mode", MODES)
def test_summary_parity(mode):
    res = subprocess.run(["perl", "./tester.pl", "-e", "CP", "-m", mode], cwd=PERL_DIR,
                         capture_output=True, check=True)
    assert run_cli(summary.main, ["-e", "CP", "-m", mode]) == res.stdout.decode("utf-8")
