#!/usr/bin/env python3
"""Explain what is still wrong in one OpenLane run of the NNA, net by net.

The flow's metrics only count violating pins. This script reads the reports
the flow already wrote and answers the questions needed to plan the next run:
which nets violate the slew or capacitance limit, which cell drives each of
them, what hangs on the net, in which corners, by how much; which nets have
antenna violations; and which deferred errors made the flow stop.

Run it from SoC/ (Linux or Windows Python, no extra packages):

    python3 openlane/analyze_run.py openlane/nna/runs/m6-50mhz-10
    python3 openlane/analyze_run.py openlane/nna/runs/m6-50mhz-09 --slew-limit 0.75
    python3 openlane/analyze_run.py <run> --json      # machine readable
    python3 openlane/analyze_run.py <run> --check     # exit 1 unless clean

It never modifies the run directory.
"""
import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

# Output pins of the sky130_fd_sc_hd cells that appear in a mapped netlist.
OUTPUT_PINS = {"X", "Y", "Q", "Q_N", "COUT", "SUM", "Z", "GCLK", "HI", "LO"}
LIB_PREFIX = "sky130_fd_sc_hd__"
SIGNOFF_KEYS = [
    "timing__setup_vio__count", "timing__hold_vio__count",
    "design__max_slew_violation__count", "design__max_cap_violation__count",
    "antenna__violating__nets", "antenna__violating__pins",
    "magic__drc_error__count", "klayout__drc_error__count",
    "route__drc_errors", "design__lvs_error__count",
]


def last_step(run, suffix):
    """Highest-numbered step directory whose name ends with -<suffix>."""
    matches = [p for p in run.iterdir()
               if p.is_dir() and re.fullmatch(r"\d+-" + re.escape(suffix), p.name)]
    return max(matches, key=lambda p: int(p.name.split("-")[0])) if matches else None


def load_metrics(run):
    """Metrics of the finished flow, and where they came from.

    A run that ends with a deferred error has no final/ directory; its last
    step still carries the complete metrics in state_out.json.
    """
    final = run / "final" / "metrics.json"
    if final.exists():
        return json.loads(final.read_text()), final
    steps = sorted((p for p in run.iterdir()
                    if p.is_dir() and re.match(r"\d+-", p.name) and (p / "state_out.json").exists()),
                   key=lambda p: int(p.name.split("-")[0]))
    if not steps:
        return None, None
    source = steps[-1] / "state_out.json"
    return json.loads(source.read_text())["metrics"], source


def clean_name(name):
    """Net or instance name as the reports print it (no Verilog escape)."""
    return name.strip().lstrip("\\").strip()


def parse_netlist(path):
    """Return (instances, nets): instance -> (cell, {pin: net}); net -> [(instance, pin)]."""
    text = path.read_text()
    instances, nets = {}, defaultdict(list)
    for match in re.finditer(r"^\s*(sky130_\w+)\s+(\S+)\s*\((.*?)\);", text, re.S | re.M):
        cell, name, body = match.group(1), clean_name(match.group(2)), match.group(3)
        pins = {pin: clean_name(net)
                for pin, net in re.findall(r"\.(\w+)\s*\(\s*(.*?)\s*\)", body, re.S)}
        instances[name] = (cell, pins)
        for pin, net in pins.items():
            if net:
                nets[net].append((name, pin))
    return instances, nets


def parse_check_section(text, title):
    """Rows (pin, limit, value, slack) of one design-rule section of checks.rpt."""
    lines = text.splitlines()
    rows = []
    for index, line in enumerate(lines):
        if line.strip() != title:
            continue
        for row in lines[index + 1:]:
            fields = row.split()
            if len(fields) in (4, 5) and fields[-1] == "(VIOLATED)":
                # OpenSTA leaves the slack column empty in some rows (seen for
                # fanout 11 against a limit of 10), so recompute it then.
                limit, value = float(fields[1]), float(fields[2])
                rows.append((fields[0], limit, value, float(fields[3]) if len(fields) == 5 else limit - value))
            elif rows and not fields:
                break
            elif fields and (fields[0].startswith("===") or fields[0] == "max"):
                break
        break
    return rows


