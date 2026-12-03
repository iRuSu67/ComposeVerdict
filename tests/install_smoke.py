"""Build a wheel, install it offline in a fresh venv, then run outside the checkout."""

import os
from pathlib import Path
import subprocess
import sys
import tempfile
import venv


def main():
    root = Path(__file__).resolve().parents[1]
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        subprocess.run([sys.executable, "-m", "pip", "wheel", "--no-deps", "-w", tmp, str(root)],
                       cwd=work, check=True)
        wheel, = work.glob("composeverdict-*.whl")
        venv.create(work / "env", with_pip=True)
        scripts = work / "env" / ("Scripts" if os.name == "nt" else "bin")
        python = scripts / ("python.exe" if os.name == "nt" else "python")
        env = {**os.environ, "PATH": str(scripts) + os.pathsep + os.environ["PATH"]}
        env.pop("PYTHONPATH", None)
        for command in (
            [python, "-m", "pip", "install", "--no-index", "--no-deps", wheel],
            [python, "-I", "-m", "composeverdict", "--help"],
            [scripts / ("composeverdict.exe" if os.name == "nt" else "composeverdict"), "--version"],
            [python, root / "tests" / "wrong_port_demo.py"],
        ):
            subprocess.run(command, cwd=work, env=env, check=True)


if __name__ == "__main__":
    main()
