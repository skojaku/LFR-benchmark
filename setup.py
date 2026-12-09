import os
import shutil
import subprocess
import sys
from pathlib import Path

from setuptools import setup
from setuptools.command.build_ext import build_ext
from setuptools.dist import Distribution

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "src" / "benchm.cpp"
EXE = "benchmark.exe" if sys.platform.startswith("win") else "benchmark"


def find_cxx():
    cxx = os.environ.get("CXX")
    candidates = [cxx.split()[0]] if cxx else []
    candidates += ["c++", "g++", "clang++"]
    for c in candidates:
        path = shutil.which(c)
        if path:
            return path
    raise RuntimeError(
        "A C++ compiler is required to build the LFR executable "
        "(install g++ or clang++, or set the CXX environment variable)."
    )


def compile_benchmark(out_dir):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / EXE
    cmd = [find_cxx(), "-O3", "-funroll-loops", "-o", str(out), str(SOURCE)]
    print("running", " ".join(cmd))
    subprocess.check_call(cmd)
    return out


class BuildBenchmark(build_ext):
    """Compile the C++ executable and place it in the lfr package."""

    def run(self):
        if self.inplace:  # editable install
            compile_benchmark(ROOT / "lfr")
        else:
            compile_benchmark(Path(self.build_lib) / "lfr")


try:
    from setuptools.command.bdist_wheel import bdist_wheel
except ImportError:  # setuptools < 70.1
    from wheel.bdist_wheel import bdist_wheel


class PlatformWheel(bdist_wheel):
    """The wheel holds a standalone executable: it depends on the platform, not on the Python version."""

    def get_tag(self):
        _, _, plat = super().get_tag()
        return "py3", "none", plat


class BinaryDistribution(Distribution):
    """Tell setuptools the wheel contains a platform-specific binary."""

    def has_ext_modules(self):
        return True


setup(cmdclass={"build_ext": BuildBenchmark, "bdist_wheel": PlatformWheel}, distclass=BinaryDistribution)
