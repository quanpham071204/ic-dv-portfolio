"""Track baseline long-net targets through buffer chains (read-only OpenDB)."""

import argparse
from collections import defaultdict
import csv
import hashlib
import json
from pathlib import Path
import re

import odb


def decode(name):
    return name.replace("\\", "")


def buffer_cell(inst):
    return bool(re.search(r"__(?:buf|clkbuf|inv|clkinv|dlygate\w*|dlymetal\w*)_", inst.getMaster().getName()))


def pin_name(term):
    return decode(term.getInst().getName() + "/" + term.getMTerm().getName())


def drivers(net):
    return [t for t in net.getITerms() if str(t.getIoType()) == "OUTPUT"] + [
        t for t in net.getBTerms() if str(t.getIoType()) == "INPUT"]


def source_pin(net):
    seen = set()
    while True:
        name = decode(net.getName())
        assert name not in seen, f"Buffer loop at {name}"
        seen.add(name)
        terms = drivers(net)
        assert len(terms) == 1, (name, len(terms))
        term = terms[0]
        if not hasattr(term, "getInst"):
            return decode(term.getName())
        inst = term.getInst()
        if not buffer_cell(inst):
            return pin_name(term)
        inputs = [t for t in inst.getITerms() if str(t.getIoType()) == "INPUT"]
        assert len(inputs) == 1 and inputs[0].getNet() is not None
        net = inputs[0].getNet()


def paths_to_sinks(net, prefix=()):
    name = decode(net.getName())
    assert name not in prefix, f"Buffer loop at {name}"
    path = prefix + (name,)
    result = {}
    for term in net.getBTerms():
        if str(term.getIoType()) == "OUTPUT":
            result[decode(term.getName())] = path
    for term in net.getITerms():
        if str(term.getIoType()) == "OUTPUT":
            continue
        inst = term.getInst()
        if "__diode_" in inst.getMaster().getName():
            continue
        if buffer_cell(inst):
            for output in inst.getITerms():
                if str(output.getIoType()) == "OUTPUT" and output.getNet() is not None:
                    result.update(paths_to_sinks(output.getNet(), path))
        else:
            result[pin_name(term)] = path
    return result


def read_block(path):
    db = odb.dbDatabase.create()
    odb.read_db(db, path)
    return db, db.getChip().getBlock()


def functional_signatures(block):
    """Drive-strength changes are allowed; reusing an anchor for other logic is not."""
    result = {pin_name(t): {"function": re.sub(r"_\d+$", "", i.getMaster().getName()),
                           "direction": str(t.getIoType())}
              for i in block.getInsts() for t in i.getITerms()}
    result.update({decode(t.getName()): {"function": "PORT", "direction": str(t.getIoType())}
                   for t in block.getBTerms()})
    return result


def net_inversions(block):
    return {decode(n.getName()): sum(bool(re.search(r"__(?:inv|clkinv)_", t.getInst().getMaster().getName()))
                                    for t in n.getITerms() if str(t.getIoType()) == "OUTPUT") % 2
            for n in block.getNets()}