def net_of_pin(pin, instances):
    """Net a reported pin sits on; a top-level port is its own net."""
    if "/" not in pin:
        return pin
    name, pin_name = pin.rsplit("/", 1)
    cell_pins = instances.get(name)
    return cell_pins[1].get(pin_name) if cell_pins else None


def describe_net(net, instances, nets):
    """Driver and loads of a net, from the final netlist."""
    driver, loads = None, []
    for name, pin in nets.get(net, []):
        cell = instances[name][0]
        if pin in OUTPUT_PINS and driver is None:
            driver = {"instance": name, "pin": pin, "cell": cell.replace(LIB_PREFIX, "")}
        else:
            loads.append(cell.replace(LIB_PREFIX, ""))
    return {
        "driver": driver or {"instance": "(port or unknown)", "pin": "", "cell": ""},
        "load_count": len(loads),
        "loads": dict(sorted(Counter(loads).items())),
    }


def group_by_net(rows_by_corner, instances, nets, limit_override=None):
    """Turn per-corner pin rows into one entry per violating net."""
    grouped = {}
    for corner, rows in rows_by_corner.items():
        for pin, limit, value, _slack in rows:
            limit_used = limit_override if limit_override is not None else limit
            if value <= limit_used:
                continue
            net = net_of_pin(pin, instances) or "(pin %s not in netlist)" % pin
            entry = grouped.setdefault(net, {"net": net, "limit": limit_used, "corners": {}, "pins": set()})
            entry["corners"][corner] = max(entry["corners"].get(corner, 0.0), value)
            entry["pins"].add(pin)
    result = []
    for net, entry in grouped.items():
        worst = max(entry["corners"].values())
        result.append({
            "net": net,
            "limit": entry["limit"],
            "worst": worst,
            "percent_over": round((worst / entry["limit"] - 1) * 100, 1),
            "corners": dict(sorted(entry["corners"].items())),
            "pin_count": len(entry["pins"]),
            **describe_net(net, instances, nets),
        })
    return sorted(result, key=lambda item: -item["worst"])


def parse_antenna_summary(path):
    """One entry per net of the antenna summary table (worst pin first)."""
    by_net = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.startswith("│"):
            continue
        fields = [field.strip() for field in line.strip("│").split("│")]
        if len(fields) != 6:
            continue
        try:
            ratio, partial, required = float(fields[0]), float(fields[1]), float(fields[2])
        except ValueError:
            continue
        net = fields[3].replace("\\", "")
        entry = by_net.setdefault(net, {"net": net, "worst_ratio": 0.0, "pins": [], "layers": set(),
                                        "partial": 0.0, "required": required})
        entry["pins"].append(fields[4])
        entry["layers"].add(fields[5])
        if ratio > entry["worst_ratio"]:
            entry["worst_ratio"], entry["partial"], entry["required"] = ratio, partial, required
    result = []
    for entry in by_net.values():
        entry["layers"] = sorted(entry["layers"])
        result.append(entry)
    return sorted(result, key=lambda item: -item["worst_ratio"])


def deferred_errors(console_log):
    """Text of the deferred-error block of the console log, as a list of lines."""
    if not console_log or not console_log.exists():
        return None
    lines = console_log.read_text(encoding="utf-8", errors="replace").splitlines()
    block, inside = [], False
    for line in lines:
        if "deferred errors" in line:
            inside = True
            continue
        if inside:
            if "OpenLane will now quit" in line:
                break
            text = re.sub(r"\s+\S+\.py:\d+\s*$", "", line)
            text = re.sub(r"^\[[0-9:]+\]\s+\w+\s+", "", text).strip()
            if text and text != "encountered:":
                block.append(text)
    return block


