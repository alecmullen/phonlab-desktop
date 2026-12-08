"""`data` and the parts of `core` that read and organize a project are meant to move
into the phonlab library, where there is no desktop app, so they must not import the
app's `ui` or `bootstrap`, nor Qt."""

import json
import subprocess
import sys
from pathlib import Path

PORTABLE = (
    "data",
    "core.annotation",
    "core.import_metadata",
    "core.import_words",
    "core.project",
    "core.project_layout",
    "core.read_project",
    "core.read_tiers",
)
FORBIDDEN = ("ui", "bootstrap", "PyQt6")


SOURCE = Path(__file__).parents[1] / "src"


def modules_imported(package: str) -> list[str]:
    """The forbidden modules that loading every module of `package` imports, in a
    fresh interpreter"""
    folder = SOURCE / package.replace(".", "/")
    names = sorted(
        ".".join(f.relative_to(SOURCE).with_suffix("").parts)
        for f in folder.rglob("*.py")
        if f.name != "__init__.py"
    )
    code = (
        f"import sys, json, importlib; sys.path.insert(0, {str(SOURCE)!r}); "
        f"[importlib.import_module(n) for n in {names!r}]; "
        f"top = {FORBIDDEN!r}; "
        "print(json.dumps(sorted(n for n in sys.modules if n.split('.')[0] in top)))"
    )
    result = subprocess.run(
        [sys.executable, "-I", "-c", code], capture_output=True, text=True, check=True
    )
    return json.loads(result.stdout)


def test_the_portable_layers_need_nothing_of_the_desktop_app():
    present = [p for p in PORTABLE if (SOURCE / p.replace(".", "/")).is_dir()]
    assert {p: modules_imported(p) for p in present} == {p: [] for p in present}
