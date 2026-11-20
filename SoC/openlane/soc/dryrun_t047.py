#!/usr/bin/env python3
"""Read-only discovery in the pinned OpenLane image; writes JSON to stdout."""
import contextlib
import importlib.util
import io
import inspect
import json
from pathlib import Path
import subprocess

import openlane


def main():
    captured = io.StringIO()
    with contextlib.redirect_stdout(captured):
        spec = importlib.util.spec_from_file_location(
            "t047_reference_flow", Path(__file__).with_name("flow_t040.py"))
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    cls = module.SoCT040
    attrs = {}
    for name in dir(cls):
        value = getattr(cls, name)
        if isinstance(value, (list, tuple)) and value and all(
                isinstance(x, type) and hasattr(x, "id") for x in value):
            attrs[name] = [x.id for x in value]
    root = Path(openlane.__file__).parent
    terms = ["FP_OBSTRUCTIONS", "PL_SOFT_OBSTRUCTIONS",
             "FP_MACRO_HORIZONTAL_HALO", "MACROS"]
    matches = []
    snippets = []
    for p in sorted(root.rglob("*")):
        if p.suffix not in (".py", ".tcl") or not p.is_file():
            continue
        lines = p.read_text(errors="replace").splitlines()
        for i, line in enumerate(lines):
            if any(t in line for t in terms + ["instances", "orientation"]):
                matches.append(f"{p}:{i+1}: {line}")
            if "FP_OBSTRUCTIONS" in line:
                snippets.append({"file": str(p), "line": i+1,
                                 "context": lines[max(0,i-10):i+30]})
    variables = []
    from openlane.steps import Step
    for name in Step.factory.list():
        step = Step.factory.get(name)
        for v in step.config_vars:
            if v.name in terms:
                variables.append({"step": name, "name": v.name,
                                  "type": str(v.type), "description": v.description})
    from openlane.config import universal_flow_config_variables
    for v in universal_flow_config_variables:
        if v.name in terms:
            variables.append({"step": "universal", "name": v.name,
                              "type": str(v.type), "description": v.description})
    help_result = subprocess.run(["python3", str(Path(__file__).with_name("flow_t040.py")),
                                  "--help"], capture_output=True, text=True)
    extra_sources = {}
    for relative in ["scripts/openroad/cut_rows.tcl", "flows/sequential.py",
                     "scripts/openroad/floorplan.tcl"]:
        p = root / relative
        if p.exists():
            extra_sources[str(p)] = p.read_text()
    from openlane.common import Filter
    config_path = Path('/work/openlane/soc/runs/dry-T047-s1/resolved.json')
    effective = []
    if config_path.exists():
        config = json.loads(config_path.read_text())
        gates = {}
        ids = [step.id for step in cls.Steps]
        for pattern, variables in cls.gating_config_vars.items():
            for step_id in Filter([pattern]).filter(ids):
                gates[step_id] = variables
        effective = [step_id for step_id in ids if all(
            config[v] for v in gates.get(step_id, []))]
    from openlane.config import Macro
    print(json.dumps({"version": openlane.__version__, "class_attributes": attrs,
                      "numbered_steps": {k: list(enumerate(v, 1)) for k,v in attrs.items()},
                      "variables": variables, "matches": matches, "snippets": snippets,
                      "import_stdout": captured.getvalue(),
                      "extra_sources": extra_sources,
                      "macro_schema_source": inspect.getsource(Macro),
                      "effective_numbered_steps": list(enumerate(effective, 1)),
                      "cli_help": {"exit": help_result.returncode,
                                   "stdout": help_result.stdout, "stderr": help_result.stderr}},
                     indent=2, default=str))


if __name__ == "__main__":
    main()