def inversion_parities(inversions, paths):
    return {sink: sum(inversions[name] for name in path) % 2
            for sink, path in paths.items()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline_odb")
    parser.add_argument("current_odb")
    parser.add_argument("baseline_dir", type=Path)
    parser.add_argument("current_violations", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    lengths = {r["net"]: float(r["length_um"].removesuffix("um"))
               for r in csv.DictReader((args.baseline_dir / "wire-lengths.csv").open())}
    targets = defaultdict(set)
    for row in csv.DictReader((args.baseline_dir / "violations.csv").open()):
        if row["corner"] == "max_ss_100C_1v60" and row["exempt"] == "False" and row["net_group"] != "clock" and lengths[row["net"]] > 600:
            targets[row["check"]].add(row["net"])
    db, block = read_block(args.baseline_odb)
    nets = {decode(n.getName()): n for n in block.getNets()}
    anchors = {name: {"source": source_pin(nets[name]),
                      "sinks": sorted(paths_to_sinks(nets[name]))}
               for name in set.union(*targets.values())}
    baseline_signatures = functional_signatures(block)
    baseline_inversions = net_inversions(block)
    baseline_sources = {pin_name(t): t.getNet() for i in block.getInsts() for t in i.getITerms()
                        if str(t.getIoType()) == "OUTPUT" and t.getNet() is not None}
    baseline_sources.update({decode(t.getName()): t.getNet() for t in block.getBTerms()
                             if str(t.getIoType()) == "INPUT" and t.getNet() is not None})
    baseline_parities = {}
    for name, anchor in anchors.items():
        # Match the same complete functional path used for current targets.
        source = anchor["source"]
        baseline_parities[name] = inversion_parities(baseline_inversions, paths_to_sinks(baseline_sources[source]))
    odb.dbDatabase.destroy(db)
    db, block = read_block(args.current_odb)
    current_signatures = functional_signatures(block)
    pins = {pin_name(t): t.getNet() for i in block.getInsts() for t in i.getITerms()
            if str(t.getIoType()) == "OUTPUT" and t.getNet() is not None}
    pins.update({decode(t.getName()): t.getNet() for t in block.getBTerms()
                 if str(t.getIoType()) == "INPUT" and t.getNet() is not None})
    path_cache = {source: paths_to_sinks(pins[source]) for source in
                  {a["source"] for a in anchors.values()} if source in pins}
    current_inversions = net_inversions(block)
    parity_cache = {source: inversion_parities(current_inversions, paths) for source, paths in path_cache.items()}
    violations = defaultdict(set)
    for row in csv.DictReader(args.current_violations.open()):
        if row["exempt"] == "False":
            violations[row["corner"], row["check"]].add(row["net"])
    results = {}
    for check, names in targets.items():
        records = []
        for name in sorted(names):
            anchor = anchors[name]
            current_paths = path_cache.get(anchor["source"], {})
            missing = [s for s in anchor["sinks"] if s not in current_paths]
            changed = [p for p in [anchor["source"], *anchor["sinks"]]
                       if baseline_signatures[p] != current_signatures.get(p)]
            parity_changed = [s for s in anchor["sinks"] if s in current_paths and
                              baseline_parities[name][s] != parity_cache[anchor["source"]][s]]
            path_nets = {n for sink in anchor["sinks"] for n in current_paths.get(sink, ())}
            if not anchor["sinks"] or missing or changed or parity_changed:
                status = "UNMAPPED"
            else:
                status = "MAPPED"
            by_corner = {corner: sorted(path_nets & bad) for (corner, kind), bad in violations.items() if kind == check}
            records.append({"baseline_net": name, **anchor, "status": status,
                            "missing_sinks": missing, "current_path_nets": sorted(path_nets),
                            "changed_anchor_signatures": changed, "changed_inversion_parity_sinks": parity_changed,
                            "violating_path_nets_by_corner": by_corner})
        results[check] = {"baseline_target_nets": len(names),
                          "unmapped": sum(r["status"] == "UNMAPPED" for r in records),
                          "targets_with_any_violating_path": sum(any(r["violating_path_nets_by_corner"].values()) for r in records),
                          "per_corner": {corner: sum(bool(r["violating_path_nets_by_corner"].get(corner)) for r in records)
                                         for corner in sorted({c for c, k in violations if k == check})},
                          "targets": records}
    output = {"method": "Conservative: trace through buffers/inverters/delay cells from the stable functional source to all original functional sinks; any violation on that path keeps the baseline target unresolved. Diodes are not stable sink anchors. Missing anchors are UNMAPPED, never clean.",
              "definition_timing": "Operational clarification after baseline review; original numerical prediction was not edited",
              "sha256": {p: hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in (args.baseline_odb, args.current_odb)},
              "checks": results}
    args.output.write_text(json.dumps(output, indent=2) + "\n")
    print(json.dumps({k: {a: b for a, b in v.items() if a != "targets"} for k, v in results.items()}, indent=2))


if __name__ == "__main__":
    main()
