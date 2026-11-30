"""Scalar Tcl bridges and observable guards; never iterate opaque GRT STL returns."""
import os
from pathlib import Path
import re
import sys

from fix4_i7b_common import require, norm, sha
from insert_t052 import quote, tcl


def select_nets(design, nets, selected, output):
    """Fresh process only. Exact db lookup avoids get_nets glob/bus expansion."""
    require(len(selected) == 39 and len(set(selected)) == 39, 'Expected exact 39-net selection')
    for name in selected:
        require(name in nets and norm(nets[name].getName()) == name and
                not nets[name].isSpecial() and str(nets[name].getSigType()) == 'SIGNAL',
                'Invalid isolated route net: ' + name)
    literal = ' '.join(quote(nets[name].getName()) for name in selected)
    reply = tcl(design, '\n'.join([
        'set i7b_selected [list ' + literal + ']',
        'if {[llength [lsort -unique $i7b_selected]] != 39} {error "I7B duplicate selection"}',
        'foreach i7b_name $i7b_selected {',
        '  set i7b_net [[ord::get_db_block] findNet $i7b_name]',
        '  if {$i7b_net == "NULL"} {error "I7B missing exact dbNet"}',
        '  if {[$i7b_net getName] ne $i7b_name} {error "I7B dbNet name drift"}',
        '  grt::add_net_to_route $i7b_net',
        '}',
        'llength $i7b_selected']), output)
    require(reply == '39', 'Native Tcl selection did not complete all 39 calls')


def empty_report_guard(text):
    # GRT-0009 is emitted before initFastRouteIncr/findRouting in this pinned
    # source. Reject it even for zero nets; never label a reroute as a no-op.
    require('GRT-0009' not in text and re.search(r'\brerouting\b', text, re.I) is None,
            'Unexpected dirty-net reroute in reporting session')
    require('GRT-0096' in text and 'Final congestion report:' in text,
            'Missing native full-chip empty reporting evidence')


def empty_report(design, output, iterations):
    """No DB operations between callback installation and removal.

    Each parent Design is fresh and never calls addDirtyNet. The imported guide
    session cannot acquire dirty nets before callbacks exist. Observe native
    output as well, rejecting any unexpected reroute before exporting an ODB.
    This is a lifecycle/log proof, not a getDirtyNets measurement.
    """
    output = Path(output)
    sys.stdout.flush()
    saved = os.dup(1)
    try:
        with (output / 'empty-report.log').open('wb', buffering=0) as stream:
            os.dup2(stream.fileno(), 1)
            tcl(design, 'global_route -start_incremental', output)
            tcl(design, 'global_route -end_incremental -allow_congestion -guide_file ' +
                quote(output / 'fresh.guide') + ' -congestion_iterations ' + str(iterations) + ' -verbose', output)
            sys.stdout.flush()
    finally:
        os.dup2(saved, 1)
        os.close(saved)
    text = (output / 'empty-report.log').read_text()
    # Keep existing downstream stdout overflow parsing. The dedicated file is
    # already visible live while the native call runs (stdbuf -oL is mandatory).
    print(text, end='', flush=True)
    empty_report_guard(text)
    return {'method': 'fresh_parent_no_dirty_API_no_DB_operations_between_callbacks',
            'native_reroute_messages': 0, 'full_chip_congestion_report': True,
            'log_sha256': sha(output / 'empty-report.log')}
