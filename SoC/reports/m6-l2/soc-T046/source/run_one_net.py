"""One original net, one OpenROAD process, terminal errors and no retries."""
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import traceback

import odb
from openroad import Design, Tech

OUT = Path('/out')
PARENT = Path('/work/openlane/soc/runs/soc-25mhz-T042-d')
STAGE = PARENT / '42-soc-repairantennaspostdrt'
PDK = Path('/pdk/sky130A')
CORNER = 'max_ss_100C_1v60'
Q = os.environ['T046_Q']
TARGET = 'g_tensor_sram.u_tensor_ram.dout[7][7]' if Q == 'Q1' else '_16400_'
NEW_NET = 'T046_N1_out' if Q == 'Q1' else 'T046_N2_out'
NEW_INST = 'T046_N1_buf' if Q == 'Q1' else 'T046_N2_buf'
MASTER = 'sky130_fd_sc_hd__buf_1' if Q == 'Q1' else 'sky130_fd_sc_hd__buf_8'
result = {'question': Q, 'target': TARGET, 'corner': CORNER,
          'rcx': 'CHUA_KIEM', 'detailed_routing': 'CHUA_KIEM',
          'started': datetime.now(timezone.utc).isoformat(), 'status': 'RUNNING'}
design = None


def save():
    (OUT / 'measurement.json').write_text(json.dumps(result, indent=2) + '\n')


def decode(name):
    return name.replace('\\', '')


def quote(value):
    # Tcl literal; database escapes must be preserved inside braces.
    assert '}' not in value and '{' not in value
    return '{' + value + '}'


def tcl(command):
    with (OUT / 'commands.tcl').open('a') as f:
        f.write(command + '\n')
    print('T046_COMMAND', command, flush=True)
    wrapped = ('if {[catch {\n' + command +
               '\n} t046_message t046_options]} {set t046_reply "T046_FAILURE:$t046_message"}'
               ' else {set t046_reply "T046_SUCCESS:$t046_message"}')
    reply = design.evalTclString(wrapped)
    if not reply.startswith('T046_SUCCESS:'):
        raise RuntimeError('Tcl command failed: ' + command + '\n' + str(reply))
    return reply[len('T046_SUCCESS:'):]


def rect(box):
    return [box.xMin(), box.yMin(), box.xMax(), box.yMax()]


def pins(net):
    records = []
    for term in net.getITerms():
        inst = term.getInst()
        bb = rect(term.getBBox())
        cy = (bb[1] + bb[3]) / 2
        # Tensor bank5 is the obstructing macro for Q2.
        side = 'SOUTH' if cy < 2001920 else ('NORTH' if cy > 2418460 else 'ALONGSIDE')
        records.append({'pin': decode(inst.getName() + '/' + term.getMTerm().getName()),
                        'direction': str(term.getIoType()),
                        'cell': inst.getMaster().getName(), 'bbox_dbu': bb,
                        'location_dbu': list(inst.getLocation()),
                        'dont_touch': inst.isDoNotTouch(), 'side_of_tensor_bank5': side})
    assert not list(net.getBTerms()), 'No ports are allowed on the experimental net'
    return records


def raw_wire_hash(wire):
    if wire is None:
        return None
    h = hashlib.sha256()
    for k in range(wire.length()):
        h.update(int(wire.getOpcode(k)).to_bytes(1, 'little'))
        h.update(int(wire.getData(k)).to_bytes(4, 'little', signed=True))
    return h.hexdigest()