def analyse(run, slew_limit=None, console_log=None, exit_file=None):
    metrics, metrics_source = load_metrics(run)
    netlist_step = last_step(run, "openroad-fillinsertion") or last_step(run, "openroad-detailedrouting")
    netlist = netlist_step / "nna.nl.v" if netlist_step else None
    instances, nets = parse_netlist(netlist) if netlist and netlist.exists() else ({}, {})

    sta = last_step(run, "openroad-stapostpnr")
    slew_rows, cap_rows, fanout_pins = {}, {}, {}
    if sta:
        for corner_dir in sorted(p for p in sta.iterdir() if (p / "checks.rpt").exists()):
            text = (corner_dir / "checks.rpt").read_text()
            slew_rows[corner_dir.name] = parse_check_section(text, "max slew")
            cap_rows[corner_dir.name] = parse_check_section(text, "max capacitance")
            fanout_pins[corner_dir.name] = len(parse_check_section(text, "max fanout"))

    report_limits = sorted({row[1] for rows in slew_rows.values() for row in rows})
    slew_nets = group_by_net(slew_rows, instances, nets, slew_limit)
    cap_nets = group_by_net(cap_rows, instances, nets)

    # Was a violating net already above the limit before detailed routing?
    pre = None
    mid_steps = [p for p in run.iterdir() if p.is_dir() and re.fullmatch(r"\d+-openroad-stamidpnr(-\d+)?", p.name)]
    if mid_steps:
        mid = max(mid_steps, key=lambda p: int(p.name.split("-")[0]))
        if (mid / "checks.rpt").exists():
            pre_rows = parse_check_section((mid / "checks.rpt").read_text(), "max slew")
            pre = {"step": mid.name, "nets": {}}
            for pin, limit, value, _slack in pre_rows:
                net = net_of_pin(pin, instances)
                if net:
                    old = pre["nets"].get(net, (limit, 0.0))
                    pre["nets"][net] = (limit, max(old[1], value))
            for item in slew_nets:
                item["pre_route"] = pre["nets"].get(item["net"])

    antenna_step = last_step(run, "openroad-checkantennas-1") or last_step(run, "openroad-checkantennas")
    antenna_file = antenna_step / "reports" / "antenna_summary.rpt" if antenna_step else None
    antenna = parse_antenna_summary(antenna_file) if antenna_file and antenna_file.exists() else None

    corners = {}
    if metrics:
        for key, value in metrics.items():
            match = re.fullmatch(r"(timing__setup__ws|timing__hold__ws)__corner:(.+)", key)
            if match:
                corners.setdefault(match.group(2), {})[match.group(1)] = value

    signoff = {key: (metrics.get(key) if metrics else None) for key in SIGNOFF_KEYS}
    exit_code = None
    if exit_file and exit_file.exists():
        text = exit_file.read_text().strip()
        exit_code = int(text) if re.fullmatch(r"-?\d+", text) else None

    problems = []
    if metrics is None:
        problems.append("no metrics found")
    for key in SIGNOFF_KEYS:
        if signoff[key] is None:
            problems.append("%s missing" % key)
        elif signoff[key] != 0:
            problems.append("%s = %s" % (key, signoff[key]))
    if not sta:
        problems.append("no post-route STA step")
    config_file = run / "resolved.json"
    expected_corners = json.loads(config_file.read_text()).get("STA_CORNERS", []) if config_file.exists() else []
    if not expected_corners:
        problems.append("configured STA corners missing")
    for corner in expected_corners:
        checks = sta / corner / "checks.rpt" if sta else None
        if checks is None or not checks.exists():
            problems.append("post-route checks missing: %s" % corner)
        else:
            report = checks.read_text()
            for label in ("max slew", "max cap"):
                count = re.search(re.escape(label) + r" violation count\s+(\d+)", report)
                if count is None:
                    problems.append("%s count missing: %s" % (label, corner))
                elif int(count.group(1)):
                    problems.append("%s violations in report: %s" % (label, corner))
        for key in ("timing__setup__ws", "timing__hold__ws",
                    "timing__setup_vio__count", "timing__hold_vio__count",
                    "design__max_slew_violation__count", "design__max_cap_violation__count"):
            value = metrics.get("%s__corner:%s" % (key, corner)) if metrics else None
            if value is None:
                problems.append("%s missing: %s" % (key, corner))
            elif (key.endswith("__ws") and value < 0) or (key.endswith("__count") and value != 0):
                problems.append("%s violates: %s" % (key, corner))
    if slew_limit is not None:
        problems.append("slew override is diagnostic only; signoff uses original limits")
    if slew_nets:
        problems.append("max slew: %d net(s)" % len(slew_nets))
    if cap_nets:
        problems.append("max capacitance: %d net(s)" % len(cap_nets))
    if antenna is None:
        problems.append("antenna summary missing")
    elif antenna:
        problems.append("antenna: %d net(s)" % len(antenna))
    final_present = (run / "final" / "metrics.json").exists()
    if not final_present:
        problems.append("flow produced no final/ directory")
    if exit_code is None:
        problems.append("flow exit code unknown")
    elif exit_code != 0:
        problems.append("flow exit code %d" % exit_code)

    return {
        "run": run.name,
        "metrics_source": str(metrics_source) if metrics_source else None,
        "netlist": str(netlist) if netlist else None,
        "final_directory_present": final_present,
        "exit_code": exit_code,
        "deferred_errors": deferred_errors(console_log),
        "signoff_metrics": signoff,
        "worst_setup_slack_ns": min((c["timing__setup__ws"] for c in corners.values() if c.get("timing__setup__ws") is not None), default=None),
        "worst_hold_slack_ns": min((c["timing__hold__ws"] for c in corners.values() if c.get("timing__hold__ws") is not None), default=None),
        "corners": dict(sorted(corners.items())),
        "slew_limits_in_reports": report_limits,
        "slew_limit_used": slew_limit if slew_limit is not None else (report_limits[0] if len(report_limits) == 1 else None),
        "slew_nets": slew_nets,
        "cap_nets": cap_nets,
        "pre_route_step": pre["step"] if pre else None,
        "fanout_pins_over_limit": max(fanout_pins.values(), default=0),
        "antenna_nets": antenna,
        "area_um2": metrics.get("design__instance__area") if metrics else None,
        "instances": metrics.get("design__instance__count") if metrics else None,
        "problems": problems,
        "clean": not problems,
    }


