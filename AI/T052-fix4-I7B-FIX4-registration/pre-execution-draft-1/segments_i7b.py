"""Inherited segment observations with an explicit, bound insertion path."""
from pathlib import Path
from fix4_i7b_common import read, write, require, norm
from insert_t052 import quote, tcl
from dryrun_t052 import report_path, wire_geometry, checks
from measure_t052 import grt_guide_wire_um

def segment_observations(design, request, output):
    corner = request['corner']
    insertion = read(request['insertion_path'])
    buffers = insertion['buffers']
    block = design.getBlock()
    index = {norm(n.getName()): n for n in block.getNets()}
    dbu_per_um = float(block.getDbUnitsPerMicron())
    guide_path = output / 'fresh.guide'
    req_seen, required, core_nets = set(), [], set()

    def add_req(net_name, core=True):
        nn = norm(net_name)
        if core:
            core_nets.add(nn)
        if nn not in req_seen:
            req_seen.add(nn)
            required.append(nn)

    if request['phase'] == 'G40':
        for m_row in insertion.get('mapping', []):
            add_req(m_row['branch'], core=True)
        for row in buffers:
            add_req(row['input_net'], core=True)
            add_req(row['output_net'], core=True)
        wl = read(report_path('whitelist.json'))
        inst_by_norm = {norm(i.getName()): i for i in block.getInsts()}
        for item in wl['logic']:
            inst_name = norm(item['pin']).rsplit('/', 1)[0]
            inst = block.findInst(inst_name) or inst_by_norm.get(inst_name)
            if inst is None:
                continue
            for term in inst.getITerms():
                if str(term.getIoType()) != 'OUTPUT' and str(term.getSigType()) not in ['POWER', 'GROUND'] and term.getNet() is not None:
                    add_req(term.getNet().getName(), core=False)
    else:
        require(len(buffers) >= 1, 'Sample insertion must contain at least one buffer')
        for row in buffers:
            add_req(row['input_net'], core=True)
            add_req(row['output_net'], core=True)

    guide_lengths = grt_guide_wire_um(guide_path, req_seen, dbu_per_um) if guide_path.is_file() else {}
    segments = []
    tmp_rpt = output / 'segment-check.rpt'
    for number, name in enumerate(required):
        if name not in index:
            require(name not in core_nets, 'Sample segment disappeared: ' + name)
            continue
        net = index[name]
        drivers = [t for t in net.getITerms() if str(t.getIoType()) == 'OUTPUT']
        loads, slews = [], []
        for term in net.getITerms():
            if str(term.getIoType()) == 'OUTPUT' or str(term.getSigType()) in ['POWER', 'GROUND']:
                continue
            pin = norm(term.getInst().getName()+'/'+term.getMTerm().getName())
            loads.append(pin)
        if not drivers or not loads:
            require(name not in core_nets, 'Incomplete segment terminals on ' + name)
            continue
        require(len(drivers) == 1, 'Multiple drivers on segment ' + name)
        n = quote(name)
        values = tcl(design, 'set n [get_nets -quiet '+n+']; if {[llength $n]!=1} {error {Missing net}}; '
                      'set c [sta::find_corner '+corner+']; '
                      'list [expr {[$n wire_capacitance $c max]*1e12}] [expr {[$n pin_capacitance $c max]*1e12}]', output).split()
        require(len(values) == 2, 'Missing total wire/pin capacitance')
        report = (output / f'segment-{number}.rpt') if request['phase'] in ['QS', 'QU', 'QC'] else tmp_rpt
        tcl(design, 'report_check_types -net '+n+' -corner '+corner+' -max_slew -max_capacitance '
            '-digits 17 -no_line_splits > '+quote(report), output)
        parsed = checks(report)
        limits = [float(r['limit']) for (kind, pin), r in parsed.items() if kind == 'cap']
        require(len(limits) == 1, 'No unique measured segment driver cap limit')
        for pin in loads:
            reply = tcl(design, 'set p [get_pins -quiet '+quote(pin)+']; set result {}; '
                        'foreach v [$p vertices] {if {$v!="NULL"} {foreach e {rise fall} {'
                        'lappend result [expr {[$v slew_corner $e [sta::find_corner '+corner+'] max]*1e9}]}}}; set result', output)
            slews.extend(float(x) for x in reply.split())
        require(slews, 'Missing segment load slews on ' + name)
        if net.getWire() is not None:
            wire_um = wire_geometry(net.getWire())['length_dbu'] / dbu_per_um
        else:
            wire_um = float(guide_lengths.get(name, 0.0))
        segments.append({'net': name, 'wire_pf': float(values[0]), 'pin_diode_pf': [float(values[1])],
                         'wire_um': wire_um, 'loads': sorted(loads),
                         'slew_ss_ns': slews, 'liberty_limit_pf': limits[0],
                         'macro_stub': drivers[0].getInst().getMaster().isBlock()})
    if tmp_rpt.is_file():
        tmp_rpt.unlink()
    roots = request['phase_plan'].get('roots', sorted(r['anchor'] for r in insertion.get('mapping', [])))
    write(output/'segments.json', {'roots': roots, 'inserted_buffers': [x['instance'] for x in buffers],
                                  'required_nets': [s['net'] for s in segments], 'segments': segments})