def wire_geometry(wire):
    decoder = odb.dbWireDecoder()
    decoder.begin(wire)
    junctions = {}
    point = None
    layer = None
    lengths = Counter()
    via_count = 0
    attached = []
    while True:
        op = decoder.next()
        if op == odb.dbWireDecoder.END_DECODE:
            break
        if op in [odb.dbWireDecoder.PATH, odb.dbWireDecoder.SHORT, odb.dbWireDecoder.VWIRE]:
            layer, point = decoder.getLayer(), None
        elif op == odb.dbWireDecoder.JUNCTION:
            point, layer = junctions[decoder.getJunctionValue()]
        elif op in [odb.dbWireDecoder.POINT, odb.dbWireDecoder.POINT_EXT]:
            xy = (decoder.getPoint_ext()[:2] if op == odb.dbWireDecoder.POINT_EXT
                  and hasattr(decoder, 'getPoint_ext') else decoder.getPoint()[:2])
            if point is not None:
                lengths[layer.getName()] += abs(xy[0] - point[0]) + abs(xy[1] - point[1])
            point = xy
            junctions[decoder.getJunctionId()] = (point, layer)
        elif op in [odb.dbWireDecoder.VIA, odb.dbWireDecoder.TECH_VIA]:
            via_count += 1
            via = decoder.getVia() if op == odb.dbWireDecoder.VIA else decoder.getTechVia()
            lo, hi = via.getBottomLayer(), via.getTopLayer()
            layer = hi if layer.getName() == lo.getName() else lo
            junctions[decoder.getJunctionId()] = (point, layer)
        elif op == odb.dbWireDecoder.ITERM:
            term = decoder.getITerm()
            attached.append(decode(term.getInst().getName() + '/' + term.getMTerm().getName()))
    return {'centerline_um': sum(lengths.values()) / 1000,
            'um_by_layer': {name: value / 1000 for name, value in lengths.items()},
            'via_count': via_count, 'encoded_iterms': sorted(set(attached))}


def inst_snapshot(block):
    return {i.getName(): [i.getMaster().getName(), list(i.getLocation()),
                         str(i.getOrient()), str(i.getPlacementStatus()), i.isDoNotTouch()]
            for i in block.getInsts()}


def topology(block):
    return {n.getName(): sorted([t.getInst().getName() + '/' + t.getMTerm().getName()
                                for t in n.getITerms()] +
                               ['PORT:' + t.getName() for t in n.getBTerms()])
            for n in block.getNets()}


def target_reports(label, nets):
    for k, net in enumerate(nets):
        name = decode(net.getName())
        tcl('report_check_types -net ' + quote(name) +
            ' -max_slew -max_capacitance -digits 17 -no_line_splits > ' +
            str(OUT / f'{label}-{k}-checks.rpt'))
        # Internal OpenSTA binding methods return SI, independent of display units.
        command = '\n'.join([
            'set t046_n [get_nets -quiet ' + quote(name) + ']',
            'if {[llength $t046_n] != 1} {error {Expected one STA net}}',
            'set t046_c [sta::find_corner ' + CORNER + ']',
            'set t046_f [open ' + str(OUT / f'{label}-{k}-metrics.tsv') + ' w]',
            'puts $t046_f "CAP_PF\t[expr {[$t046_n capacitance $t046_c max]*1e12}]"',
            'puts $t046_f "CWIRE_PF\t[expr {[$t046_n wire_capacitance $t046_c max]*1e12}]"',
            'puts $t046_f "CPIN_PF\t[expr {[$t046_n pin_capacitance $t046_c max]*1e12}]"'])
        for term in net.getITerms():
            pin = decode(term.getInst().getName() + '/' + term.getMTerm().getName())
            command += '\n' + '\n'.join([
                'set t046_p [get_pins -quiet ' + quote(pin) + ']',
                'if {[llength $t046_p] != 1} {error {Expected one STA pin}}',
                'foreach t046_v [$t046_p vertices] {',
                'if {$t046_v != "NULL"} {',
                'puts $t046_f [join [list SLEW_NS ' + quote(pin) +
                ' [expr {[$t046_v slew rise max]*1e9}] [expr {[$t046_v slew fall max]*1e9}]] "\\t"]',
                '}', '}'])
        command += '\nclose $t046_f'
        tcl(command)


def max_rc(block):
    # Convert max TLEF values directly to SI for the pinned Resizer binding.
    # This overrides RC in this process only and does not alter any SDC limit.
    text = (PDK / 'libs.ref/sky130_fd_sc_hd/techlef/sky130_fd_sc_hd__max.tlef').read_text()
    rc = {}
    for name, body in re.findall(r'^LAYER (\S+)\s*\n(.*?)^END \1\s*$', text, re.M | re.S):
        layer = block.getDb().getTech().findLayer(name)
        if layer is None:
            continue
        resistance = re.search(r'RESISTANCE\s+(?:RPERSQ\s+)?([\d.eE+-]+)', body)
        if not resistance:
            continue
        r = float(resistance[1])
        if layer.getRoutingLevel() > 0:
            width = float(re.search(r'\bWIDTH\s+([\d.eE+-]+)', body)[1])
            area = float(re.search(r'CAPACITANCE\s+CPERSQDIST\s+([\d.eE+-]+)', body)[1])
            edge = float(re.search(r'EDGECAPACITANCE\s+([\d.eE+-]+)', body)[1])
            cp = width * area + 2 * edge
            tcl('rsz::set_layer_rc_cmd [[ord::get_db_tech] findLayer ' + name +
                '] [sta::find_corner ' + CORNER + f'] {r / width * 1e6:.17g} {cp * 1e-6:.17g}')
            rc[name] = {'resistance_ohm_per_um': r / width, 'capacitance_pf_per_um': cp}
        else:
            tcl('rsz::set_layer_rc_cmd [[ord::get_db_tech] findLayer ' + name +
                '] [sta::find_corner ' + CORNER + f'] {r:.17g} 0')
            rc[name] = {'via_resistance_ohm': r}
    tcl('set_wire_rc -signal -corner ' + CORNER + ' -layers {met1 met2 met3 met4 met5}')
    tcl('set_wire_rc -clock -corner ' + CORNER + ' -layers {met1 met2 met3 met4 met5}')
    return rc