def loads_text(loads):
    return ", ".join("%s x%d" % (cell, count) if count > 1 else cell for cell, count in loads.items()) or "none"


def print_text(result):
    out = []
    out.append("RUN %s" % result["run"])
    out.append("  metrics from : %s" % result["metrics_source"])
    out.append("  final/ dir   : %s   exit code: %s" % ("yes" if result["final_directory_present"] else "NO",
                                                         "unknown" if result["exit_code"] is None else result["exit_code"]))
    if result["deferred_errors"] is not None:
        out.append("  deferred errors in console log: %s" % (" | ".join(result["deferred_errors"]) or "none"))
    out.append("  worst setup slack %s ns, worst hold slack %s ns" % (
        fmt(result["worst_setup_slack_ns"]), fmt(result["worst_hold_slack_ns"])))
    out.append("  area %s um2, %s instances" % (result["area_um2"], result["instances"]))
    out.append("  signoff metrics: " + ", ".join("%s=%s" % (key.replace("__count", "").replace("design__", "").replace("timing__", ""), value)
                                                 for key, value in result["signoff_metrics"].items()))
    limits = result["slew_limits_in_reports"]
    if len(limits) > 1 or (limits and result["slew_limit_used"] is not None and limits[0] != result["slew_limit_used"]):
        out.append("  NOTE: slew limit printed in the reports: %s ns; nets below are judged against %s ns" % (
            "/".join("%g" % limit for limit in limits), result["slew_limit_used"]))

    out.append("")
    out.append("MAX SLEW: %d net(s) over the limit" % len(result["slew_nets"]))
    for item in result["slew_nets"]:
        driver = item["driver"]
        out.append("  net %s  worst %.4f ns (limit %g, +%.1f%%), %d violating pin(s)" % (
            item["net"], item["worst"], item["limit"], item["percent_over"], item["pin_count"]))
        out.append("      driver %s (%s), %d load(s): %s" % (
            driver["instance"], driver["cell"] or "?", item["load_count"], loads_text(item["loads"])))
        out.append("      corners: " + ", ".join("%s %.4f" % (corner, value) for corner, value in item["corners"].items()))
        if result["pre_route_step"]:
            before = item.get("pre_route")
            out.append("      before routing (%s): %s" % (
                result["pre_route_step"],
                "%.4f ns against limit %g" % (before[1], before[0]) if before else "not listed as a violator"))

    out.append("")
    out.append("MAX CAPACITANCE: %d net(s) over the limit" % len(result["cap_nets"]))
    for item in result["cap_nets"]:
        out.append("  net %s  worst %.6f pF (limit %g, +%.1f%%), driver %s (%s), corners: %s" % (
            item["net"], item["worst"], item["limit"], item["percent_over"], item["driver"]["instance"],
            item["driver"]["cell"] or "?", ", ".join(item["corners"])))

    out.append("")
    out.append("MAX FANOUT: %d pin(s) over the limit (informational: the flow has no fanout checker)" % result["fanout_pins_over_limit"])

    out.append("")
    if result["antenna_nets"] is None:
        out.append("ANTENNA: summary report not found")
    else:
        out.append("ANTENNA: %d net(s) with violations after detailed routing" % len(result["antenna_nets"]))
        for item in result["antenna_nets"]:
            out.append("  net %s  ratio %.2f (partial %.2f / required %.2f), layer %s, pin(s): %s" % (
                item["net"], item["worst_ratio"], item["partial"], item["required"],
                "/".join(item["layers"]), ", ".join(item["pins"])))

    out.append("")
    out.append("VERDICT: %s" % ("CLEAN" if result["clean"] else "NOT CLEAN: " + "; ".join(result["problems"])))
    print("\n".join(out))


