#!/usr/bin/env python3
"""Summarise leaf clock latency and root times on selected final hold paths."""

import argparse
import hashlib
import json
from pathlib import Path
import re


def summarise(variant):
    soc = Path(__file__).resolve().parents[2]
    run = soc / "openlane/soc/runs" / ("soc-25mhz-T042-" + variant)
    sta = run / "53-openroad-stapostpnr"
    assert (sta / "state_out.json").is_file()
    out = soc / "reports/m6-l2/soc-T042" / ("attempt-" + variant)
    result = {}
    for corner in json.loads((run / "resolved.json").read_text())["STA_CORNERS"]:
        lines, starts = [], 0
        with (sta / corner / "min.rpt").open() as stream:
            for line in stream:
                if line.startswith("Startpoint:"):
                    starts += 1
                    if starts == 2:
                        break
                lines.append(line)
        text = "".join(lines)
        clock = (sta / corner / "clock.rpt").read_text()
        root = {}
        for pin in ("A", "X"):
            match = re.search(r"([-\d.]+)\s+([\^v]) clkbuf_0_clk/" + pin + r" ", text)
            assert match, (corner, pin, "Clock root not found; do not assume unchanged names")
            root[pin] = {"time_ns": float(match[1]), "edge": match[2]}
        latency = re.findall(r"^([-\d.]+)\s+([-\d.]+) latency$", clock, re.M)
        assert len(latency) == 2
        result[corner] = {
            "root_time_on_first_hold_path": root,
            "leaf_rise_latency_ns": list(map(float, latency[0])),
            "leaf_fall_latency_ns": list(map(float, latency[1])),
            "selected_startpoint": re.search(r"^Startpoint: (.*)", text, re.M)[1],
            "selected_endpoint": re.search(r"^Endpoint: (.*)", text, re.M)[1],
            "source_first_hold_path_sha256": hashlib.sha256(text.encode()).hexdigest(),
            "source_clock_rpt_sha256": hashlib.sha256(clock.encode()).hexdigest(),
        }
    (out / "clock-latency-selected.json").write_text(json.dumps({
        "scope": "Clock report min/max leaf latency; root cumulative rise/fall times are from the first printed hold path only, not a bound over all paths. Read together with full selected paths and explicit input/macro queries.",
        "source_code_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "corners": result,
    }, indent=2) + "\n")
    print(variant, json.dumps(result["max_ss_100C_1v60"]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("variant", choices=list("abcd"))
    summarise(parser.parse_args().variant)
