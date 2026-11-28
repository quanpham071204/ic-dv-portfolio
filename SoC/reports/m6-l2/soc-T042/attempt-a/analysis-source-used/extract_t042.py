"""Read a final OpenDB snapshot without modifying the design (openroad -python)."""

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path

import odb


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("odb")
    parser.add_argument("pins", help="JSON array of pins to trace")
    parser.add_argument("output")
    args = parser.parse_args()
    db = odb.dbDatabase.create()
    odb.read_db(db, args.odb)
    block = db.getChip().getBlock()
    # OpenDB preserves DEF escapes; OpenSTA reports decoded bus names.
    decode = lambda name: name.replace("\\", "")
    instances = {decode(i.getName()): i for i in block.getInsts()}
    assert len(instances) == len(list(block.getInsts()))
    pins = {}
    nets = set()
    for name in json.loads(Path(args.pins).read_text()):
        if "/" in name:
            inst_name, pin_name = name.rsplit("/", 1)
            inst = instances.get(inst_name)
            assert inst is not None, name
            term = next((t for t in inst.getITerms() if decode(t.getMTerm().getName()) == pin_name), None)
            assert term is not None, name
            cell = inst.getMaster().getName()
        else:
            term = block.findBTerm(name)
            assert term is not None, name
            cell = "PORT"
        net = term.getNet()
        assert net is not None, name
        pins[name] = {"cell": cell, "net": decode(net.getName())}
        nets.add(net.getName())
    records = {}
    for name in sorted(nets):
        net = block.findNet(name)
        terms = []
        for term in net.getITerms():
            inst = term.getInst()
            terms.append({"pin": decode(inst.getName() + "/" + term.getMTerm().getName()),
                          "cell": inst.getMaster().getName(),
                          "direction": str(term.getIoType())})
        for term in net.getBTerms():
            terms.append({"pin": decode(term.getName()), "cell": "PORT",
                          "direction": str(term.getIoType())})
        drivers = [t for t in terms if (t["cell"] == "PORT" and t["direction"] == "INPUT")
                   or (t["cell"] != "PORT" and t["direction"] == "OUTPUT")]
        loads = [t for t in terms if t not in drivers]
        records[decode(name)] = {"signal_type": str(net.getSigType()), "drivers": drivers,
                         "loads": loads, "fanout": len(loads),
                         "diode_count": sum("__diode_" in t["cell"] for t in loads)}
    counts = Counter(i.getMaster().getName() for i in block.getInsts())
    output = {"source_odb": args.odb, "source_odb_sha256": digest(args.odb),
              "db_units_per_um": block.getDbUnitsPerMicron(),
              "cell_counts": dict(sorted(counts.items())), "pins": pins, "nets": records}
    Path(args.output).write_text(json.dumps(output, indent=2) + "\n")
    print(f"Read only: {len(pins)} pins, {len(records)} nets; no DB written")


if __name__ == "__main__":
    main()