def fmt(value):
    return "n/a" if value is None else "%+.4f" % value


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("run_dir", type=Path)
    parser.add_argument("--slew-limit", type=float,
                        help="Judge slew against this limit (ns) instead of the one printed in the reports. "
                             "Only rows the report lists can be judged, so the value must not be below the report's own limit.")
    parser.add_argument("--console-log", type=Path, help="Console log of the run (default: reports/m6/openlane-<tag>.log)")
    parser.add_argument("--exit-file", type=Path, help="File holding the flow's exit code (default: reports/m6/openlane-<tag>.exit)")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--check", action="store_true", help="Exit 1 unless the run is clean")
    args = parser.parse_args()
    run = args.run_dir
    if not run.is_dir():
        parser.error("%s is not a run directory" % run)
    tag = run.name.replace("m6-50mhz-", "")
    console = args.console_log or Path("reports/m6") / ("openlane-%s.log" % tag)
    exit_file = args.exit_file or Path("reports/m6") / ("openlane-%s.exit" % tag)
    result = analyse(run, args.slew_limit, console, exit_file)
    if args.slew_limit is not None and any(limit > args.slew_limit for limit in result["slew_limits_in_reports"]):
        print("WARNING: the reports only list pins above %s ns; pins between %s and that value are not visible" % (
            max(result["slew_limits_in_reports"]), args.slew_limit), file=sys.stderr)
    if args.json:
        print(json.dumps(result, indent=2, default=list))
    else:
        print_text(result)
    if args.check and not result["clean"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