def free_site(block, master):
    width, height = master.getWidth(), master.getHeight()
    if Q == 'Q1':
        requested = (2689160, 1985600)
        candidates = [(0, *requested, 'MY')]
    else:
        candidates = []
        for row in block.getRows():
            bb = row.getBBox()
            y = row.getOrigin()[1]
            if not 2190000 <= y <= 2250000:
                continue
            lo, hi = max(bb.xMin(), 1593000), min(bb.xMax() - width, 1670000 - width)
            if lo > hi:
                continue
            x0 = row.getOrigin()[0]
            step = row.getSpacing()
            x = x0 + round((1628000 - x0) / step) * step
            x = max(x0 + ((lo - x0 + step - 1) // step) * step, min(x, hi))
            for dx in range(-20, 21):
                xx = x + dx * step
                if lo <= xx <= hi:
                    candidates.append((abs(xx - 1628000) + abs(y - 2220000),
                                       xx, y, str(row.getOrient())))
        candidates.sort()
    occupied = [rect(i.getBBox()) for i in block.getInsts()]
    for _, x, y, orient in candidates:
        legal_rows = [row for row in block.getRows()
                      if row.getOrigin()[1] == y and row.getBBox().xMin() <= x
                      and x + width <= row.getBBox().xMax()
                      and (x - row.getOrigin()[0]) % row.getSpacing() == 0]
        if not legal_rows:
            continue
        if not any(x < b[2] and x + width > b[0] and y < b[3] and y + height > b[1]
                   for b in occupied):
            return x, y, orient, legal_rows[0].getName()
    raise RuntimeError('No legal empty site in the preregistered region; no alternative placement')


def fixed_route_context(block, targets):
    """Retain exact original wires; change only temporary path type to FIXED.

    The pinned DRT reader checks the encoded first path, not just dbNet flags.
    An incremental DEF reads the same geometry as FIXED. Restore the original
    detached dbWire objects after DRT, so protected routes remain byte-exact.
    """
    parent_def = OUT / 'before-fixed.def'
    design.writeDef(str(parent_def))
    text = parent_def.read_text()
    section = text.split('\nNETS ', 1)[1].split('\nEND NETS', 1)[0]
    entries = re.findall(r'^\s*-\s+(\S+)(.*?;)', section, re.M | re.S)
    entries = [(name, body) for name, body in entries if name not in targets and '+ ROUTED' in body]
    minimal = ['VERSION 5.8 ;', 'DIVIDERCHAR "/" ;', 'BUSBITCHARS "[]" ;',
               'DESIGN ' + block.getName() + ' ;', 'UNITS DISTANCE MICRONS 1000 ;',
               f'NETS {len(entries)} ;']
    minimal += ['- ' + name + body.replace('+ ROUTED', '+ FIXED') for name, body in entries]
    minimal += ['END NETS', 'END DESIGN']
    fixed_def = OUT / 'fixed-context.def'
    fixed_def.write_text('\n'.join(minimal) + '\n')
    held = []
    for name, _ in entries:
        n = block.findNet(name)
        assert n is not None and n.getWire() is not None
        original = n.getWire()
        held.append((n, original, str(n.getWireType())))
        original.detach()
    tcl('read_def -incremental ' + str(fixed_def))
    for n, original, kind in held:
        decoder = odb.dbWireDecoder()
        decoder.begin(n.getWire())
        decoder.next()
        assert str(decoder.getWireType()) == 'FIXED', n.getName()
    fixed_names = {n.getName() for n, _, _ in held}
    unexpected = []
    for n in block.getNets():
        if n.getName() in targets or n.isSpecial() or str(n.getSigType()) in ['POWER', 'GROUND']:
            continue
        if n.getWire() is not None:
            assert n.getName() in fixed_names, 'Unprotected detailed route: ' + n.getName()
        elif len(list(n.getITerms())) + len(list(n.getBTerms())) > 1:
            unexpected.append(n.getName())
    assert not unexpected, 'Non-target unrouted multi-pin nets: ' + repr(unexpected[:10])
    result['temporarily_fixed_other_routes'] = len(held)
    save()
    return held


def main():
    global design
    assert hashlib.sha256((STAGE / 'soc_top.odb').read_bytes()).hexdigest() == \
        '0ff64527cc1277c48c93b142cb137458aac6a4ccd8a25c574ec8719850e64cd4'
    tech = Tech()
    design = Design(tech)
    design.readDb(str(STAGE / 'soc_top.odb'))
    block = design.getBlock()
    assert block.getDbUnitsPerMicron() == 1000
    tcl('set_thread_count 4')
    tcl('define_corners ' + CORNER)
    for path in [PDK / 'libs.ref/sky130_fd_sc_hd/lib/sky130_fd_sc_hd__ss_100C_1v60.lib',
                 PDK / 'libs.ref/sky130_sram_macros/lib/sky130_sram_2kbyte_1rw1r_32x512_8_TT_1p8V_25C.lib']:
        tcl('read_liberty -corner ' + CORNER + ' ' + str(path))
    tcl('read_sdc ' + str(STAGE / 'soc_top.sdc'))
    tcl('read_spef -corner ' + CORNER + ' ' + str(PARENT / '52-openroad-rcx/max/soc_top.max.spef'))
    tcl('report_units')
    net = next(n for n in block.getNets() if decode(n.getName()) == TARGET)
    before_pins = pins(net)
    drivers = [p for p in before_pins if p['direction'] == 'OUTPUT']
    loads = [p for p in before_pins if p['direction'] != 'OUTPUT']
    assert len(drivers) == 1
    assert not net.isDoNotTouch()
    assert not (drivers[0]['dont_touch'] and any(p['dont_touch'] for p in loads)), 'ODB-0370 lock conflict'
    assert not any(p['dont_touch'] for p in before_pins), 'This experiment installs no dont_touch locks'
    result.update(parent_pins=before_pins, dont_touch_driver_load_conflict=False,
                  parent_sha256=hashlib.sha256((STAGE / 'soc_top.odb').read_bytes()).hexdigest())
    save()
    original_insts = inst_snapshot(block)
    original_topology = topology(block)
    protected = {n.getName(): raw_wire_hash(n.getWire()) for n in block.getNets() if n.getName() != net.getName()}
    parent_geometry = wire_geometry(net.getWire())
    result.update(parent_sha256=hashlib.sha256((STAGE / 'soc_top.odb').read_bytes()).hexdigest(),
                  parent_pins=before_pins, parent_routed_wire_um=parent_geometry['centerline_um'],
                  parent_wire_geometry=parent_geometry,
                  parent_target_wire_hash=raw_wire_hash(net.getWire()),
                  dont_touch_driver_load_conflict=False,
                  macro_outlines=[{'name': decode(i.getName()), 'bbox_dbu': rect(i.getBBox())}
                                  for i in block.getInsts() if i.getMaster().isBlock()])
    save()
    target_reports('parent-rcx', [net])
    master = block.getDb().findMaster(MASTER)
    assert master is not None
    x, y, orient, row = free_site(block, master)
    result['selected_site'] = {'location_dbu': [x, y], 'orient': orient, 'row': row}
    result['grt_max_tlef_rc'] = max_rc(block)
    save()
    tcl('set_routing_layers -signal met1-met5 -clock met1-met5')
    for name, adjustment in [('li1', 0.99), ('met1', 0), ('met2', 0), ('met3', 0), ('met4', 0), ('met5', 0)]:
        tcl(f'set_global_routing_layer_adjustment {name} {adjustment}')
    tcl('set_macro_extension 0')
    router = design.getGlobalRouter()
    router.addNetToRoute(net)
    # Initialize only this net's routing map, using other detailed wires as obstacles.
    # The parent wire length and parent SPEF measurements above remain the baseline.
    odb.dbWire.destroy(net.getWire())
    tcl('global_route -allow_congestion -verbose')
    tcl('global_route -start_incremental -allow_congestion')
    inst = odb.dbInst.create(block, master, NEW_INST)
    inst.setOrient(orient)
    inst.setLocation(x, y)
    inst.setPlacementStatus('FIRM')
    outnet = odb.dbNet.create(block, NEW_NET)
    outnet.setSigType('SIGNAL')
    for term in list(net.getITerms()):
        if str(term.getIoType()) != 'OUTPUT':
            term.disconnect()
            term.connect(outnet)
    inst.findITerm('A').connect(net)
    inst.findITerm('X').connect(outnet)
    for name in ['VPWR', 'VPB', 'VGND', 'VNB']:
        term = inst.findITerm(name)
        if term is not None:
            term.connect(block.findNet('vccd1' if name in ['VPWR', 'VPB'] else 'vssd1'))
    tcl('check_placement -verbose')
    tcl('global_route -end_incremental -allow_congestion -verbose')
    result['buffer'] = {'name': NEW_INST, 'master': MASTER,
                        'location_dbu': list(inst.getLocation()), 'orient': str(inst.getOrient()),
                        'placement_status': str(inst.getPlacementStatus()), 'legalizer_called': False}
    result['after_pins'] = {decode(n.getName()): pins(n) for n in [net, outnet]}
    save()
    tcl('write_global_route_segments /out/after-grt.segments')
    for k, n in enumerate([net, outnet]):
        tcl('report_wire_length -net ' + quote(decode(n.getName())) +
            f' -global_route -verbose -file /out/after-grt-{k}-length.rpt')
    tcl('estimate_parasitics -global_routing')
    target_reports('after-grt-estimate', [net, outnet])
    result['parasitics_method'] = 'GRT estimate, max TLEF R/C, SS standard cells, TT-only SRAM model'
    design.writeDb('/out/after-grt.odb')
    if Q == 'Q1':
        held = fixed_route_context(block, {net.getName(), outnet.getName()})
        tcl('detailed_route -output_drc /out/local.drc -output_maze /out/maze.log'
            ' -bottom_routing_layer met1 -top_routing_layer met5 -droute_end_iter 64 -or_seed 42 -verbose 1')
        result['detailed_routing'] = 'COMPLETED'
        result['drt_drvs'] = int(tcl('drt::detailed_route_num_drvs'))
        result['after_drt_geometry'] = {decode(n.getName()): wire_geometry(n.getWire()) for n in [net, outnet]}
        result['after_drt_wire_um'] = {name: g['centerline_um'] for name, g in result['after_drt_geometry'].items()}
        for n, original, kind in held:
            original.attach(n)
            n.setWireType(kind)
        result['protected_original_wire_objects_restored'] = len(held)
        save()
    # No full-chip repair, extraction, timing report, antenna loop or signoff.
    after_insts = inst_snapshot(block)
    assert len(after_insts) == len(original_insts) + 1
    changed_insts = [name for name, value in original_insts.items() if after_insts.get(name) != value]
    assert not changed_insts, changed_insts[:10]
    after_topology = topology(block)
    pg_names = {block.findNet('vccd1').getName(), block.findNet('vssd1').getName()}
    changed_nets = [name for name, value in original_topology.items()
                    if after_topology.get(name) != value and name not in pg_names]
    assert changed_nets == [net.getName()] or set(changed_nets) == {net.getName()}, changed_nets
    changed_wires = [n.getName() for n in block.getNets() if n.getName() in protected
                     and raw_wire_hash(n.getWire()) != protected[n.getName()]]
    assert not changed_wires, changed_wires[:10]
    result['audit'] = {'original_cell_changes': len(changed_insts),
                       'changed_original_signal_topologies': [decode(n) for n in changed_nets],
                       'protected_wire_changes': len(changed_wires),
                       'new_signal_nets': [NEW_NET], 'new_instances': [NEW_INST]}
    design.writeDb('/out/final.odb')
    result['status'] = 'COMPLETE'
    result['finished'] = datetime.now(timezone.utc).isoformat()
    save()


save()
try:
    main()
except BaseException as exc:
    result.update(status='TERMINAL_FAILURE', error=f'{type(exc).__name__}: {exc}', traceback=traceback.format_exc(),
                  finished=datetime.now(timezone.utc).isoformat())
    save()
    if design is not None:
        design.writeDb('/out/failure.odb')
    raise
