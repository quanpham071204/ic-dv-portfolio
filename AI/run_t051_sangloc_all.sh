#!/usr/bin/env bash
# T051: prepare -> merge/preflight -> B0 -> registration commit -> dry -> BASE
# -> C600 -> QS -> QU -> QC -> G40 + offline model -> report -> review -> commit/push.
# Writing this runner does NOT authorize executing it. Future execution is screening
# only: never full, streamout, LVS or Magic. See AI/T051-DE.md sections 3--8.
#
# Strict assumptions where the brief leaves names/interfaces unspecified:
# * R/plan.json, R/input-hashes.json and R/hashes.json name the plan, complete
#   input map and registration seal. measure_t051.py is the frozen parser.
#   R/<B0|dry|BASE|C600|QS|QU|QC|G40>/ contains verdict.json and measure.json.
#   A runner-seal.json in each completed phase freezes its evidence, including
#   the immutable BASE reports and the C600 checkpoint used by G40.
# * --contract prints the exact gates.json contract. Verdict: {phase,status,
#   unknown,gates:{H1..H9:{status,sources:[repo-relative file,...]}}}.
#   Nonapplicable gates MUST say CHUA-KIEM; applicable gates MUST have sources.
#   Measure: {phase,metrics:{...},sources:{file:sha256,...}}. Required metrics
#   below are summaries computed by the frozen parser, never inferred by runner.
#   Counts are nonnegative integers; absent/null/bool/NaN is never zero.
# * run_t051_tag.sh --print-command PHASE is OFFLINE: emit a JSON argv array
#   for python3 /work/openlane/soc/{dryrun_t051.py|flow_t051.py}. No Docker,
#   spawning, commit or push in that adapter or in worker/reviewer sessions.
#   The runner alone starts a detached supervisor and constructs Docker options.
#   All runtime writes are under /out (the fresh runs/<tag> directory).
#   Exact argv: python3 ENTRY --phase PHASE --plan /work/reports/m6-l2/soc-T051/plan.json
#   --output /out. Plan.phases[PHASE] supplies initial_state, cts_wire_length,
#   insertion, roots and step_ids. G40 initial_state is the symbolic reference
#   C600:checkpoint36, resolved from the sealed C600 measurement at runtime.
#   QS/QU/QC declare buffer_master (full Liberty name) and buffer_count=1.
# * PREP writes code only (excluded from the 150-minute measurement budget).
#   The budget starts immediately before B0, includes offline parsing/model time,
#   and stops before report/review. A failed/unknown boundary never opens a tag.
#   T051_SKIP_PREP=1 reuses exactly nine clean PREP files already tracked at HEAD;
#   prior reports or measurement evidence still block startup. All gates remain.
# * Quota has no prescribed official machine-readable interface. Supply a fresh
#   official status snapshot via T051_QUOTA_FILE: {utc,source:"codex-official",
#   accounts:{codexA:{weekly_remaining_pct:number|null},codexB:{...}}}.
#   Never put credentials/raw telemetry here. Missing numbers are logged as null
#   and stop. Policy fixed before B0: both accounts >=20%, snapshot <=5 min old;
#   override the floor only before execution with T051_QUOTA_MIN_PCT (>=20).
# * Host startup requires >=10 GiB MemAvailable, shared lock free and no running
#   containers; historical stopped containers are allowed, but no T051 label may
#   exist. Untracked files count as dirty. No archive, retry, fallback or auto-fix.
# * H4 is unmeasured for dry/BASE/C600/G40. H7/H9 apply only after G40+model.
#   A PASS review of a correctly stopped run is not a screening PASS.
# * Pin d29/d36/d39/d42/d52 state/views and every Liberty/LEF in their configs
#   and the registered liberty-lef source manifest; one representative file is insufficient.
#   Sample tails must retain the saved flow's DRC/disconnected/filler/RCX/STA IDs.
# * Plan schema is closed (see check_plan): dry/BASE have empty step_ids and
#   explicit scratch-probe/read-only-STA requests; all other IDs equal the entire
#   captured SoCT040 segment, including gated IDs. Only CTS may be overridden.
#   G40 roots/root_groups equal the original 324 anchors. mapping_algorithm names
#   a top-level function and SHA256 in insert_t051.py, frozen before dry.
#   Duplicate JSON keys and noninteger CTS overrides are invalid.
# * C600 measure.checkpoint36 must be state_out.json of the actual
#   RepairDesignPostGRT step, with config.meta.step and all five same-step views
#   in sources, plus the actual CTS step config (600, all other settings inherited).
#   measure.sink_map names hashed C600 evidence: {checkpoint36,
#   mapping_algorithm,unknown,roots:[{anchor,group,sinks:{pin:net},mapped_nets}]}.
#   Functional sinks are checked against the original manifest and C600 DEF.
#   Checkpoint step directories cannot be aliases or ambiguous duplicates;
#   the full DEF NETS count must agree with the parsed terminal table.
# * Wall and monotonic total deadlines are fixed together before B0 and passed
#   unchanged to every supervisor; a clock rollback cannot renew the budget.
# * --self-test runs temporary-file fixtures and the production supervisor block
#   with all subprocess/time/flock/signal operations replaced by in-memory mocks.
#   --check-plan ROOT validates a plan without registering it or opening a tag.
# * --check-gate ROOT PHASE REGISTRATION_UTC reads fixture/evidence files only;
#   normal execution additionally verifies the actual registration git blobs.
#
# Future launch: setsid nohup bash AI/run_t051_sangloc_all.sh >/dev/null 2>&1 &
# Roles are fixed for one chain; T051_WORKER=codexB swaps them before startup.
# AGY_MODEL is informational/manual only, empty by default; agy is never called.
set -euo pipefail
REPO="$HOME/soc-teleport"
BR=claude/keen-ptolemy-87e1d3
LOG="$HOME/t051-sangloc.log"
LOCKDIR="$HOME/.t051-sangloc.lockdir"
REP=SoC/reports/m6-l2/soc-T051
OLS=SoC/openlane/soc
RUNS=$OLS/runs
DE=AI/T051-DE.md
BAOCAO=AI/T051-BAOCAO.md
RASOAT=AI/T051-RASOAT.md
IMAGE=ghcr.io/efabless/openlane2:2.3.10@sha256:37c3bd4ea0534a276cb2deb88d601044857bad2807b9bc5b36efe9d02c62624e
WORKER=${T051_WORKER:-codexA}
AGY_MODEL=${AGY_MODEL:-}
QUOTA_FILE=${T051_QUOTA_FILE:-}
QUOTA_MIN=${T051_QUOTA_MIN_PCT:-20}
SKIP_PREP=${T051_SKIP_PREP:-0}
PHASES=(dry BASE C600 QS QU QC G40)
REG_COMMIT='' REG_SHA='' REG_TIME='' DEADLINE=0 MONO_DEADLINE=0 LOCK_OWNED=0
declare -A PHASE_SEALS=()

say() { printf '[%s] %s\n' "$(date -u +%FT%TZ)" "$*" >>"$LOG"; }
die() { say "STOP: $*"; exit 1; }
tag_for() { if [[ $1 == dry ]]; then printf dry-T051; else printf 'soc-T051-%s' "$1"; fi; }

# Embedded stdlib helper: no EDA import, no services, no secret-file reads.
py() {
  python3 - "$@" <<'PY'
import datetime as dt
import hashlib
import json
import math
import os
from pathlib import Path
import re
import subprocess
import sys
import time

R = 'SoC/reports/m6-l2/soc-T051'
O = 'SoC/openlane/soc'
D = O + '/runs/soc-25mhz-T042-d'
IMAGE = 'ghcr.io/efabless/openlane2:2.3.10@sha256:37c3bd4ea0534a276cb2deb88d601044857bad2807b9bc5b36efe9d02c62624e'
PHASES = ['dry', 'BASE', 'C600', 'QS', 'QU', 'QC', 'G40']
APPLIES = {'B0': [8], 'dry': [1, 5, 8], 'BASE': [1, 3, 8],
           'C600': [1, 3, 5, 6, 8], 'QS': [1, 2, 3, 4, 5, 6, 8],
           'QU': [1, 2, 3, 4, 5, 6, 8], 'QC': [1, 2, 3, 4, 5, 6, 8],
           'G40': [1, 2, 3, 5, 6, 7, 8, 9]}
CODE = [O+'/'+s for s in ['flow_t051.py', 'insert_t051.py', 'measure_t051.py',
                        'dryrun_t051.py', 'run_t051_tag.sh', 'config-T051.json']]
FIXED = [D+'/42-soc-repairantennaspostdrt/soc_top.odb',
         D+'/42-soc-repairantennaspostdrt/soc_top.def',
         D+'/52-openroad-rcx/max/soc_top.max.spef',
         'SoC/reports/m6-l2/soc-T042/attempt-d/violations.csv']
SHA36 = {'state_out.json': '5d3d6e8870d693be3a462cb46309ade7cb2cd5abd1d8359ec0063774f8b7c039',
         'soc_top.odb': '6587e8eca8e180bcfd8f7980f43ecb9f8a2fd5a40f6be6b6eb0bb5921d81d915'}

class Block(ValueError):
    def __init__(self, msg, status='CANNOT-VERIFY'):
        super().__init__(msg)
        self.status=status

def need(ok, msg, status='CANNOT-VERIFY'):
    if not ok:
        raise Block(msg,status)

def read(p):
    def unique(pairs):
        obj={}
        for key,value in pairs:
            need(key not in obj, 'duplicate JSON key: '+key)
            obj[key]=value
        return obj
    return json.loads(Path(p).read_text(), object_pairs_hook=unique,
                      parse_constant=lambda s: (_ for _ in ()).throw(ValueError(s)))

def digest(p):
    h = hashlib.sha256()
    with Path(p).open('rb') as f:
        for b in iter(lambda: f.read(1024*1024), b''):
            h.update(b)
    return h.hexdigest()

def utc(s):
    t = dt.datetime.fromisoformat(s.replace('Z', '+00:00'))
    need(t.tzinfo is not None, 'timestamp needs timezone')
    return t

def now():
    return dt.datetime.now(dt.timezone.utc).isoformat()

def number(v):
    need(type(v) in (int, float) and math.isfinite(v), 'missing/nonfinite numeric measurement')
    return v

def count(v):
    need(type(v) is int and v >= 0, 'missing/noninteger count')
    return v

def local(root, name):
    p = Path(name)
    need(not p.is_absolute() and '..' not in p.parts, 'unsafe relative source: '+name)
    q = root/p
    need(not q.is_symlink() and q.resolve().is_relative_to(root.resolve()), 'source escapes repo: '+name)
    need(q.is_file() and q.stat().st_size > 0, 'missing/empty source: '+name)
    return q

def input_path(root, name):
    if name.startswith('/work/'):
        p = root/'SoC'/name[6:]
    elif name.startswith('/pdk/'):
        p = Path.home()/'m6-pdk'/name[5:]
    elif Path(name).is_absolute():
        p = Path(name)
    else:
        p = root/name
    need(p.resolve().is_relative_to(root.resolve()) or
         p.resolve().is_relative_to((Path.home()/'m6-pdk').resolve()), 'input outside repo/PDK')
    need(p.is_file(), 'missing input: '+str(p))
    return p

def hashes(root, mapping, external=False):
    need(type(mapping) is dict and mapping, 'empty hash map')
    for name, expected in mapping.items():
        need(type(expected) is str and re.fullmatch('[0-9a-f]{64}', expected), 'bad SHA256: '+name)
        p = input_path(root, name) if external else local(root, name)
        need(digest(p) == expected, 'HASH MISMATCH: '+name, 'FAIL')

def rules(phase):
    # [comparison, threshold]. *_errors/unknown are measured counts, not defaults.
    x = {'unknown': ['eq', 0]}
    if phase == 'B0':
        x.update({k: ['eq', v] for k, v in {
            'roots':324, 'pins':620, 'slew':351, 'cap':284, 'exceptions_slew':208,
            'long_roots':250, 'short_roots':19, 'macro_roots':51, 'clock_roots':4,
            'logic_whitelist':16, 'delay_preserved':3, 'd_to_d_tuples':2664,
            'd_to_d_new':0, 'p2_tuples':2563, 'p2_new':357, 'p2_new_pins':99,
            'historical_clock_pairs':45, 'historical_clock_unknown':15,
            'historical_clock_name_sets_missing':0, 'lock_conflicts_audited':46,
            'undefined_endpoints':0, 'input_errors':0, 'replay_errors':0}.items()})
    elif phase == 'dry':
        x.update({k: ['eq', 0] for k in ['api_errors','tcl_errors','context_errors',
            'decoder_errors','pg_errors','reload_errors','swap_reconnect_errors',
            'placement_status_errors','view_sync_errors','guide_annotation_errors',
            'flow_id_errors','standard_steps_missing','tail_forbidden_steps']})
        x.update({'hook_occurrences':['eq',1], 'post_drt_antenna_occurrences':['eq',1]})
    elif phase == 'BASE':
        x.update({k: ['eq', v] for k, v in {'d36_grt_corners':3,'d39_grt_corners':3,
            'd42_rcx_corners':9,'clock_edges':2,'coverage_missing':0,
            'marker_hash_errors':0,'topology_spef_errors':0,'baseline_mutations':0}.items()})
    else:
        x.update({k: ['eq', 0] for k in ['coverage_missing','marker_hash_errors',
            'placement_errors','pg_errors','topology_errors','equivalence_errors',
            'waypoint_audit_errors','grt_overflow','guide_annotation_errors',
            'inherited_metrics_used','parent_errors','flow_id_errors']})
        x['clock_edges'] = ['eq', 2]
        x['setup_min_ns'] = ['ge', 4.0]
        x['hold_min_ns'] = ['ge', 0.020]
        if phase in ['C600','G40']:
            x.update({'corners':['eq',3], 'tt_setup_ns':['ge',12.0],
                'tt_hold_ns':['ge',0.150], 'ff_hold_ns':['ge',0.035],
                'ss_resetn_hold_ns':['ge',0.30], 'tt_rise_latency_ns':['le',3.197331],
                'ss_leaf_latency_max_ns':['le',7.0], 'latency_delta_max_ns':['le',0.50],
                'skew_delta_max_ns':['le',0.05]})
        else:
            x.update({k:['eq',v] for k,v in {'corners':9,'new_v':0,'antenna':0,
                'drt_drc':0,'disconnected':0,'open':0,'root_count':1,
                'segment_coverage_missing':0,'inserted_buffer_count':1}.items()})
            x['segment_cap_max_pf'] = ['le',0.12]
            x['segment_cap_limit_ratio_max'] = ['le',0.8]
            x['load_diode_slew_ss_max_ns'] = ['le',0.60]
            if phase == 'QS':
                x.update({'stub_um':['le',25.0], 'macro_cap_pf':['le',0.010],
                          'macro_limit_pf':['eq',0.02756]})
            if phase == 'QU':
                x['segment_length_max_um'] = ['le',680.0]
            if phase == 'QC':
                x.update({'ss_leaf_latency_max_ns':['le',7.0],
                    'latency_delta_max_ns':['le',0.50], 'skew_delta_max_ns':['le',0.05]})
        if phase == 'G40':
            x.update({k:['eq',v] for k,v in {'model_roots':324,'model_unknown':0,
                'model_new_v':0,'grt_new_v':0,'reproduced_slew':351,'reproduced_cap':284,
                'model_coverage_missing':0,'group_error_bounds_missing':0,
                'full2_plan_missing':0,'model_timing_clock_errors':0}.items()})
            x.update({'reduction_slew':['ge',150], 'reduction_cap':['ge',150],
                'residual_upper_slew':['le',60], 'residual_upper_cap':['le',60]})
    return x

def contract():
    return {'schema':'T051-runner-v2', 'applies':APPLIES,
            'metrics':{p:rules(p) for p in ['B0']+PHASES},
            'tag_seconds':2400,'total_seconds':9000,
            'plan_schema':'closed; exact captured factory IDs; see check_plan',
            'clock_formula':'leaf max-min; same PVT/RC/edge; delta from immutable BASE',
            'cap_formula':'wire+pin+diode; actual_limit=min(SDC,Liberty)',
            'not_measured':'null + CHUA-KIEM; never zero'}

def baseline_manifest(root):
    # The historical manifest fixes identities/groups, never candidate net names.
    name='SoC/reports/m6-l2/soc-T050/manifest-324.json'
    manifest=read(local(root,name))
    rows=manifest['nets']
    need(manifest['status']=='PASS' and count(manifest['net_count'])==324 and
         count(manifest['violating_pin_count'])==620, 'historical manifest incomplete')
    need(type(rows) is list and all(type(r['net']) is str and r['net'] for r in rows),
         'invalid baseline anchor identities')
    need(len(rows)==324 and len({r['net'] for r in rows})==324, 'duplicate/missing baseline anchors')
    groups={'data_long':250,'data_short':19,'macro_output':51,'clock':4}
    need(manifest['groups']==groups and
         {g:sum(r['group']==g for r in rows) for g in groups}==groups,
         'baseline anchor groups differ')
    for r in rows:
        need(type(r['functional_leaves']) is list and r['functional_leaves'] and
             all(type(pin) is str and pin for pin in r['functional_leaves']) and
             len(r['functional_leaves'])==len(set(r['functional_leaves'])), 'missing/duplicate functional anchors')
    return {r['net']:r for r in rows}

def saved_step_ids(root):
    # Read factory IDs captured from the pinned image, including gated steps.
    source=read(local(root,'SoC/reports/m6-l2/soc-T047/dryrun-sources.json'))
    ids=[row[1] for row in source['numbered_steps']['Steps']]
    need(len(ids)==len(set(ids)), 'ambiguous captured factory IDs')
    ids=ids[ids.index('OpenROAD.CTS'):ids.index('OpenROAD.STAPostPNR')+1]
    # Check the captured order against every actually executed d step. meta.step
    # omits normalized suffixes, so compare the saved directory slug as well.
    executed=[]
    for name in ids:
        matches=list((root/D).glob('*-'+name.lower().replace('.','-')+'/config.json'))
        if name=='Odb.HeuristicDiodeInsertion' and not matches:
            continue  # Present in the factory, gated off in d.
        need(len(matches)==1,'missing/ambiguous saved step evidence: '+name)
        meta=read(matches[0])['meta']
        need(meta['openlane_version']=='2.3.10' and
             meta['step']==re.sub(r'-\d+$','',name), 'saved step ID differs: '+name)
        executed.append((int(matches[0].parent.name.split('-',1)[0]),name))
    need(executed==sorted(executed), 'captured factory order differs from d')
    # Do not let an incomplete factory capture silently omit a real d step.
    first,last=executed[0][0],executed[-1][0]
    actual=[]
    for config in (root/D).glob('*/config.json'):
        ordinal,_,slug=config.parent.name.partition('-')
        if ordinal.isdigit() and first<=int(ordinal)<=last:
            actual.append((int(ordinal),slug))
    need(sorted(actual)==[(ordinal,name.lower().replace('.','-')) for ordinal,name in executed],
         'captured factory omits or adds an executed d step')
    return ids

def check_plan(root):
    doc=read(local(root,R+'/plan.json'))
    need(set(doc)=={'phases','mapping_algorithm'}, 'unexpected plan fields')
    plan=doc['phases']
    need(set(plan)==set(PHASES), 'plan must contain exactly seven phases')
    algorithm=doc['mapping_algorithm']
    need(set(algorithm)=={'file','sha256','function'} and
         algorithm['file']==O+'/insert_t051.py', 'mapping algorithm must be registered insertion code')
    need(digest(local(root,algorithm['file']))==algorithm['sha256'], 'mapping algorithm hash differs')
    import ast
    tree=ast.parse(local(root,algorithm['file']).read_text())
    need(type(algorithm['function']) is str and any(isinstance(n,ast.FunctionDef) and
         n.name==algorithm['function'] for n in tree.body), 'mapping function missing')
    anchors=baseline_manifest(root)
    rebuilt=read(local(root,R+'/manifest-324.json'))
    need(rebuilt['status']=='PASS' and count(rebuilt['net_count'])==324 and count(rebuilt['violating_pin_count'])==620 and
         rebuilt['groups']=={'data_long':250,'data_short':19,'macro_output':51,'clock':4} and
         len(rebuilt['nets'])==324 and {r['net']:r['group'] for r in rebuilt['nets']}==
         {n:r['group'] for n,r in anchors.items()}, 'B0 anchor identities/groups differ from source')
    for row in rebuilt['nets']:
        need(type(row['functional_leaves']) is list and
             len(row['functional_leaves'])==len(set(row['functional_leaves'])) and
             set(row['functional_leaves'])==set(anchors[row['net']]['functional_leaves']),
             'B0 functional anchors differ from original manifest')
    ids=saved_step_ids(root)
    repair='OpenROAD.RepairDesignPostGRT'
    mid='OpenROAD.STAMidPNR-3'
    need(ids.count(repair)==ids.count(mid)==1, 'missing verified repair/STA boundary')
    full=ids[:ids.index(repair)+1]+['SoC.InsertChannelWaypoints']+ids[ids.index(repair)+1:]
    full[full.index(mid)]='SoC.STAMidPNR3Corner'
    grt=full[:full.index('SoC.STAMidPNR3Corner')+1]
    hook=full.index('SoC.InsertChannelWaypoints')
    d36=D+'/36-openroad-repairdesignpostgrt/state_out.json'
    d39=D+'/39-openroad-resizertimingpostgrt/state_out.json'
    d42=D+'/42-soc-repairantennaspostdrt/state_out.json'
    samples={'QS':['g_tensor_sram.u_tensor_ram.dout[7][7]'],'QU':['_16400_'],'QC':['net6044']}
    common={'initial_state','cts_wire_length','insertion','roots','step_ids','config_overrides'}
    for p in PHASES:
        q=plan[p]
        extra=({'mode','source_states','scratch_only'} if p=='dry' else
               {'mode','measurements'} if p=='BASE' else
               {'root_groups'} if p=='G40' else {'buffer_master','buffer_count'} if p in samples else set())
        need(set(q)==common|extra, 'missing/unexpected phase plan fields: '+p)
        expected=D+'/29-openroad-detailedplacement/state_out.json' if p=='C600' else (
            'C600:checkpoint36' if p=='G40' else d36)
        need(q['initial_state']==expected, 'plan parent differs: '+p)
        need(type(q['cts_wire_length']) is int and q['cts_wire_length']==
             (600 if p in ['C600','G40'] else 1000), 'plan CTS differs: '+p)
        need(q['config_overrides']==({'CTS_CLK_MAX_WIRE_LENGTH':600} if p in ['C600','G40'] else {}),
             'only CTS1000 -> 600 may override d configuration: '+p)
        if p in ['C600','G40']:
            need(type(q['config_overrides']['CTS_CLK_MAX_WIRE_LENGTH']) is int,
                 'CTS override must be an integer: '+p)
        need(q['insertion'] is (p in ['QS','QU','QC','G40']), 'plan insertion differs: '+p)
        expected_roots=samples.get(p, sorted(anchors) if p=='G40' else [])
        need(type(q['roots']) is list and all(type(n) is str for n in q['roots']) and
             len(q['roots'])==len(set(q['roots'])) and set(q['roots'])==set(expected_roots),
             'phase root identities differ: '+p)
        if p=='G40':
            need(q['root_groups']=={n:r['group'] for n,r in anchors.items()}, 'G40 root groups differ')
        if p in samples:
            need(type(q['buffer_count']) is int and q['buffer_count']==1, 'sample must insert exactly one buffer')
            need(q['buffer_master']=='sky130_fd_sc_hd__'+('buf_2' if p=='QS' else 'clkbuf_8'),
                 'sample master differs: '+p)
        # dry/BASE are explicit non-flow modes; no OpenLane steps may run there.
        need(type(q['step_ids']) is list and all(type(i) is str for i in q['step_ids']),
             'explicit step IDs required: '+p)
        need(not any(re.search('magic|streamout|writegds|klayout|netgen|lvs',i,re.I) for i in q['step_ids']),
             'forbidden step in plan: '+p)
        expected_ids=[] if p in ['dry','BASE'] else grt if p=='C600' else grt[hook:] if p=='G40' else full[hook:]
        need(q['step_ids']==expected_ids, 'complete verified step sequence differs: '+p)
        if p=='dry':
            need(q['mode']=='capability-probes' and q['source_states']==[d36,d42] and
                 q['scratch_only'] is True, 'dry must probe d36/d42 in disposable scratch')
        if p=='BASE':
            requests=[{'state':s,'parasitics':'GRT','rc':['nom'],'pvt':['TT','SS','FF'],
                       'edges':['rise','fall']} for s in [d36,d39]]
            requests.append({'state':d42,'parasitics':'d52-SPEF','rc':['min','nom','max'],
                             'pvt':['TT','SS','FF'],'edges':['rise','fall']})
            need(q['mode']=='read-only-sta' and q['measurements']==requests,
                 'BASE must measure d36/d39 GRT3 and topology-matched d42/d52 RCX9')
    return doc

def checkpoint36(root):
    # Bind checkpoint provenance to the actual producing Step ID, never ordinal.
    m=read(local(root,R+'/C600/measure.json'))
    name=m['checkpoint36']; p=local(root,name)
    tag=root/O/'runs/soc-T051-C600'
    need(p==p.resolve() and tag==tag.resolve(), 'checkpoint36 path contains a symlink')
    need(p.name=='state_out.json' and p.parent.parent==tag and
         re.fullmatch(r'\d+-openroad-repairdesignpostgrt',p.parent.name),
         'checkpoint36 is not a RepairDesignPostGRT step output')
    repairs=list(tag.glob('*-openroad-repairdesignpostgrt/config.json'))
    need(repairs==[p.parent/'config.json'], 'missing/ambiguous C600 RepairDesignPostGRT output')
    config_name=str((p.parent/'config.json').relative_to(root))
    config=read(local(root,config_name))
    need(config['meta']['step']=='OpenROAD.RepairDesignPostGRT' and
         config['meta']['openlane_version']=='2.3.10', 'checkpoint36 producing step differs')
    # All repair settings are inherited. The CTS value is a flow setting, present
    # in the captured CTS config, not necessarily in every saved step config.
    baseline=read(local(root,D+'/36-openroad-repairdesignpostgrt/config.json'))
    need(set(config)-{'meta','CTS_CLK_MAX_WIRE_LENGTH'}==set(baseline)-{'meta','CTS_CLK_MAX_WIRE_LENGTH'},
         'unexpected/missing inherited checkpoint config keys')
    for key,value in baseline.items():
        if key!='meta':
            need(config.get(key)==(600 if key=='CTS_CLK_MAX_WIRE_LENGTH' else value),
                 'C600 changed inherited checkpoint config: '+key)
    cts_configs=list(tag.glob('*-openroad-cts/config.json'))
    need(len(cts_configs)==1, 'missing/ambiguous C600 CTS producing-step config')
    need(cts_configs[0]==cts_configs[0].resolve() and cts_configs[0].parent.parent==tag,
         'CTS config borrowed from another tag or symlink')
    need(int(cts_configs[0].parent.name.split('-',1)[0])<int(p.parent.name.split('-',1)[0]),
         'checkpoint36 precedes its CTS producing step')
    cts_name=str(cts_configs[0].relative_to(root)); cts=read(local(root,cts_name))
    need(cts['meta']['step']=='OpenROAD.CTS' and cts['meta']['openlane_version']=='2.3.10' and
         type(cts['CTS_CLK_MAX_WIRE_LENGTH']) is int and cts['CTS_CLK_MAX_WIRE_LENGTH']==600,
         'checkpoint branch did not run the registered CTS600')
    original_cts=read(local(root,D+'/30-openroad-cts/config.json'))
    need(set(cts)==set(original_cts), 'unexpected/missing inherited CTS config keys')
    for key,value in original_cts.items():
        if key!='meta':
            need(cts.get(key)==(600 if key=='CTS_CLK_MAX_WIRE_LENGTH' else value),
                 'C600 changed inherited CTS config: '+key)
    need('CTS_CLK_MAX_WIRE_LENGTH' not in config or
         (type(config['CTS_CLK_MAX_WIRE_LENGTH']) is int and config['CTS_CLK_MAX_WIRE_LENGTH']==600),
         'checkpoint CTS setting differs')
    state=read(p); names=[name,config_name,cts_name]
    for key in ['odb','def','nl','pnl','sdc']:
        value=state[key]
        need(type(value) is str, 'checkpoint36 view missing')
        n=O+'/runs/soc-T051-C600/'+value[5:] if value.startswith('/out/') else (
            'SoC/'+value[6:] if value.startswith('/work/') else '')
        q=local(root,n)
        need(q==q.resolve() and q.parent==p.parent, 'checkpoint36 view from different step/tag or symlink')
        names.append(n)
    need(all(n in m['sources'] for n in names), 'checkpoint36 provenance/views not hashed evidence')
    hashes(root,{n:m['sources'][n] for n in names})
    return name, {n:digest(local(root,n)) for n in names}

def check_sink_map(root):
    # Re-derive terminal -> net membership from the sealed C600 DEF without EDA.
    name,provenance=checkpoint36(root)
    m=read(local(root,R+'/C600/measure.json'))
    mapping_name=m['sink_map']
    need(mapping_name.startswith(R+'/C600/'), 'sink-map outside C600 evidence')
    need(mapping_name in m['sources'], 'sink-map has no registered evidence hash')
    hashes(root,{mapping_name:m['sources'][mapping_name]})
    mapping=read(local(root,mapping_name)); plan=check_plan(root)
    need(set(mapping)=={'checkpoint36','mapping_algorithm','unknown','roots'}, 'unexpected/missing sink-map fields')
    need(mapping['checkpoint36']==name and mapping['mapping_algorithm']==plan['mapping_algorithm'],
         'sink-map checkpoint/algorithm differs')
    need(count(mapping['unknown'])==0, 'unknown C600 mapping')
    rows=mapping['roots']; anchors=baseline_manifest(root)
    need(type(rows) is list and all(type(r) is dict and
         set(r)=={'anchor','group','sinks','mapped_nets'} for r in rows), 'invalid sink-map root schema')
    need(len(rows)==324 and len({r['anchor'] for r in rows})==324 and
         {r['anchor'] for r in rows}==set(anchors), 'C600 mapping anchor coverage differs')
    def_name=next(n for n in provenance if n.endswith('.def'))
    text=local(root,def_name).read_text()
    sections=list(re.finditer(r'^NETS\s+(\d+)\s*;(.*?)^END NETS\s*$',text,re.M|re.S))
    need(len(sections)==1, 'C600 DEF NETS missing/ambiguous')
    section=sections[0]; terminals={}; net_names=set()
    def unescape(s): return s.replace('\\','')
    for statement in section[2].split(';'):
        net=re.match(r'\s*-\s+(\S+)',statement)
        if not net: continue
        need(unescape(net[1]) not in net_names, 'duplicate C600 DEF net')
        net_names.add(unescape(net[1]))
        for inst,pin in re.findall(r'\(\s*(\S+)\s+(\S+)\s*\)',statement.split('+',1)[0]):
            terminal=unescape(inst+'/'+pin)
            need(terminal not in terminals, 'duplicate DEF terminal: '+terminal)
            terminals[terminal]=unescape(net[1])
    need(len(net_names)==int(section[1]), 'C600 DEF NETS count differs; incomplete checkpoint')
    for row in rows:
        anchor=anchors[row['anchor']]
        leaves=anchor['functional_leaves']
        need(row['group']==anchor['group'] and type(row['sinks']) is dict and
             set(row['sinks'])==set(leaves), 'C600 sink identities/groups differ')
        need(all(pin in terminals and row['sinks'][pin]==terminals[pin] for pin in leaves),
             'C600 sink map differs from checkpoint DEF')
        need(type(row['mapped_nets']) is list and len(row['mapped_nets'])==len(set(row['mapped_nets'])) and
             set(row['mapped_nets'])==set(row['sinks'].values()), 'C600 mapped net coverage differs')
    return mapping_name

def mandatory(root):
    names = FIXED + ['AI/T051-DE.md','AI/run_t051_sangloc_all.sh', O+'/flow_t040.py',
        O+'/config-T042-d.json',O+'/repair_antennas_post_drt.tcl',
        'SoC/reports/m6-l2/soc-T043/baseline/liberty-lef.json',
        'SoC/reports/m6-l2/soc-T040/image-source-excerpts.txt',
        'SoC/reports/m6-l2/soc-T042/image-source-excerpts.txt',
        'SoC/reports/m6-l2/soc-T042/timing-repair-image-source.txt',
        'SoC/reports/m6-l2/soc-T047/dryrun-sources.json',
        'SoC/reports/m6-l2/soc-T046/source/run_one_net.py',
        'SoC/reports/m6-l2/soc-T050/manifest-324.json']
    for step_id in saved_step_ids(root):
        names += [str(p.relative_to(root)) for p in (root/D).glob(
            '*-'+step_id.lower().replace('.','-')+'/config.json')]
    for stage in ['29-openroad-detailedplacement','36-openroad-repairdesignpostgrt',
                  '39-openroad-resizertimingpostgrt','42-soc-repairantennaspostdrt','52-openroad-rcx']:
        names.append(D+'/'+stage+'/config.json')
        names.append(D+'/'+stage+'/state_out.json')
        state = read(local(root,names[-1]))
        for view in ['odb','def','nl','pnl','sdc']:
            s = state[view]
            need(type(s) is str and s.startswith('/work/'), 'unresolved state view')
            names.append('SoC/'+s[6:])
        # Supporting state views must resolve even if derived parasitics are invalidated later.
        def walk(obj):
            if isinstance(obj,dict):
                for v in obj.values(): walk(v)
            elif isinstance(obj,list):
                for v in obj: walk(v)
            elif isinstance(obj,str) and obj.startswith('/work/'):
                names.append('SoC/'+obj[6:])
        walk({k:v for k,v in state.items() if k!='metrics'})
    return list(dict.fromkeys(names))

def check_inputs(root, inputs):
    hashes(root, inputs, True)
    pinned = {input_path(root, name).resolve() for name in inputs}
    for name in mandatory(root):
        need(input_path(root, name).resolve() in pinned, 'required input not pinned: '+name)
    # Derive the complete library list from saved resolved configs, without EDA.
    def walk(obj):
        if isinstance(obj, dict):
            for value in obj.values(): yield from walk(value)
        elif isinstance(obj, list):
            for value in obj: yield from walk(value)
        elif isinstance(obj, str) and re.search(r'\.(lib|lef|tlef)(\.gz)?$', obj, re.I):
            yield obj
    required = set()
    for stage in ['29-openroad-detailedplacement','36-openroad-repairdesignpostgrt',
                  '39-openroad-resizertimingpostgrt','42-soc-repairantennaspostdrt','52-openroad-rcx']:
        config = read(local(root, D+'/'+stage+'/config.json'))
        for key in ['LIB', 'TECH_LEFS', 'CELL_LEFS', 'MACROS']:
            need(key in config and config[key], 'missing saved library configuration: '+key)
            required.update(walk(config[key]))
    need(required, 'resolved Liberty/LEF list is empty')
    registered = read(local(root,
        'SoC/reports/m6-l2/soc-T043/baseline/liberty-lef.json'))['source_manifest']
    need(type(registered) is dict and registered, 'registered library sources missing')
    for name, record in registered.items():
        required.add(name)
        need(digest(input_path(root, name)) == record['sha256'],
             'registered library source changed: '+name, 'FAIL')
    for name in required:
        need(input_path(root, name).resolve() in pinned, 'library/source not pinned: '+name)

def source_pin_check(root):
    paths = [root/'SoC/reports/m6-l2/soc-T050/preflight-b0.json',
             root/'SoC/reports/m6-l2/soc-T050/prev-run-1/preflight-b0.json']
    records = [read(p)['hashes'] for p in paths if p.is_file()]
    need(records, 'T050 registered preflight is missing')
    for name in FIXED:
        matches = []
        for record in records:
            for key,v in record.items():
                if key == name or key.endswith('/'+name):
                    matches.append(v['expected'])
        need(matches and len(set(matches)) == 1, 'ambiguous/missing registered T050 input: '+name)
        need(digest(local(root,name)) == matches[0], 'T050 registered hash differs: '+name)
    for name,h in SHA36.items():
        need(digest(local(root,D+'/36-openroad-repairdesignpostgrt/'+name))==h, 'd36 pin mismatch')

def check_seal(root):
    seal = read(root/R/'hashes.json')
    hashes(root,seal['files'])
    inputs = read(root/R/'input-hashes.json')
    check_inputs(root, inputs)
    source_pin_check(root)
    need(read(root/R/'gates.json') == contract(), 'gate contract changed')
    check_plan(root)
    return seal

def gate(root, phase, registration_time):
    # Collect independent failures before stopping; missing evidence must not
    # hide measured threshold failures in the rest of the readable evidence.
    need(phase in APPLIES, 'unknown phase')
    issues=[]
    def check(label,fn):
        try:
            return fn()
        except (Block,KeyError,ValueError,TypeError,OSError,AttributeError,IndexError,OverflowError) as exc:
            issues.append((getattr(exc,'status','CANNOT-VERIFY'),label,str(exc)))
            return None
    folder = root/R/phase
    def document(name):
        def load():
            obj=read(folder/name)
            need(type(obj) is dict, 'missing/nonobject document')
            return obj
        return check(name,load)
    if phase!='B0':
        check('registration hashes',lambda:hashes(root,read(root/R/'hashes.json')['files']))
        check('plan',lambda:check_plan(root))
    v = document('verdict.json')
    m = document('measure.json')
    if v is not None:
        check('verdict.phase',lambda:need(v['phase']==phase, 'verdict phase mismatch'))
        check('verdict.status',lambda:need(v['status']=='PASS', 'verdict blocks '+phase+': '+str(v),
             'FAIL' if v['status']=='FAIL' else 'CANNOT-VERIFY'))
        check('verdict.unknown',lambda:need(count(v['unknown'])==0, 'UNKNOWN blocks '+phase))
    if m is not None:
        check('measure.phase',lambda:need(m['phase']==phase, 'measure phase mismatch'))
        check('measure.sources',lambda:hashes(root,m['sources']))
    for i in range(1,10):
        label='H'+str(i)
        expected = 'PASS' if i in APPLIES[phase] else 'CHUA-KIEM'
        def gate_evidence():
            need(v is not None, 'verdict unavailable')
            g=v['gates'][label]
            need(type(g) is dict, 'missing/nonobject gate')
            check(label+'.status',lambda:need(g['status']==expected,
                  'missing/wrong applicability/status: '+str(g.get('status'))))
            if expected!='PASS': return
            need(type(g['sources']) is list and g['sources'], 'gate without evidence')
            for name in g['sources']:
                check(label+'.sources',lambda:need(m is not None and name in m['sources'],
                      'gate evidence has no measured hash: '+str(name)))
        check(label,gate_evidence)
    for key,(op,bound) in rules(phase).items():
        def threshold():
            need(m is not None and type(m.get('metrics')) is dict, 'metrics unavailable')
            need(key in m['metrics'], 'missing metric')
            value=m['metrics'][key]
            detail='%s=%r %s %s'%(key,value,op,bound)
            try:
                value=count(value) if op=='eq' and type(bound) is int else number(value)
            except Block as exc:
                raise Block(detail+': '+str(exc)) from exc
            if op=='le' and '_delta_' not in key:
                need(value>=0,'negative magnitude: '+detail)
            need({'eq':value==bound,'le':value<=bound,'ge':value>=bound}[op],
                 'measured threshold failed: '+detail,'FAIL')
        check('metrics.%s (%s %s)'%(key,op,bound),threshold)
    if phase!='B0':
        st,fi = document('started.json'),document('finished.json')
        tag = 'dry-T051' if phase=='dry' else 'soc-T051-'+phase
        for name,z in [('started',st),('finished',fi)]:
            if z is None: continue
            check(name+'.tag/image',lambda:need(z['tag']==tag and z['image']==IMAGE, 'lifecycle tag/image mismatch'))
            check(name+'.hashes',lambda:need(z['hashes']==read(root/R/'hashes.json')['files'], 'lifecycle registration mismatch'))
            check(name+'.parent_hashes',lambda:hashes(root,z['parent_hashes'],True))
        parent = check('initial-state parent',lambda:(D+'/29-openroad-detailedplacement/state_out.json' if phase=='C600' else
                  read(root/R/'C600/measure.json')['checkpoint36'] if phase=='G40' else
                  D+'/36-openroad-repairdesignpostgrt/state_out.json'))
        if st is not None:
            check('started.initial-state',lambda:need(parent is not None and parent in st['parent_hashes'], 'wrong/missing initial-state parent'))
            if m is not None:
                check('measure.parent_hashes',lambda:need(st['parent_hashes']==m['parent_hashes'], 'measurement parent mismatch'))
        if st is not None and fi is not None:
            check('lifecycle.parent_hashes',lambda:need(st['parent_hashes']==fi['parent_hashes'], 'parent changed during tag'))
            check('lifecycle.utc',lambda:need(utc(registration_time)<utc(st['utc'])<=utc(fi['utc']), 'registration/start/finish ordering'))
            check('lifecycle.duration',lambda:need((utc(fi['utc'])-utc(st['utc'])).total_seconds()<=2400, 'tag over 40 minutes'))
            check('lifecycle.elapsed_seconds',lambda:need(number(fi['elapsed_seconds'])<=2400 and abs(fi['elapsed_seconds']-
                  (utc(fi['utc'])-utc(st['utc'])).total_seconds())<=5,'inconsistent elapsed time'))
        if fi is not None:
            check('finished.reason',lambda:need(fi['reason'] is None, 'supervisor/log reported an error'))
            check('finished.exit',lambda:need(type(fi['exit']) is int and fi['exit']==0, 'missing/failed container exit'))
            for k in ['timed_out','oom_killed','kernel_oom','c5_stopped']:
                check('finished.'+k,lambda:need(fi[k] is False, 'missing/failed lifecycle: '+k))
            check('finished.container_stopped',lambda:need(fi['container_stopped'] is True, 'container stop unconfirmed'))
            check('finished.peak_rss_mb',lambda:need(number(fi['peak_rss_mb'])>0, 'missing peak RSS'))
            check('finished.elapsed_seconds',lambda:need(number(fi['elapsed_seconds'])>=0, 'missing elapsed time'))
        if phase=='C600':
            check('C600 checkpoint36',lambda:checkpoint36(root))
        if phase=='G40':
            check('C600 gate',lambda:gate(root,'C600',registration_time))
            proof=check('C600 checkpoint36',lambda:checkpoint36(root))
            check('C600 sink-map',lambda:check_sink_map(root))
            if proof is not None and st is not None:
                check('G40 parent proof',lambda:need(all(st['parent_hashes'].get(n)==h for n,h in proof[1].items()),
                      'G40 lifecycle parent lacks producing-step proof'))
            if m is not None:
                check('G40 model hash',lambda:need(R+'/model-324.json' in m['sources'], 'model is not hashed evidence'))
                for kind,baseline in [('slew',351),('cap',284)]:
                    def reduction():
                        a=number(m['metrics']['reduction_'+kind]);b=number(m['metrics']['residual_upper_'+kind])
                        need(a>=baseline-b, 'H7 reduction_%s=%s inconsistent with H9 residual_upper_%s=%s (required >= %s)'%
                             (kind,a,kind,b,baseline-b),'FAIL')
                    check('H7/H9 '+kind,reduction)
    if issues:
        status='CANNOT-VERIFY' if any(s=='CANNOT-VERIFY' for s,_,_ in issues) else 'FAIL'
        raise Block('gate diagnostics for '+phase+':\n'+'\n'.join('%s: %s: %s'%item for item in issues),status)
    return v

def quota(path,floor):
    result = {'utc':now(),'source':None,'safety_floor_pct':floor,'accounts':{
        a:{'weekly_remaining_pct':None} for a in ['codexA','codexB']}}
    try:
        snap=read(path)
        result['source']=snap['source']
        age=(utc(now())-utc(snap['utc'])).total_seconds()
        result['snapshot_utc']=snap['utc']
        for a in result['accounts']:
            value=snap['accounts'][a]['weekly_remaining_pct']
            if value is not None:
                number(value)
                need(0<=value<=100,'quota outside percent range')
                result['accounts'][a]['weekly_remaining_pct']=value
        need(snap['source']=='codex-official' and 0<=age<=300,'missing/stale official quota')
        need(20<=number(floor)<=100,'quota safety floor below 20%')
        for a,v in result['accounts'].items():
            need(number(v['weekly_remaining_pct'])>=floor,a+' below safety quota')
        result['status']='PASS'
    except Exception as exc:
        result.update(status='CANNOT-VERIFY',reason=str(exc))
    print(json.dumps(result,ensure_ascii=False))
    return result['status']=='PASS'

def run(argv):
    return subprocess.check_output(argv,text=True,timeout=30).strip()

def check_prep(root):
    names=CODE+[R+'/'+s for s in ['prediction.md','gates.json','plan.json']]
    for name in names:
        p=local(root,name)
        entry=subprocess.check_output(['git','ls-tree','-z','HEAD','--',name],cwd=root,timeout=30)
        need(bool(entry),'PREP file not tracked at HEAD: '+name)
        metadata,path=entry.rstrip(b'\0').split(b'\t')
        mode,kind,oid=metadata.split()
        need(path.decode()==name and kind==b'blob' and mode in [b'100644',b'100755'],
             'PREP file is not a regular HEAD blob: '+name)
        index=subprocess.check_output(['git','ls-files','--stage','-z','--',name],cwd=root,timeout=30)
        need(index==mode+b' '+oid+b' 0\t'+path+b'\0','PREP index differs from HEAD: '+name)
        blob=subprocess.check_output(['git','cat-file','blob',oid.decode()],cwd=root,timeout=30)
        need(hashlib.sha256(blob).hexdigest()==digest(p),'PREP worktree differs from HEAD: '+name)
        need(bool(p.stat().st_mode & 0o111)==(mode==b'100755'),'PREP executable mode differs from HEAD: '+name)
    # This mode resumes only PREP, never an earlier B0/tag/report session.
    allowed={root/R/s for s in ['prediction.md','gates.json','plan.json']}
    for p in (root/R).iterdir():
        need(p in allowed,'unexpected evidence in PREP directory: '+str(p.relative_to(root)))

def commit_files(root, names, message):
    need(not run(['git','diff','--cached','--name-only']), 'index is not empty')
    for name in names:
        p=local(root,name)
        need(p.stat().st_size<1048576,'file is not <1 MiB: '+name)
        need(not any(part=='runs' for part in p.parts),'run file forbidden in commit')
        need(not re.search(r'\.(odb|def|spef|gds)(\.|$)',name,re.I),'heavy view forbidden')
    subprocess.run(['git','add','--']+names,check=True)
    staged=run(['git','diff','--cached','--name-only']).splitlines()
    need(set(staged)<=set(names),'unexpected staged file')
    if staged:
        subprocess.run(['git','-c','core.hooksPath=/dev/null','commit','-m',message,'--']+names,check=True)
    return run(['git','rev-parse','HEAD'])

def main():
    action=sys.argv[1]
    if action=='contract':
        print(json.dumps(contract(),indent=2)); return
    if action=='quota':
        sys.exit(0 if quota(sys.argv[2],float(sys.argv[3])) else 1)
    root=Path(sys.argv[2]).resolve()
    if action=='prep-check':
        check_prep(root); print('nine PREP files match HEAD and index'); return
    if action=='plan':
        check_plan(root); print('complete plan PASS'); return
    if action=='gate':
        gate(root,sys.argv[3],sys.argv[4]); print('file verdict PASS:',sys.argv[3]); return
    if action=='preflight':
        source_pin_check(root)
        print(json.dumps({'utc':now(),'image':IMAGE,'hashes':{
            n:digest(local(root,n)) for n in mandatory(root)}})); return
    if action=='register':
        need(read(root/R/'gates.json')==contract(),'gates.json differs from --contract')
        inputs=read(root/R/'input-hashes.json'); check_inputs(root, inputs)
        check_plan(root)
        files=CODE+['AI/T051-DE.md','AI/run_t051_sangloc_all.sh']+[R+'/'+s for s in
            ['prediction.md','gates.json','plan.json','input-hashes.json','manifest-324.json','whitelist.json']]
        # Any additional parser/gate helper authored under R is registered too.
        files += [n for n in inputs if n.startswith(R+'/') and n.endswith(('.py','.tcl','.sh'))]
        files=list(dict.fromkeys(files))
        for name in files: local(root,name)
        seal={'schema':'T051-runner-v2','files':{n:digest(root/n) for n in files}}
        (root/R/'hashes.json').write_text(json.dumps(seal,indent=2)+'\n')
        names=files+[R+'/hashes.json',R+'/B0/measure.json',R+'/B0/verdict.json']
        print(commit_files(root,names,'T051: register frozen prediction, gates, plan, parser and input hashes')); return
    if action=='frozen':
        seal=check_seal(root)
        commit,expected=sys.argv[3:5]
        need(digest(root/R/'hashes.json')==expected,'registration seal changed')
        for name in list(seal['files'])+[R+'/hashes.json']:
            blob=subprocess.check_output(['git','show',commit+':'+name],timeout=30)
            need(hashlib.sha256(blob).hexdigest()==digest(root/name),'registered git blob differs: '+name)
        need(run(['git','rev-parse','HEAD'])==commit,'HEAD moved after registration')
        need(utc(run(['git','show','-s','--format=%cI',commit]))<utc(now()),'registration time is in future')
        print('frozen files and registered git blobs match'); return
    if action=='command':
        phase=sys.argv[3]
        # Adapter is frozen; run in print-only mode. No shell interpretation of argv.
        raw=run(['bash',O+'/run_t051_tag.sh','--print-command',phase])
        argv=json.loads(raw)
        need(type(argv) is list and len(argv)>=2 and all(type(a) is str for a in argv),'bad argv')
        need(argv==['python3','/work/openlane/soc/'+('dryrun_t051.py' if phase=='dry' else 'flow_t051.py'),
                    '--phase',phase,'--plan','/work/reports/m6-l2/soc-T051/plan.json',
                    '--output','/out'],'unregistered command/flags')
        print(json.dumps(argv)); return
    if action=='parents':
        phase=sys.argv[3]
        if phase=='G40':
            need(read(root/R/'C600/verdict.json')['status']=='PASS', 'C600 parent is not PASS')
            p,proof=checkpoint36(root)
            check_sink_map(root)
            print(json.dumps(proof)); return
        elif phase=='C600': p=D+'/29-openroad-detailedplacement/state_out.json'
        else: p=D+'/36-openroad-repairdesignpostgrt/state_out.json'
        names=[p]
        state=read(local(root,p))
        for k in ['odb','def','nl','pnl','sdc']:
            s=state[k]
            need(type(s) is str,'missing parent view')
            if s.startswith('/out/') and phase=='G40':
                s=O+'/runs/soc-T051-C600/'+s[5:]
            elif s.startswith('/work/'): s='SoC/'+s[6:]
            else: need(False,'parent path does not resolve')
            need((phase!='G40' or s.startswith(O+'/runs/soc-T051-C600/')),'G40 view borrowed from d')
            names.append(s)
        # BASE additionally measures d39 GRT and d42 RCX; dry also loads d42.
        if phase in ['BASE','dry']:
            names += mandatory(root)
        print(json.dumps({n:digest(local(root,n)) for n in names})); return
    if action=='phase-seal':
        phase=sys.argv[3]; folder=root/R/phase
        measure=read(folder/'measure.json')
        names=[R+'/'+phase+'/'+n for n in ['measure.json','verdict.json']]
        if phase!='B0':
            names += [R+'/'+phase+'/'+n for n in ['started.json','finished.json','parents.json',
                       'command.json','docker-command.json','container-inspect.json','container.log','memory.jsonl',
                       'kernel-oom-before.txt','kernel-oom-after.txt']]
        mapping={n:digest(local(root,n)) for n in names}
        mapping.update(measure['sources'])
        if phase=='C600':
            _,proof=checkpoint36(root)
            mapping.update(proof)
            mapping_name=check_sink_map(root)
            mapping[mapping_name]=digest(local(root,mapping_name))
        (folder/'runner-seal.json').write_text(json.dumps(mapping,indent=2)+'\n')
        print(digest(folder/'runner-seal.json')); return
    if action=='phase-check':
        p=root/R/sys.argv[3]/'runner-seal.json'
        need(digest(p)==sys.argv[4],'phase evidence seal changed','FAIL')
        hashes(root,read(p)); return
    if action=='scope':
        allowed=CODE+[R, 'AI/T051-BAOCAO.md','AI/T051-RASOAT.md']
        need(not run(['git','diff','--cached','--name-only']),'worker staged changes')
        for item in subprocess.check_output(['git','status','--porcelain=v1','-z','--untracked-files=all']).split(b'\0'):
            if item:
                name=item[3:].decode()
                need(name in allowed or name.startswith(R+'/'),'worker changed forbidden path: '+name,'FAIL')
        return
    if action=='final-commit':
        names=CODE+['AI/T051-BAOCAO.md','AI/T051-RASOAT.md']
        seal=root/R/'hashes.json'
        if seal.exists():
            names+=list(read(seal)['files'])+[R+'/hashes.json']
        # Only selected small artifacts, explicitly listed by worker under R.
        listing=root/R/'COMMIT-LIST.txt'
        local(root,str(listing.relative_to(root)))
        for s in listing.read_text().splitlines():
            need(s.startswith(R+'/'),'commit-list outside R')
            names.append(s)
        names += [R+'/COMMIT-LIST.txt']
        names=list(dict.fromkeys(n for n in names if (root/n).exists()))
        # Reject ALL dirty paths outside this exact list, including untracked files.
        dirty=subprocess.check_output(['git','status','--porcelain=v1','-z','--untracked-files=all'])
        for item in dirty.split(b'\0'):
            if item:
                need(item[:2] not in [b'R ',b' R',b'C '],'renames/copies forbidden')
                need(item[3:].decode() in names,'unexpected dirty path: '+item[3:].decode())
        print(commit_files(root,names,'T051: screening evidence, stopped gates and independent review')); return
    raise ValueError('unknown helper action')

try:
    main()
except Exception as exc:
    status=getattr(exc,'status','CANNOT-VERIFY')
    print(status+':',str(exc),file=sys.stderr)
    sys.exit(2 if status=='FAIL' else 3)
PY
}

quota_ok() { py quota "$QUOTA_FILE" "$QUOTA_MIN" >>"$LOG" 2>&1; }
remaining() {
  python3 -c 'import math,sys,time; print(math.floor(min(float(sys.argv[1])-time.time(), float(sys.argv[2])-time.monotonic())))' \
    "$DEADLINE" "$MONO_DEADLINE"
}
frozen_ok() { py frozen "$REPO" "$REG_COMMIT" "$REG_SHA" >>"$LOG" 2>&1; }
evidence_ok() {
  local p
  for p in "${!PHASE_SEALS[@]}"; do
    py phase-check "$REPO" "$p" "${PHASE_SEALS[$p]}" >>"$LOG" 2>&1 || return 1
  done
}
seal_phase() {
  local value
  value=$(py phase-seal "$REPO" "$1" 2>>"$LOG") || return 1
  PHASE_SEALS[$1]=$value
  say "evidence phase=$1 seal=$value"
}
idle() {
  local ids
  ids=$(timeout 30s docker ps -q) || return 1
  [[ -z $ids ]] && flock -n "$HOME/.openlane.lock" true
}
unused() {
  local phase=$1 tag ids
  tag=$(tag_for "$phase")
  [[ ! -e $RUNS/$tag && ! -e $REP/$phase/started.json && ! -e $REP/$phase/finished.json &&
     ! -e $REP/$phase/measure.json && ! -e $REP/$phase/verdict.json ]] || return 1
  ids=$(timeout 30s docker ps -aq --filter "label=t051.screen=$tag") || return 1
  [[ -z $ids ]]
}
no_later_tags() {
  local current=$1 seen=0 p
  [[ $current != B0 ]] || seen=1
  for p in "${PHASES[@]}"; do
    if ((seen)); then unused "$p" || return 1; fi
    [[ $p != "$current" ]] || seen=1
  done
}
ram_ok() {
  python3 - <<'PY'
from pathlib import Path
d={k:int(v.split()[0])*1024 for k,v in (line.split(':',1) for line in Path('/proc/meminfo').read_text().splitlines())}
print({k:d[k] for k in ['MemAvailable','SwapTotal','SwapFree']})
raise SystemExit(0 if d['MemAvailable']>=10*1024**3 else 1)
PY
}
agent() {
  local who=$1 cap=$2 phase=$3 prompt=$4 rc=0
  say "$who phase=$phase timeout=${cap}s start"
  timeout --kill-after=10s "${cap}s" "$who" exec -s danger-full-access \
    -c 'model_reasoning_effort="xhigh"' "$prompt" </dev/null >>"$LOG" 2>&1 || rc=$?
  say "$who phase=$phase exit=$rc"
  return "$rc"
}

# Independent session. This process, not a Codex worker, owns flock and the tag.
# It is started with setsid/nohup and survives a caller exit or quota exhaustion.
# Never remove a container: stopped inspection data is part of the evidence.
supervise() {
  local phase=$1 deadline=$2 mono_deadline=$3 dir tag
  dir="$REPO/$REP/$phase"; tag=$(tag_for "$phase")
  # The Python supervisor holds the flock until Docker confirms stopped. If the
  # daemon is unreachable, it keeps retrying with the lock held (fail closed).
  python3 - "$REPO" "$dir" "$tag" "$deadline" "$mono_deadline" "$IMAGE" "$HOME/.openlane.lock" <<'PY'
import datetime as dt
import fcntl
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time

root,out,tag,total_deadline,total_mono,image,lockfile=sys.argv[1:]
root,out=Path(root),Path(out)
total_deadline=float(total_deadline)
# Both deadlines originate before B0; never reconstruct the monotonic deadline
# at launch, which would grant more time after a wall-clock rollback.
total_mono=float(total_mono)
if not all(0<t<float('inf') for t in [total_deadline,total_mono]):
    raise SystemExit('invalid total deadline')
tag_mono=None
stop_requested=False
class BudgetExpired(RuntimeError): pass
def remaining():
    limits=[total_deadline-time.time(),total_mono-time.monotonic()]
    if tag_mono is not None: limits.append(tag_mono-time.monotonic())
    return min(limits)
def guard():
    if stop_requested or remaining()<=0:
        raise BudgetExpired('tag/total budget exhausted or stop requested')
def request_stop(signum, frame):
    global stop_requested
    stop_requested=True
for sig in [signal.SIGTERM,signal.SIGINT,signal.SIGHUP]: signal.signal(sig,request_stop)
guard()
lock=open(lockfile,'a')
fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
def stamp(): return dt.datetime.now(dt.timezone.utc).isoformat()
def write(name,obj,launch=False):
    tmp=out/(name+'.tmp'); tmp.write_text(json.dumps(obj,indent=2)+'\n')
    if launch: guard()  # A slow temporary write must not publish a late start.
    tmp.replace(out/name)
def call(args,cleanup=False):
    # Cleanup/inspection must remain possible after expiry while holding flock.
    if not cleanup: guard()
    left=remaining()
    if not cleanup and left<=0: raise BudgetExpired('no time left for Docker command')
    cap=min(30,left) if left>0 else 30
    return subprocess.check_output(['docker']+args,text=True,timeout=cap).strip()
def mem():
    d={k:int(v.split()[0])*1024 for k,v in (s.split(':',1) for s in Path('/proc/meminfo').read_text().splitlines())}
    return d['MemAvailable'],d['SwapTotal']-d['SwapFree']
def oom_snapshot(cleanup=False):
    if not cleanup: guard()
    try:
        left=remaining()
        if not cleanup and left<=0: raise BudgetExpired('no time left for kernel snapshot')
        cap=min(10,left) if left>0 else 10
        return subprocess.check_output(['dmesg','--color=never'],text=True,stderr=subprocess.DEVNULL,timeout=cap)
    except Exception: return None

if call(['ps','-q']): raise SystemExit('machine no longer idle under lock')
guard()
if call(['ps','-aq','--filter','label=t051.screen='+tag]): raise SystemExit('tag already used')
guard()
# Finish potentially slow reads/snapshots before reserving the one-use tag.
argv=json.loads((out/'command.json').read_text())
seal=json.loads((root/'SoC/reports/m6-l2/soc-T051/hashes.json').read_text())['files']
parents=json.loads((out/'parents.json').read_text())
before=oom_snapshot()
guard()
if type(before) is not str or not before.strip():
    raise SystemExit('CHUA-KIEM: missing/unreadable kernel OOM snapshot before tag reservation')
(out/'kernel-oom-before.txt').write_text(before)
if (out/'kernel-oom-before.txt').read_text()!=before:
    raise SystemExit('CHUA-KIEM: incomplete kernel OOM snapshot before tag reservation')
guard()
available,swap=mem()
if available<1024**3 and swap>14*1024**3: raise SystemExit('C5 before tag reservation')
run_dir=root/'SoC/openlane/soc/runs'/tag
name='t051-'+tag
cmd=['create','--name',name,'--network=none','--pull=never','--memory=8g',
     '--user',str(os.getuid())+':'+str(os.getgid()),'-e','PYTHONDONTWRITEBYTECODE=1',
     '--label','t051.screen='+tag,'--read-only','--workdir','/out',
     '-e','TMPDIR=/out','-e','HOME=/out',
     '-v',str(root/'SoC')+':/work:ro','-v',str(Path.home()/'m6-pdk')+':/pdk:ro',
     '-v',str(run_dir)+':/out:rw',image]+argv
begin=time.monotonic(); tag_mono=begin+2400
guard()
run_dir.mkdir()  # Exclusive reservation, guarded after all slow preflight.
started={'utc':stamp(),'tag':tag,'image':image,'parent_hashes':parents,'hashes':seal,
         'supervisor_pid':os.getpid()}
timed_out=False; c5=False; peak=None; peak_memory=None; cid=None; state=None; reason=None
try:
    guard()
    write('started.json',started,launch=True)
    write('docker-command.json',{'create':['docker']+cmd,'start':['docker','start',name]})
    guard()
    cid=call(cmd)
    guard()  # A slow/ambiguous create must never open a late start.
    call(['start',cid])
    guard()
except Exception as exc:
    reason='launch: '+str(exc)
    timed_out=isinstance(exc,(BudgetExpired,subprocess.TimeoutExpired)) or remaining()<=0 or stop_requested

def safety():
    global c5,timed_out,reason
    available,swap=mem()
    c5=c5 or (available<1024**3 and swap>14*1024**3)
    timed_out=timed_out or remaining()<=0 or stop_requested
    if c5 or timed_out:
        reason='C5' if c5 else 'tag/total timeout'
    return available,swap

def halt():
    try: call(['stop','--time','10',name],cleanup=True)
    except Exception:
        try: call(['kill',name],cleanup=True)
        except Exception: pass

# Keep flock until a stopped inspection, even if the daemon is unavailable.
while True:
    try:
        available,swap=safety()
        if c5 or timed_out: halt()
        ids=call(['ps','-aq','--filter','name=^/'+name+'$'],cleanup=True)
        available,swap=safety()
        if c5 or timed_out: halt()
        if not ids:
            if cid is not None: raise RuntimeError('container disappeared before stopped evidence')
            if reason is not None: break  # No ID and no start was issued.
            raise RuntimeError('missing container')
        cid=ids
        info=json.loads(call(['inspect',cid],cleanup=True))[0]; state=info['State']
        write('container-inspect.json',info)
        available,swap=safety()
        if not state['Running']: break
        if c5 or timed_out:
            halt()
            time.sleep(2)
            continue
        stats=None
        try:
            stats=json.loads(call(['stats','--no-stream','--format','{{json .}}',cid]))
            text=stats['MemUsage'].split('/')[0].strip()
            import re
            match=re.fullmatch(r'([0-9.]+)([KMGT]?i?B)',text)
            units={'B':1,'kB':1000,'KB':1000,'MB':10**6,'GB':10**9,
                   'KiB':1024,'MiB':1024**2,'GiB':1024**3,'TiB':1024**4}
            value=float(match[1])*units[match[2]]/(1024**2)
            peak_memory=value if peak_memory is None else max(peak_memory,value)
        except Exception:
            stats=None
        available,swap=safety()
        if c5 or timed_out:
            halt()
            time.sleep(2)
            continue
        try:
            rss_code="from pathlib import Path; print(sum(int(s.split()[1]) for p in Path('/proc').glob('[0-9]*/status') for s in p.read_text().splitlines() if s.startswith('VmRSS:'))/1024)"
            rss=float(call(['exec',cid,'python3','-c',rss_code]))
            if rss>0: peak=rss if peak is None else max(peak,rss)
        except Exception:
            pass
        available,swap=safety()
        with (out/'memory.jsonl').open('a') as f:
            f.write(json.dumps({'utc':stamp(),'mem_available_bytes':available,
                               'swap_used_bytes':swap,'docker_stats':stats,
                               'sampled_peak_rss_mb':peak})+'\n')
        if c5 or timed_out: halt()
    except Exception as exc:
        reason='supervisor/daemon evidence: '+str(exc)
        timed_out=True
        try: call(['kill',name],cleanup=True)
        except Exception: pass
    time.sleep(2 if timed_out or c5 else max(0,min(2,remaining())))
after=oom_snapshot(cleanup=True)
(out/'kernel-oom-after.txt').write_text(after if after is not None else 'CHUA-KIEM\n')
kernel=None if before is None or after is None or not after.startswith(before) else any(
    s in after[len(before):].lower() for s in ['out of memory','oom-kill','killed process'])
if cid:
    try:
        with (out/'container.log').open('a') as f:
            subprocess.run(['docker','logs',cid],stdout=f,stderr=subprocess.STDOUT,timeout=30,check=True)
    except Exception as exc: reason='container log incomplete: '+str(exc)
finished={**started,'utc':stamp(),'exit':None if state is None else state['ExitCode'],
    'timed_out':timed_out,'oom_killed':None if state is None else state['OOMKilled'],
    'kernel_oom':kernel,'peak_rss_mb':peak,'c5_stopped':c5,'reason':reason,
    'peak_container_memory_mb':peak_memory,'rss_sampling_seconds':2,
    'container_stopped':state is not None and state['Running'] is False,
    'elapsed_seconds':time.monotonic()-begin}
write('finished.json',finished)
# Context exit releases flock only after the stopped snapshot/finished evidence.
PY
}

# Reproducible offline regression suite; never executes the normal runner.
self_test() {
  python3 - "${BASH_SOURCE[0]}" <<'PY'
# Tests use only stdlib, temporary files and in-memory Docker/time mocks.
import ast
import builtins
import copy
import contextlib
import io
import datetime as dt
import hashlib
import json
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import types
from unittest.mock import patch

script=Path(sys.argv[1]).resolve()
source=script.read_text()
blocks=re.findall(r"<<'PY'\n(.*?)\nPY",source,re.S)
for block in blocks: compile(block,'embedded-python','exec')
helper={}
exec(compile(blocks[0].split('\ntry:\n    main()')[0],'runner-helper','exec'),helper)
supervisor=next(b for b in blocks if 'total_mono=' in b)
repo=script.parent.parent
R=helper['R']; O=helper['O']; D=helper['D']
passed=[]
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def put(root,name,obj):
    p=root/name; p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(obj)+'\n'); return p
def expect(label,fn,valid=True):
    try: fn()
    except (helper['Block'],KeyError,ValueError,FileNotFoundError,TypeError) as exc:
        if valid: raise AssertionError(label+': '+str(exc)) from exc
    else:
        if not valid: raise AssertionError(label+': invalid fixture accepted')
    passed.append(label)

# Explicit, independently listed IDs/thresholds; never construct valid fixtures
# from check_plan(), rules() or contract(). Captured source files remain read-only.
prefix=['OpenROAD.CTS','OpenROAD.STAMidPNR-1','OpenROAD.ResizerTimingPostCTS',
        'OpenROAD.STAMidPNR-2','OpenROAD.GlobalRouting','OpenROAD.CheckAntennas',
        'OpenROAD.RepairDesignPostGRT']
after=['SoC.InsertChannelWaypoints','Odb.DiodesOnPorts','Odb.HeuristicDiodeInsertion',
       'OpenROAD.RepairAntennas','OpenROAD.ResizerTimingPostGRT','SoC.STAMidPNR3Corner']
tail=['OpenROAD.DetailedRouting','SoC.RepairAntennasPostDRT','Odb.RemoveRoutingObstructions',
      'OpenROAD.CheckAntennas-1','Checker.TrDRC','Odb.ReportDisconnectedPins',
      'Checker.DisconnectedPins','Odb.ReportWireLength','Checker.WireLength',
      'OpenROAD.FillInsertion','Odb.CellFrequencyTables','OpenROAD.RCX','OpenROAD.STAPostPNR']
phases=['dry','BASE','C600','QS','QU','QC','G40']
d36=D+'/36-openroad-repairdesignpostgrt/state_out.json'
d39=D+'/39-openroad-resizertimingpostgrt/state_out.json'
d42=D+'/42-soc-repairantennaspostdrt/state_out.json'
with tempfile.TemporaryDirectory(prefix='t051-fixture-') as temporary:
    root=Path(temporary)
    for name in ['SoC/reports/m6-l2/soc-T050/manifest-324.json',
                 'SoC/reports/m6-l2/soc-T047/dryrun-sources.json']:
        target=root/name; target.parent.mkdir(parents=True,exist_ok=True); shutil.copyfile(repo/name,target)
    for p in (repo/D).glob('*/config.json'):
        target=root/p.relative_to(repo); target.parent.mkdir(parents=True,exist_ok=True); shutil.copyfile(p,target)
    manifest=json.loads((root/'SoC/reports/m6-l2/soc-T050/manifest-324.json').read_text())
    put(root,R+'/manifest-324.json',manifest)
    insertion=root/O/'insert_t051.py'; insertion.parent.mkdir(parents=True,exist_ok=True)
    insertion.write_text('def map_by_functional_sinks():\n    pass\n')
    algorithm={'file':O+'/insert_t051.py','sha256':sha(insertion),'function':'map_by_functional_sinks'}
    plan={'mapping_algorithm':algorithm,'phases':{}}
    for phase in phases:
        q={'initial_state':D+'/29-openroad-detailedplacement/state_out.json' if phase=='C600' else
           'C600:checkpoint36' if phase=='G40' else d36,
           'cts_wire_length':600 if phase in ['C600','G40'] else 1000,
           'config_overrides':{'CTS_CLK_MAX_WIRE_LENGTH':600} if phase in ['C600','G40'] else {},
           'insertion':phase in ['QS','QU','QC','G40'], 'roots':[],
           'step_ids':[] if phase in ['dry','BASE'] else prefix+after if phase=='C600' else
           after if phase=='G40' else after+tail}
        if phase=='dry': q.update(mode='capability-probes',source_states=[d36,d42],scratch_only=True)
        if phase=='BASE':
            q.update(mode='read-only-sta',measurements=[
                {'state':s,'parasitics':'GRT','rc':['nom'],'pvt':['TT','SS','FF'],'edges':['rise','fall']}
                for s in [d36,d39]]+[
                {'state':d42,'parasitics':'d52-SPEF','rc':['min','nom','max'],
                 'pvt':['TT','SS','FF'],'edges':['rise','fall']}])
        if phase in ['QS','QU','QC']:
            q['roots']=[{'QS':'g_tensor_sram.u_tensor_ram.dout[7][7]','QU':'_16400_','QC':'net6044'}[phase]]
            q['buffer_count']=1
            q['buffer_master']='sky130_fd_sc_hd__'+('buf_2' if phase=='QS' else 'clkbuf_8')
        if phase=='G40':
            q['roots']=[r['net'] for r in manifest['nets']]
            q['root_groups']={r['net']:r['group'] for r in manifest['nets']}
        plan['phases'][phase]=q
    def plan_case(label,change,valid=False):
        obj=copy.deepcopy(plan); change(obj); put(root,R+'/plan.json',obj)
        expect(label,lambda:helper['check_plan'](root),valid)
        put(root,R+'/plan.json',plan)
    plan_case('plan: complete seven phases',lambda p:None,True)
    for phase in phases:
        plan_case('R1: forbidden Magic '+phase,
                  lambda p,x=phase:p['phases'][x]['step_ids'].append('Magic.DRC'))
        plan_case('R1: wrong parent '+phase,lambda p,x=phase:p['phases'][x].update(initial_state=d42))
        plan_case('R1: repair override '+phase,
                  lambda p,x=phase:p['phases'][x]['config_overrides'].update(GRT_DESIGN_REPAIR_MAX_WIRE_LENGTH=600))
        plan_case('R1: hidden flags '+phase,lambda p,x=phase:p['phases'][x].update(extra_steps=['Magic.DRC']))
    for step in prefix+after:
        plan_case('R1: C600 missing '+step,lambda p,s=step:p['phases']['C600']['step_ids'].remove(s))
    for phase in ['QS','QU','QC']:
        for step in after+tail:
            plan_case('R1: '+phase+' missing '+step,lambda p,x=phase,s=step:p['phases'][x]['step_ids'].remove(s))
        for step in ['OpenROAD.RepairDesignPostGPL','OpenROAD.CTS','Yosys.Synthesis']:
            plan_case('R1: '+phase+' injected '+step,lambda p,x=phase,s=step:p['phases'][x]['step_ids'].insert(1,s))
    plan_case('R1: BASE empty request',lambda p:p['phases']['BASE'].update(measurements=[]))
    plan_case('R1: BASE RCX from d36',lambda p:p['phases']['BASE']['measurements'][2].update(state=d36))
    plan_case('R1: dry wrong source',lambda p:p['phases']['dry'].update(source_states=[d36]))
    plan_case('R1: dry persistent mutation',lambda p:p['phases']['dry'].update(scratch_only=False))
    plan_case('R4: 324 wrong anchors',lambda p:p['phases']['G40'].update(roots=[str(i) for i in range(324)]))
    plan_case('R4: duplicate anchor',lambda p:p['phases']['G40']['roots'].__setitem__(0,p['phases']['G40']['roots'][1]))
    plan_case('R4: group swapped',lambda p:p['phases']['G40']['root_groups'].update(net6044='data_long'))
    plan_case('R4: missing algorithm',lambda p:p.pop('mapping_algorithm'))
    plan_case('R4: algorithm hash changed',lambda p:p['mapping_algorithm'].update(sha256='0'*64))
    plan_case('R4: algorithm function absent',lambda p:p['mapping_algorithm'].update(function='missing'))
    plan_case('R1: C600 forbidden fallback 700',lambda p:p['phases']['C600'].update(cts_wire_length=700))
    plan_case('R1: missing phase',lambda p:p['phases'].pop('BASE'))
    for phase in ['C600','QS','QU','QC','G40']:
        plan_case('R1: wrong insertion '+phase,lambda p,x=phase:p['phases'][x].update(insertion=not p['phases'][x]['insertion']))
    for phase in ['QS','QU','QC']:
        plan_case('R1: wrong sample root '+phase,lambda p,x=phase:p['phases'][x].update(roots=['wrong_root']))
        plan_case('R1: wrong sample master '+phase,lambda p,x=phase:p['phases'][x].update(buffer_master='sky130_fd_sc_hd__buf_1'))
    plan_case('R1: sample inserts two buffers',lambda p:p['phases']['QU'].update(buffer_count=2))
    plan_case('R1: duplicate hook',lambda p:p['phases']['QS']['step_ids'].insert(0,'SoC.InsertChannelWaypoints'))
    plan_case('R1: reversed tail',lambda p:p['phases']['QS']['step_ids'].reverse())
    plan_case('R1: G40 routes',lambda p:p['phases']['G40']['step_ids'].append('OpenROAD.DetailedRouting'))
    for phase in ['C600','G40']:
        plan_case('R1: noninteger CTS override '+phase,
                  lambda p,x=phase:p['phases'][x]['config_overrides'].update(CTS_CLK_MAX_WIRE_LENGTH=600.0))
    for step in after:
        plan_case('R1: G40 missing '+step,lambda p,s=step:p['phases']['G40']['step_ids'].remove(s))
    raw=json.dumps(plan)
    for label,bad in [
        ('duplicate phases', '{"phases":{},'+raw[1:]),
        ('hidden forbidden dry step',raw.replace('"step_ids": []',
            '"step_ids": ["Magic.DRC"], "step_ids": []',1))]:
        (root/R/'plan.json').write_text(bad)
        expect('R1: reject '+label,lambda:helper['check_plan'](root),False)
    put(root,R+'/plan.json',plan)
    capture_name='SoC/reports/m6-l2/soc-T047/dryrun-sources.json'
    capture=json.loads((root/capture_name).read_text())
    incomplete=copy.deepcopy(capture)
    incomplete['numbered_steps']['Steps']=[row for row in incomplete['numbered_steps']['Steps']
                                         if row[1]!='OpenROAD.ResizerTimingPostCTS']
    put(root,capture_name,incomplete)
    plan_case('R1: missing factory ID cannot erase real d step',
              lambda p:p['phases']['C600']['step_ids'].remove('OpenROAD.ResizerTimingPostCTS'))
    put(root,capture_name,capture)
    rebuilt=copy.deepcopy(manifest);rebuilt['groups']['clock']=0
    put(root,R+'/manifest-324.json',rebuilt)
    expect('R4: B0 group totals contradict identities',lambda:helper['check_plan'](root),False)
    put(root,R+'/manifest-324.json',manifest)
    plan_case('R4: anchor order does not change identity',lambda p:p['phases']['G40']['roots'].reverse(),True)
    # Exercise registration and frozen revalidation entrypoints with I/O checks
    # stubbed only for input pinning. Any git/subprocess call is a test failure.
    class NoProcesses:
        def __getattr__(self,name): raise AssertionError('registration reached subprocess '+name)
    badplan=copy.deepcopy(plan);badplan['phases']['BASE']['step_ids']=['Magic.DRC']
    put(root,R+'/plan.json',badplan)
    put(root,R+'/gates.json',helper['contract']());put(root,R+'/input-hashes.json',{'fixture':'hash'})
    put(root,R+'/hashes.json',{'files':{R+'/plan.json':sha(root/R/'plan.json')}})
    for command in ['register','frozen']:
        def blocked_entry(command=command):
            with patch.dict(helper,{'check_inputs':lambda *a:None,'source_pin_check':lambda *a:None,
                                    'subprocess':NoProcesses()}),patch.object(sys,'argv',['test',command,str(root)]):
                helper['main']()
        expect('R1: invalid plan blocked by '+command+' before git',blocked_entry,False)
    put(root,R+'/plan.json',plan)
    # Provenance: use a shifted ordinal to prove no dependency on directory 36.
    cpdir=O+'/runs/soc-T051-C600/73-openroad-repairdesignpostgrt'
    cp=cpdir+'/state_out.json'; provenance={}
    cpstate={}
    for key,suffix in [('odb','odb'),('def','def'),('nl','nl.v'),('pnl','pnl.v'),('sdc','sdc')]:
        n=cpdir+'/soc_top.'+suffix
        p=root/n; p.parent.mkdir(parents=True,exist_ok=True); p.write_text('fixture '+key+'\n')
        cpstate[key]='/out/73-openroad-repairdesignpostgrt/'+p.name
        provenance[n]=sha(p)
    # Construct an actual DEF terminal table for every original functional sink.
    pins=sorted({pin for row in manifest['nets'] for pin in row['functional_leaves']})
    nets={pin:'c600_net_'+str(i) for i,pin in enumerate(pins)}
    defpath=root/cpdir/'soc_top.def'
    defpath.write_text('NETS '+str(len(pins))+' ;\n'+''.join(
        '- '+nets[pin]+' ( '+pin.rsplit('/',1)[0]+' '+pin.rsplit('/',1)[1]+' ) ;\n' for pin in pins)+'END NETS\n')
    provenance[str(defpath.relative_to(root))]=sha(defpath)
    cpcfg=json.loads((root/D/'36-openroad-repairdesignpostgrt/config.json').read_text())
    put(root,cpdir+'/config.json',cpcfg);put(root,cp,cpstate)
    cts_name=O+'/runs/soc-T051-C600/67-openroad-cts/config.json'
    cts_cfg=json.loads((root/D/'30-openroad-cts/config.json').read_text())
    cts_cfg['CTS_CLK_MAX_WIRE_LENGTH']=600;put(root,cts_name,cts_cfg)
    for n in [cp,cpdir+'/config.json',cts_name]:provenance[n]=sha(root/n)
    mapname=R+'/C600/sink-map.json'
    sinkmap={'checkpoint36':cp,'mapping_algorithm':algorithm,'unknown':0,'roots':[
        {'anchor':r['net'],'group':r['group'],'sinks':{pin:nets[pin] for pin in r['functional_leaves']},
         'mapped_nets':[nets[pin] for pin in r['functional_leaves']]} for r in manifest['nets']]}
    put(root,mapname,sinkmap);provenance[mapname]=sha(root/mapname)
    c600={'checkpoint36':cp,'sink_map':mapname,'sources':copy.deepcopy(provenance)}
    put(root,R+'/C600/measure.json',c600)
    expect('R3: shifted checkpoint ordinal accepted',lambda:helper['checkpoint36'](root))
    expect('R4: actual DEF membership accepted',lambda:helper['check_sink_map'](root))
    for label,change in [
        ('final state',lambda m:m.update(checkpoint36=O+'/runs/soc-T051-C600/final/state_out.json')),
        ('different step',lambda m:m.update(checkpoint36=O+'/runs/soc-T051-C600/74-openroad-resizertimingpostgrt/state_out.json')),
        ('old d36',lambda m:m.update(checkpoint36=d36)),
        ('missing config evidence',lambda m:m['sources'].pop(cpdir+'/config.json')),
        ('bad view hash',lambda m:m['sources'].update({cpdir+'/soc_top.odb':'0'*64}))]:
        candidate=copy.deepcopy(c600);change(candidate);put(root,R+'/C600/measure.json',candidate)
        # Ensure wrong-location states exist: rejection must prove provenance.
        bad=candidate['checkpoint36']
        if bad!=cp: put(root,bad,cpstate)
        expect('R3: reject '+label,lambda:helper['checkpoint36'](root),False)
    put(root,R+'/C600/measure.json',c600)
    for label,change in [
        ('wrong metadata',lambda c:c['meta'].update(step='OpenROAD.ResizerTimingPostGRT')),
        ('repair changed',lambda c:c.update(GRT_DESIGN_REPAIR_MAX_WIRE_LENGTH=600))]:
        c=copy.deepcopy(cpcfg);change(c);put(root,cpdir+'/config.json',c)
        m=copy.deepcopy(c600);m['sources'][cpdir+'/config.json']=sha(root/cpdir/'config.json');put(root,R+'/C600/measure.json',m)
        expect('R3: reject '+label,lambda:helper['checkpoint36'](root),False)
    put(root,cpdir+'/config.json',cpcfg);put(root,R+'/C600/measure.json',c600)
    wrong_cts=copy.deepcopy(cts_cfg);wrong_cts['CTS_CLK_MAX_WIRE_LENGTH']=1000;put(root,cts_name,wrong_cts)
    m=copy.deepcopy(c600);m['sources'][cts_name]=sha(root/cts_name);put(root,R+'/C600/measure.json',m)
    expect('R3: reject CTS1000 masquerading as C600',lambda:helper['checkpoint36'](root),False)
    put(root,cts_name,cts_cfg);put(root,R+'/C600/measure.json',c600)
    viewstate=copy.deepcopy(cpstate);viewstate['odb']='/out/final/soc_top.odb'
    put(root,O+'/runs/soc-T051-C600/final/soc_top.odb',{'fixture':True});put(root,cp,viewstate)
    m=copy.deepcopy(c600);m['sources'][cp]=sha(root/cp);put(root,R+'/C600/measure.json',m)
    expect('R3: reject view from final',lambda:helper['checkpoint36'](root),False)
    put(root,cp,cpstate);put(root,R+'/C600/measure.json',c600)
    for label,name,base,change in [
        ('extra repair config key',cpdir+'/config.json',cpcfg,
         lambda c:c.update(CTS_DISABLE_POST_PROCESSING=False)),
        ('extra CTS config key',cts_name,cts_cfg,
         lambda c:c.update(GRT_DESIGN_REPAIR_MAX_WIRE_LENGTH=300))]:
        cfg=copy.deepcopy(base);change(cfg);put(root,name,cfg)
        m=copy.deepcopy(c600);m['sources'][name]=sha(root/name);put(root,R+'/C600/measure.json',m)
        expect('R3: reject '+label,lambda:helper['checkpoint36'](root),False)
        put(root,name,base);put(root,R+'/C600/measure.json',c600)
    duplicate=put(root,O+'/runs/soc-T051-C600/74-openroad-repairdesignpostgrt/config.json',cpcfg)
    expect('R3: reject ambiguous repair output',lambda:helper['checkpoint36'](root),False)
    duplicate.unlink();duplicate.parent.rmdir()
    late_cts=root/O/'runs/soc-T051-C600/74-openroad-cts/config.json'
    late_cts.parent.mkdir();(root/cts_name).rename(late_cts)
    m=copy.deepcopy(c600);m['sources'][str(late_cts.relative_to(root))]=m['sources'].pop(cts_name)
    put(root,R+'/C600/measure.json',m)
    expect('R3: reject repair output before CTS',lambda:helper['checkpoint36'](root),False)
    late_cts.rename(root/cts_name);late_cts.parent.rmdir();put(root,R+'/C600/measure.json',c600)
    alias=root/O/'runs/soc-T051-C600/75-openroad-repairdesignpostgrt'
    alias.symlink_to(root/cpdir,target_is_directory=True)
    m=copy.deepcopy(c600);m['checkpoint36']=str((alias/'state_out.json').relative_to(root))
    for name in ['state_out.json','config.json']:
        m['sources'][str((alias/name).relative_to(root))]=sha(alias/name)
    put(root,R+'/C600/measure.json',m)
    expect('R3: reject symlinked producing step',lambda:helper['checkpoint36'](root),False)
    alias.unlink();put(root,R+'/C600/measure.json',c600)
    for label,change in [
        ('wrong anchor',lambda m:m['roots'][0].update(anchor='wrong_root')),
        ('wrong group',lambda m:m['roots'][0].update(group='clock')),
        ('wrong sink net',lambda m:m['roots'][0]['sinks'].update({next(iter(m['roots'][0]['sinks'])):'wrong_net'})),
        ('missing sink',lambda m:m['roots'][0]['sinks'].pop(next(iter(m['roots'][0]['sinks'])))),
        ('wrong algorithm',lambda m:m['mapping_algorithm'].update(sha256='0'*64)),
        ('UNKNOWN',lambda m:m.update(unknown=1)),
        ('wrong mapped nets',lambda m:m['roots'][0].update(mapped_nets=['wrong_net']))]:
        candidate=copy.deepcopy(sinkmap);change(candidate);put(root,mapname,candidate)
        m=copy.deepcopy(c600);m['sources'][mapname]=sha(root/mapname);put(root,R+'/C600/measure.json',m)
        expect('R4: reject '+label,lambda:helper['check_sink_map'](root),False)
    put(root,mapname,sinkmap);put(root,R+'/C600/measure.json',c600)
    for label,change in [
        ('alternate root list',lambda m:m.update(fallback_roots=['wrong_root'])),
        ('alternate row mapping',lambda m:m['roots'][0].update(fallback_net='wrong_net'))]:
        candidate=copy.deepcopy(sinkmap);change(candidate);put(root,mapname,candidate)
        m=copy.deepcopy(c600);m['sources'][mapname]=sha(root/mapname);put(root,R+'/C600/measure.json',m)
        expect('R4: reject '+label,lambda:helper['check_sink_map'](root),False)
    put(root,mapname,sinkmap);put(root,R+'/C600/measure.json',c600)
    saved_def=defpath.read_text()
    defpath.write_text(saved_def.replace('NETS '+str(len(pins))+' ;','NETS '+str(len(pins)+1)+' ;',1))
    m=copy.deepcopy(c600);m['sources'][str(defpath.relative_to(root))]=sha(defpath)
    put(root,R+'/C600/measure.json',m)
    expect('R4: reject incomplete DEF NETS count',lambda:helper['check_sink_map'](root),False)
    defpath.write_text(saved_def);put(root,R+'/C600/measure.json',c600)
    # Independently specified gate fixtures, eight valid phases and negative cases.
    common={'unknown':0,'coverage_missing':0,'marker_hash_errors':0,'placement_errors':0,'pg_errors':0,
            'topology_errors':0,'equivalence_errors':0,'waypoint_audit_errors':0,'grt_overflow':0,
            'guide_annotation_errors':0,'inherited_metrics_used':0,'parent_errors':0,'flow_id_errors':0,
            'clock_edges':2,'setup_min_ns':4.0,'hold_min_ns':0.020}
    clock={'corners':3,'tt_setup_ns':12.0,'tt_hold_ns':0.150,'ff_hold_ns':0.035,
           'ss_resetn_hold_ns':0.30,'tt_rise_latency_ns':3.197331,'ss_leaf_latency_max_ns':7.0,
           'latency_delta_max_ns':0.50,'skew_delta_max_ns':0.05}
    sample={'corners':9,'new_v':0,'antenna':0,'drt_drc':0,'disconnected':0,'open':0,'root_count':1,
            'segment_coverage_missing':0,'inserted_buffer_count':1,'segment_cap_max_pf':0.12,'segment_cap_limit_ratio_max':0.8,
            'load_diode_slew_ss_max_ns':0.60}
    metrics={
      'B0':dict(zip(['roots','pins','slew','cap','exceptions_slew','long_roots','short_roots',
         'macro_roots','clock_roots','logic_whitelist','delay_preserved','d_to_d_tuples','d_to_d_new',
         'p2_tuples','p2_new','p2_new_pins','historical_clock_pairs','historical_clock_unknown',
         'historical_clock_name_sets_missing','lock_conflicts_audited','undefined_endpoints',
         'input_errors','replay_errors','unknown'],
         [324,620,351,284,208,250,19,51,4,16,3,2664,0,2563,357,99,45,15,0,46,0,0,0,0])),
      'dry':{k:0 for k in ['unknown','api_errors','tcl_errors','context_errors','decoder_errors','pg_errors',
         'reload_errors','swap_reconnect_errors','placement_status_errors','view_sync_errors',
         'guide_annotation_errors','flow_id_errors','standard_steps_missing','tail_forbidden_steps']},
      'BASE':{'unknown':0,'d36_grt_corners':3,'d39_grt_corners':3,'d42_rcx_corners':9,'clock_edges':2,
         'coverage_missing':0,'marker_hash_errors':0,'topology_spef_errors':0,'baseline_mutations':0},
      'C600':{**common,**clock},'QS':{**common,**sample,'stub_um':25.0,'macro_cap_pf':0.010,'macro_limit_pf':0.02756},
      'QU':{**common,**sample,'segment_length_max_um':680.0},
      'QC':{**common,**sample,'ss_leaf_latency_max_ns':7.0,'latency_delta_max_ns':0.50,'skew_delta_max_ns':0.05},
      'G40':{**common,**clock,'model_roots':324,'model_unknown':0,'model_new_v':0,'grt_new_v':0,
         'reproduced_slew':351,'reproduced_cap':284,'model_coverage_missing':0,'group_error_bounds_missing':0,
         'full2_plan_missing':0,'model_timing_clock_errors':0,'reduction_slew':291,'reduction_cap':224,
         'residual_upper_slew':60,'residual_upper_cap':60}}
    metrics['dry'].update(hook_occurrences=1,post_drt_antenna_occurrences=1)
    applies={'B0':[8],'dry':[1,5,8],'BASE':[1,3,8],'C600':[1,3,5,6,8],
             'QS':[1,2,3,4,5,6,8],'QU':[1,2,3,4,5,6,8],'QC':[1,2,3,4,5,6,8],
             'G40':[1,2,3,5,6,7,8,9]}
    evidence=R+'/fixture-report.txt';(root/evidence).write_text('complete fixture report\n')
    seal={R+'/plan.json':sha(root/R/'plan.json'),O+'/insert_t051.py':sha(insertion)}
    put(root,R+'/hashes.json',{'files':seal})
    put(root,R+'/model-324.json',{'fixture':True})
    reg='2026-11-21T00:00:00+00:00';valid_measures={};valid_verdicts={};finishes={}
    for phase in ['B0']+phases:
        sources={evidence:sha(root/evidence)}
        if phase=='C600':sources.update(provenance)
        if phase=='G40':sources[R+'/model-324.json']=sha(root/R/'model-324.json')
        m={'phase':phase,'metrics':metrics[phase],'sources':sources}
        if phase=='C600':m.update(checkpoint36=cp,sink_map=mapname)
        v={'phase':phase,'status':'PASS','unknown':0,'gates':{'H'+str(i):{
            'status':'PASS' if i in applies[phase] else 'CHUA-KIEM','sources':[evidence]} for i in range(1,10)}}
        if phase!='B0':
            parent= D+'/29-openroad-detailedplacement/state_out.json' if phase=='C600' else cp if phase=='G40' else d36
            if phase!='G40': put(root,parent,{'fixture':phase})
            parents={n:h for n,h in provenance.items() if n!=mapname} if phase=='G40' else {parent:sha(root/parent)}
            st={'utc':'2026-11-21T00:00:01+00:00','tag':'dry-T051' if phase=='dry' else 'soc-T051-'+phase,
                'image':helper['IMAGE'],'hashes':seal,'parent_hashes':parents}
            fi={**st,'utc':'2026-11-21T00:00:02+00:00','reason':None,'exit':0,'timed_out':False,
                'oom_killed':False,'kernel_oom':False,'c5_stopped':False,'container_stopped':True,
                'peak_rss_mb':1.0,'elapsed_seconds':1.0}
            m['parent_hashes']=parents
            put(root,R+'/'+phase+'/started.json',st);put(root,R+'/'+phase+'/finished.json',fi)
            finishes[phase]=copy.deepcopy(fi)
        put(root,R+'/'+phase+'/measure.json',m);put(root,R+'/'+phase+'/verdict.json',v)
        valid_measures[phase]=copy.deepcopy(m);valid_verdicts[phase]=copy.deepcopy(v)
    # shared d36 fixtures are rewritten by later phases: refresh their hashes.
    for phase in ['dry','BASE','QS','QU','QC']:
        parents={d36:sha(root/d36)}
        for f in ['started.json','finished.json']:
            path=root/R/phase/f;obj=json.loads(path.read_text());obj['parent_hashes']=parents;put(root,str(path.relative_to(root)),obj)
        valid_measures[phase]['parent_hashes']=parents
        put(root,R+'/'+phase+'/measure.json',valid_measures[phase])
        finishes[phase]=json.loads((root/R/phase/'finished.json').read_text())
    for phase in ['B0']+phases:
        result=subprocess.run(['bash',str(script),'--check-gate',str(root),phase,reg],text=True,capture_output=True)
        assert result.returncode==0,(phase,result.stderr)
        passed.append('gate CLI valid '+phase)
        for value in [None,True,'0',float('nan')]:
            m=copy.deepcopy(valid_measures[phase]);m['metrics']['unknown']=value;put(root,R+'/'+phase+'/measure.json',m)
            expect('gate invalid numeric '+phase+' '+str(value),lambda p=phase:helper['gate'](root,p,reg),False)
        m=copy.deepcopy(valid_measures[phase]);m['metrics'].pop('unknown');put(root,R+'/'+phase+'/measure.json',m)
        expect('gate missing metric '+phase,lambda p=phase:helper['gate'](root,p,reg),False)
        put(root,R+'/'+phase+'/measure.json',valid_measures[phase])
        v=copy.deepcopy(valid_verdicts[phase]);v['unknown']=1;put(root,R+'/'+phase+'/verdict.json',v)
        expect('gate UNKNOWN '+phase,lambda p=phase:helper['gate'](root,p,reg),False)
        (root/R/phase/'verdict.json').unlink()
        expect('gate missing verdict '+phase,lambda p=phase:helper['gate'](root,p,reg),False)
        put(root,R+'/'+phase+'/verdict.json',valid_verdicts[phase])
    limits=[('QS','inserted_buffer_count',2),('QS','stub_um',25.01),('QS','macro_cap_pf',0.01001),('QS','segment_cap_max_pf',0.12001),
            ('QS','segment_cap_limit_ratio_max',0.80001),('QS','load_diode_slew_ss_max_ns',0.60001),
            ('QU','segment_length_max_um',680.01),('QC','ss_leaf_latency_max_ns',7.01),
            ('C600','tt_setup_ns',11.99),('C600','ff_hold_ns',0.03499),
            ('C600','ss_resetn_hold_ns',0.2999),('C600','latency_delta_max_ns',0.5001),
            ('C600','skew_delta_max_ns',0.05001),('G40','residual_upper_slew',61),
            ('G40','residual_upper_cap',61),('G40','model_unknown',1),('QU','new_v',1)]
    for phase,key,value in limits:
        m=copy.deepcopy(valid_measures[phase]);m['metrics'][key]=value;put(root,R+'/'+phase+'/measure.json',m)
        expect('gate threshold '+phase+' '+key,lambda p=phase:helper['gate'](root,p,reg),False)
        put(root,R+'/'+phase+'/measure.json',valid_measures[phase])
    for key,value in [('exit',1),('timed_out',True),('oom_killed',True),('kernel_oom',None),
                      ('peak_rss_mb',None),('container_stopped',False),('c5_stopped',True)]:
        fi=copy.deepcopy(finishes['QS']);fi[key]=value;put(root,R+'/QS/finished.json',fi)
        expect('gate lifecycle '+key,lambda:helper['gate'](root,'QS',reg),False)
    put(root,R+'/QS/finished.json',finishes['QS'])
    # N1: every mandatory OOM/exit/RSS field remains unknown when absent,
    # null or invalid. A missing/unreadable lifecycle file also blocks the gate.
    for key,bad_type in [('exit',False),('oom_killed',0),('kernel_oom',0),('peak_rss_mb',False)]:
        for label,value in [('missing',None),('null',None),('string','0'),('wrong type',bad_type)]:
            fi=copy.deepcopy(finishes['QS'])
            if label=='missing': fi.pop(key)
            else: fi[key]=value
            put(root,R+'/QS/finished.json',fi)
            expect('N1: lifecycle '+key+' '+label,lambda:helper['gate'](root,'QS',reg),False)
    finishpath=root/R/'QS/finished.json'
    finishpath.unlink()
    expect('N1: missing finished evidence',lambda:helper['gate'](root,'QS',reg),False)
    finishpath.write_text('{unreadable JSON')
    expect('N1: malformed finished evidence',lambda:helper['gate'](root,'QS',reg),False)
    put(root,R+'/QS/finished.json',finishes['QS'])
    original_read=Path.read_text
    def unreadable_finish(p,*args,**kwargs):
        if p==finishpath: raise PermissionError('fixture lifecycle unreadable')
        return original_read(p,*args,**kwargs)
    with patch.object(Path,'read_text',unreadable_finish):
        expect('N1: unreadable finished evidence',lambda:helper['gate'](root,'QS',reg),False)

    # N2: use CLI stderr/exit, not just rejection, to prove every independent
    # numeric failure survives earlier missing data, wrong types or tool errors.
    for label,change in [
        ('missing metric',lambda m,v,f:m['metrics'].pop('unknown')),
        ('null metric',lambda m,v,f:m['metrics'].update(unknown=None)),
        ('bool metric',lambda m,v,f:m['metrics'].update(unknown=False)),
        ('string metric',lambda m,v,f:m['metrics'].update(unknown='0')),
        ('list metric',lambda m,v,f:m['metrics'].update(unknown=[])),
        ('object metric',lambda m,v,f:m['metrics'].update(unknown={})),
        ('verdict tool error',lambda m,v,f:v.update(status='CANNOT-VERIFY')),
        ('verdict FAIL',lambda m,v,f:v.update(status='FAIL')),
        ('verdict null unknown',lambda m,v,f:v.update(unknown=None)),
        ('missing H1',lambda m,v,f:v['gates'].pop('H1')),
        ('null H1',lambda m,v,f:v['gates'].update(H1=None)),
        ('H1 status missing and H3 failed',lambda m,v,f:(v['gates']['H1'].pop('status'),v['gates']['H3'].update(status='FAIL'))),
        ('missing H1 sources',lambda m,v,f:v['gates']['H1'].pop('sources')),
        ('null measure sources',lambda m,v,f:m.update(sources=None)),
        ('all lifecycle evidence missing',lambda m,v,f:(m['metrics'].update(unknown=None),
             f.pop('exit'),f.update(oom_killed=None,kernel_oom=None,peak_rss_mb=None))),
        ('numeric failures only',lambda m,v,f:None)]:
        m=copy.deepcopy(valid_measures['QS']);v=copy.deepcopy(valid_verdicts['QS']);fi=copy.deepcopy(finishes['QS'])
        m['metrics'].update(stub_um=30.0,macro_cap_pf=0.02,setup_min_ns=3.0)
        change(m,v,fi)
        put(root,R+'/QS/measure.json',m);put(root,R+'/QS/verdict.json',v);put(root,R+'/QS/finished.json',fi)
        result=subprocess.run(['bash',str(script),'--check-gate',str(root),'QS',reg],text=True,capture_output=True,timeout=30)
        assert result.returncode==(2 if label in ['numeric failures only','verdict FAIL'] else 3),(label,result)
        for detail in ['stub_um=30.0 le 25.0','macro_cap_pf=0.02 le 0.01','setup_min_ns=3.0 ge 4.0']:
            assert 'measured threshold failed: '+detail in result.stderr,(label,detail,result.stderr)
        if label=='H1 status missing and H3 failed':
            assert 'H1.status:' in result.stderr and 'H3.status:' in result.stderr,result.stderr
        if label=='all lifecycle evidence missing':
            for key in ['exit','oom_killed','kernel_oom','peak_rss_mb']:
                assert 'CANNOT-VERIFY: finished.'+key+':' in result.stderr,result.stderr
        passed.append('N2: full diagnostics '+label)
    for phase,bad in [
        ('B0',{'roots':325,'pins':621}),('dry',{'api_errors':1,'tcl_errors':2}),
        ('BASE',{'d36_grt_corners':2,'d42_rcx_corners':8}),
        ('C600',{'tt_setup_ns':11.0,'ff_hold_ns':0.03}),
        ('QS',{'stub_um':30.0,'macro_cap_pf':0.02}),('QU',{'segment_length_max_um':681.0,'new_v':1}),
        ('QC',{'skew_delta_max_ns':0.06,'new_v':1}),('G40',{'residual_upper_slew':61,'residual_upper_cap':62})]:
        m=copy.deepcopy(valid_measures[phase]);m['metrics'].update(unknown=None,**bad)
        put(root,R+'/'+phase+'/measure.json',m)
        put(root,R+'/QS/verdict.json',valid_verdicts['QS']);put(root,R+'/QS/finished.json',finishes['QS'])
        result=subprocess.run(['bash',str(script),'--check-gate',str(root),phase,reg],text=True,capture_output=True,timeout=30)
        assert result.returncode==3,(phase,result)
        assert 'CANNOT-VERIFY: metrics.unknown' in result.stderr,result.stderr
        for key,value in bad.items():
            assert 'measured threshold failed: '+key+'='+str(value) in result.stderr,(phase,key,result.stderr)
        passed.append('N2: every phase keeps numeric failures '+phase)
        put(root,R+'/'+phase+'/measure.json',valid_measures[phase])
    for filename in ['verdict.json','finished.json']:
        path=root/R/'QS'/filename;original=path.read_text()
        for label,contents in [('missing',None),('null','null'),('malformed','{bad JSON')]:
            m=copy.deepcopy(valid_measures['QS']);m['metrics'].update(stub_um=30.0,macro_cap_pf=0.02)
            put(root,R+'/QS/measure.json',m)
            if contents is None: path.unlink()
            else: path.write_text(contents)
            result=subprocess.run(['bash',str(script),'--check-gate',str(root),'QS',reg],text=True,capture_output=True,timeout=30)
            assert result.returncode==3 and 'stub_um=30.0 le 25.0' in result.stderr and 'macro_cap_pf=0.02 le 0.01' in result.stderr,(label,result)
            passed.append('N2: '+label+' '+filename+' keeps numeric failures')
            path.write_text(original)
        put(root,R+'/QS/measure.json',valid_measures['QS'])
    v=copy.deepcopy(valid_verdicts['C600']);v['gates']['H4']['status']='PASS';put(root,R+'/C600/verdict.json',v)
    expect('gate C600 cannot claim H4',lambda:helper['gate'](root,'C600',reg),False)
    put(root,R+'/C600/verdict.json',valid_verdicts['C600'])
    sealpath=root/R/'plan.json';old=sealpath.read_text();sealpath.write_text(old+' ')
    expect('gate registered hash mismatch',lambda:helper['gate'](root,'QS',reg),False);sealpath.write_text(old)


    def action(command,phase):
        buffer=io.StringIO()
        with patch.object(sys,'argv',['test',command,str(root),phase]),contextlib.redirect_stdout(buffer):
            helper['main']()
        return buffer.getvalue()
    parents=json.loads(action('parents','G40'))
    assert parents[cp]==sha(root/cp) and parents[cpdir+'/config.json']==sha(root/cpdir/'config.json')
    passed.append('R3: parent builder includes producing-step proof')
    for name in ['parents.json','command.json','docker-command.json','container-inspect.json',
                 'container.log','memory.jsonl','kernel-oom-before.txt','kernel-oom-after.txt']:
        put(root,R+'/C600/'+name,{'fixture':True})
    action('phase-seal','C600')
    sealed=json.loads((root/R/'C600/runner-seal.json').read_text())
    assert sealed[cp]==sha(root/cp) and sealed[mapname]==sha(root/mapname)
    passed.append('R3: phase seal covers checkpoint and sink-map')
    bad=copy.deepcopy(valid_measures['C600']);bad['checkpoint36']=O+'/runs/soc-T051-C600/final/state_out.json'
    put(root,bad['checkpoint36'],cpstate);put(root,R+'/C600/measure.json',bad)
    for label,fn in [
        ('C600 gate',lambda:helper['gate'](root,'C600',reg)),
        ('G40 gate',lambda:helper['gate'](root,'G40',reg)),
        ('G40 parent builder',lambda:action('parents','G40')),
        ('C600 phase seal',lambda:action('phase-seal','C600'))]:
        expect('R3: final-state substitution blocked at '+label,fn,False)
    put(root,R+'/C600/measure.json',valid_measures['C600'])
    v=copy.deepcopy(valid_verdicts['C600']);v['status']='FAIL';put(root,R+'/C600/verdict.json',v)
    expect('R3: G40 cannot take failed C600 parent',lambda:action('parents','G40'),False)
    put(root,R+'/C600/verdict.json',valid_verdicts['C600'])
    badmap=copy.deepcopy(sinkmap);badmap['roots'][0]['sinks'][next(iter(badmap['roots'][0]['sinks']))]='wrong_net'
    put(root,mapname,badmap)
    bad=copy.deepcopy(valid_measures['C600']);bad['sources'][mapname]=sha(root/mapname)
    put(root,R+'/C600/measure.json',bad)
    for label,fn in [('parent builder',lambda:action('parents','G40')),
                     ('phase seal',lambda:action('phase-seal','C600')),
                     ('G40 gate',lambda:helper['gate'](root,'G40',reg))]:
        expect('R4: wrong real sink-map blocked at '+label,fn,False)
    put(root,mapname,sinkmap);put(root,R+'/C600/measure.json',valid_measures['C600'])
    for label,mutate in [
        ('valid',lambda q:None),('missing number',lambda q:q['accounts']['codexA'].update(weekly_remaining_pct=None)),
        ('below floor',lambda q:q['accounts']['codexB'].update(weekly_remaining_pct=19)),
        ('stale',lambda q:q.update(utc='2026-01-01T00:00:00+00:00')),
        ('unofficial',lambda q:q.update(source='guess')),
        ('bool',lambda q:q['accounts']['codexA'].update(weekly_remaining_pct=True)),
        ('missing account',lambda q:q['accounts'].pop('codexB')),
        ('out of range',lambda q:q['accounts']['codexA'].update(weekly_remaining_pct=101))]:
        q={'utc':dt.datetime.now(dt.timezone.utc).isoformat(),'source':'codex-official',
           'accounts':{'codexA':{'weekly_remaining_pct':20},'codexB':{'weekly_remaining_pct':20}}}
        mutate(q);path=put(root,R+'/quota.json',q)
        with contextlib.redirect_stdout(io.StringIO()):result=helper['quota'](str(path),20)
        assert result is (label=='valid'),label
        passed.append('quota: '+label)

# Execute the entire production supervisor block. All subprocess calls, clock,
# signals and flock are replaced in RAM; real paths are confined to temp output.
def supervisor_case(label,deadline=100,ps_delays=(),snapshot_delay=0,create_delay=0,
                    stats_delay=0,inspect_delay=0,rss_delay=0,c5=False,honor_timeout=False,
                    mono_deadline=None,elapsed=0,wall_shift=0,lock_delay=0,
                    reservation_delay=0,started_write_delay=0,snapshot_mode='ok',
                    after_snapshot_mode='ok',before_write_error=False,before_read_error=False,
                    before_mismatch=False,group='R2:'):
    with tempfile.TemporaryDirectory(prefix='t051-supervisor-') as tmp:
        root=Path(tmp);out=root/'evidence';out.mkdir();runs=root/'SoC/openlane/soc/runs';runs.mkdir(parents=True)
        put(root,'evidence/command.json',['python3','fixture.py']);put(root,'evidence/parents.json',{'state':'fixture'})
        put(root,'SoC/reports/m6-l2/soc-T051/hashes.json',{'files':{'fixture':'hash'}})
        mono_deadline=deadline if mono_deadline is None else mono_deadline
        clock={'now':float(elapsed)};events=[];status={'created':False,'running':False,'ps':0,'polls':0,'rss':False,'snapshots':0}
        class TestPath:
            def __new__(cls,value):
                if str(value)=='/proc/meminfo':
                    low=c5 and status['running']
                    return types.SimpleNamespace(read_text=lambda:'MemAvailable: '+('1' if low else '16777216')+
                        ' kB\nSwapTotal: 16777216 kB\nSwapFree: '+('0' if low else '16777216')+' kB\n')
                return Path(value)
            @classmethod
            def home(cls): return root
        def advance(delay,timeout):
            if honor_timeout and delay>timeout:
                clock['now']+=timeout;raise subprocess.TimeoutExpired('mock',timeout)
            clock['now']+=delay
        def output(argv,**kwargs):
            assert len(events)<100,('supervisor loop did not terminate',events)
            events.append((clock['now'],argv,kwargs['timeout']))
            if argv[0]=='dmesg':
                status['snapshots']+=1
                advance(snapshot_delay if status['snapshots']==1 else 0,kwargs['timeout'])
                mode=snapshot_mode if status['snapshots']==1 else after_snapshot_mode
                if mode=='error': raise subprocess.CalledProcessError(1,argv)
                if mode=='timeout': raise subprocess.TimeoutExpired(argv,kwargs['timeout'])
                return {'ok':'kernel fixture\n','null':None,'empty':'','whitespace':'\n','bool':False}[mode]
            assert argv[0]=='docker',argv
            op=argv[1]
            if op=='ps':
                if '--filter' not in argv or any('label=' in x for x in argv):
                    index=status['ps'];status['ps']+=1
                    advance(ps_delays[index] if index<len(ps_delays) else 0,kwargs['timeout']);return ''
                return 'cid' if status['created'] else ''
            if op=='create':
                status['created']=True;advance(create_delay,kwargs['timeout']);return 'cid'
            if op=='start':status['running']=True;return 'cid'
            if op in ['stop','kill']:status['running']=False;return 'cid'
            if op=='inspect':
                status['polls']+=1;advance(inspect_delay if status['polls']==1 else 0,kwargs['timeout'])
                return json.dumps([{'State':{'Running':status['running'],'ExitCode':0,'OOMKilled':False}}])
            if op=='stats':advance(stats_delay,kwargs['timeout']);return json.dumps({'MemUsage':'1MiB / 8GiB'})
            if op=='exec':
                advance(rss_delay,kwargs['timeout']);status['rss']=True;status['running']=False;return '1.0'
            raise AssertionError(argv)
        fake_sub=types.SimpleNamespace(check_output=output,TimeoutExpired=subprocess.TimeoutExpired,
                    DEVNULL=subprocess.DEVNULL,STDOUT=subprocess.STDOUT,run=lambda *a,**k:None)
        imports={'time':types.SimpleNamespace(time=lambda:clock['now']+wall_shift,monotonic=lambda:clock['now'],
                    sleep=lambda value:clock.__setitem__('now',clock['now']+value)),
                 'subprocess':fake_sub,'pathlib':types.SimpleNamespace(Path=TestPath),
                 'fcntl':types.SimpleNamespace(flock=lambda *a:clock.__setitem__('now',clock['now']+lock_delay),LOCK_EX=1,LOCK_NB=2),
                 'signal':types.SimpleNamespace(SIGTERM=1,SIGINT=2,SIGHUP=3,signal=lambda *a:None),
                 'sys':types.SimpleNamespace(argv=['supervisor',str(root),str(out),'soc-T051-QS',str(deadline),
                     str(mono_deadline),'image',str(root/'lock')])}
        def importing(name,*args,**kwargs):return imports[name] if name in imports else builtins.__import__(name,*args,**kwargs)
        env={'__builtins__':{**vars(builtins),'__import__':importing}}
        original_mkdir=Path.mkdir;original_write=Path.write_text;original_read=Path.read_text
        def mkdir(p,*args,**kwargs):
            if p==runs/'soc-T051-QS':
                assert clock['now']<mono_deadline and clock['now']+wall_shift<deadline,(label,'late tag reservation')
                status['snapshot_saved_before_reservation']=(out/'kernel-oom-before.txt').is_file()
                original_mkdir(p,*args,**kwargs);clock['now']+=reservation_delay
            else: original_mkdir(p,*args,**kwargs)
        def write(p,*args,**kwargs):
            if before_write_error and p==out/'kernel-oom-before.txt': raise PermissionError('fixture kernel snapshot unwritable')
            if before_mismatch and p==out/'kernel-oom-before.txt': return original_write(p,'incomplete snapshot\n')
            result=original_write(p,*args,**kwargs)
            if p==out/'started.json.tmp': clock['now']+=started_write_delay
            return result
        def read_snapshot(p,*args,**kwargs):
            if before_read_error and p==out/'kernel-oom-before.txt': raise PermissionError('fixture kernel snapshot unreadable')
            return original_read(p,*args,**kwargs)
        try:
            with patch.object(Path,'mkdir',mkdir),patch.object(Path,'write_text',write),patch.object(Path,'read_text',read_snapshot):
                exec(compile(supervisor,'production-supervisor','exec'),env)
        except BaseException as exc:
            assert type(exc).__name__ in ['BudgetExpired','SystemExit','TimeoutExpired','PermissionError'],(label,exc)
        for t,argv,cap in events:
            if argv[0]=='docker' and argv[1] in ['create','start']:
                assert t<mono_deadline and t+wall_shift<deadline,(label,'late mutation',t,argv)
                assert 0<cap<=min(30,deadline-t-wall_shift,mono_deadline-t),(label,'unbounded mutation',cap)
        ops=[argv[1] for _,argv,_ in events if argv[0]=='docker']
        result={'ops':ops,'tag':(runs/'soc-T051-QS').exists(),'started':(out/'started.json').exists(),
                'finished':json.loads((out/'finished.json').read_text()) if (out/'finished.json').exists() else None,
                'snapshot_saved_before_reservation':status.get('snapshot_saved_before_reservation',False)}
        passed.append(group+' '+label)
        return result
for mode in ['error','timeout','null','empty','whitespace','bool']:
    r=supervisor_case('kernel snapshot before '+mode,deadline=60,snapshot_mode=mode,group='N1:')
    assert not r['tag'] and not r['started'] and r['finished'] is None and 'create' not in r['ops'] and 'start' not in r['ops'],(mode,r)
r=supervisor_case('kernel snapshot cannot be saved',before_write_error=True,group='N1:')
assert not r['tag'] and not r['started'] and r['finished'] is None and 'create' not in r['ops'] and 'start' not in r['ops'],r
for label,options in [('cannot be read back',dict(before_read_error=True)),('readback differs',dict(before_mismatch=True))]:
    r=supervisor_case('kernel snapshot '+label,group='N1:',**options)
    assert not r['tag'] and not r['started'] and r['finished'] is None and 'create' not in r['ops'] and 'start' not in r['ops'],r
r=supervisor_case('complete kernel OOM and lifecycle evidence',deadline=60,group='N1:')
assert r['snapshot_saved_before_reservation'] and r['finished']['kernel_oom'] is False and r['finished']['oom_killed'] is False and r['finished']['exit']==0 and r['finished']['peak_rss_mb']>0,r
for mode in ['error','null']:
    r=supervisor_case('kernel snapshot after '+mode,after_snapshot_mode=mode,group='N1:')
    assert r['finished']['kernel_oom'] is None,r
for label,options in [
    ('codexA reproduction: deadline1, each ps2',dict(deadline=1,ps_delays=[2,2])),
    ('second preflight expires',dict(deadline=1,ps_delays=[0.6,0.6])),
    ('exact deadline boundary',dict(deadline=1,ps_delays=[0.5,0.5])),
    ('kernel snapshot expires',dict(deadline=1,snapshot_delay=2)),
    ('subprocess honors timeout',dict(deadline=1,ps_delays=[2,2],honor_timeout=True)),
    ('already expired',dict(deadline=0))]:
    result=supervisor_case(label,**options)
    assert not result['tag'] and not result['started'] and 'create' not in result['ops'] and 'start' not in result['ops'],(label,result)
r=supervisor_case('create exceeds remaining budget',deadline=1,create_delay=2)
assert 'create' in r['ops'] and 'start' not in r['ops'] and r['finished']['timed_out'] and r['finished']['container_stopped']
for label,options,forbidden in [
    ('deadline before stats',dict(deadline=1,inspect_delay=2),'stats'),
    ('C5 before stats',dict(c5=True),'stats'),
    ('deadline during stats',dict(deadline=1,stats_delay=2),'exec'),
    ('deadline during RSS',dict(deadline=1,rss_delay=2),None)]:
    r=supervisor_case(label,**options)
    assert 'stop' in r['ops'] and r['finished']['container_stopped'],(label,r)
    if forbidden:assert forbidden not in r['ops'],(label,r)
r=supervisor_case('normal launch and stopped lifecycle')
assert 'create' in r['ops'] and 'start' in r['ops'] and r['finished']['container_stopped'] and not r['finished']['timed_out']
for label,options in [
    ('wall rollback before supervisor cannot renew B0 budget',dict(deadline=100,mono_deadline=100,elapsed=100,wall_shift=-1000)),
    ('wall rollback during preflight cannot extend budget',dict(deadline=100,mono_deadline=1,wall_shift=-1000,ps_delays=[2])),
    ('timeouts use B0 monotonic budget after rollback',dict(deadline=100,mono_deadline=1,wall_shift=-1000,ps_delays=[2],honor_timeout=True)),
    ('lock acquisition crosses deadline',dict(deadline=1,lock_delay=2))]:
    r=supervisor_case(label,**options)
    assert not r['tag'] and not r['started'] and 'create' not in r['ops'] and 'start' not in r['ops'],(label,r)
for label,options in [
    ('reservation finishes after deadline',dict(deadline=1,reservation_delay=2)),
    ('started temp write finishes after deadline',dict(deadline=1,started_write_delay=2))]:
    r=supervisor_case(label,**options)
    assert r['tag'] and not r['started'] and 'create' not in r['ops'] and 'start' not in r['ops'],(label,r)
    assert r['finished']['timed_out'],(label,r)
r=supervisor_case('40 minute tag budget before monitoring',deadline=9000,inspect_delay=2401)
assert r['finished']['timed_out'] and r['finished']['container_stopped'] and 'stats' not in r['ops']
# Verify Bash carries both original deadlines across launch and dispatch. Every
# service-facing shell function is replaced; these tests only write temp JSON.
definitions,dispatch=source.rsplit('\ncase ${1:-} in\n',1)
with tempfile.TemporaryDirectory(prefix='t051-bash-budget-') as tmp:
    root=Path(tmp)
    wall=str(helper['time'].time()+9000);mono=str(helper['time'].monotonic()+9000)
    shell=definitions+'\nREPO='+shlex.quote(str(root))+'\nLOG="$REPO/log"\n'
    expired=shell+'\nDEADLINE='+wall+'\nMONO_DEADLINE='+str(helper['time'].monotonic()-1)+'\nremaining\n'
    result=subprocess.run(['bash','-s'],input=expired,text=True,capture_output=True,timeout=30,cwd=root)
    assert result.returncode==0 and int(result.stdout)<0,result
    passed.append('R2: Bash remaining uses expired B0 monotonic deadline')
    put(root,R+'/QS/finished.json',{'fixture':True})
    mocks='''
unused() { :; }
idle() { :; }
ram_ok() { :; }
frozen_ok() { :; }
evidence_ok() { :; }
py() { printf '{}\\n'; }
setsid() { printf '%s\\n' "$@" >"$REPO/forwarded.txt"; }
'''
    launch=shell+mocks+'\nDEADLINE='+wall+'\nMONO_DEADLINE='+mono+'\nlaunch_tag QS\n'
    result=subprocess.run(['bash','-s'],input=launch,text=True,capture_output=True,timeout=30,cwd=root)
    assert result.returncode==0,result.stderr
    argv=(root/'forwarded.txt').read_text().splitlines();i=argv.index('--supervise')
    assert argv[i+1:i+4]==['QS',wall,mono],argv
    passed.append('R2: Bash launch forwards both unchanged B0 deadlines')
    mocks='''
py() { :; }
git() { printf '2026-11-21T00:00:00+00:00\\n'; }
supervise() { printf '%s\\n' "$@" "$REG_COMMIT" "$REG_SHA" >"$REPO/dispatched.txt"; }
'''
    result=subprocess.run(['bash','-s','--','--supervise','QS',wall,mono,'fixture-commit','fixture-hash'],
        input=shell+mocks+'\ncase ${1:-} in\n'+dispatch,text=True,capture_output=True,timeout=30,cwd=root)
    assert result.returncode==0,result.stderr
    assert (root/'dispatched.txt').read_text().splitlines()==['QS',wall,mono,'fixture-commit','fixture-hash']
    passed.append('R2: Bash supervisor dispatch preserves deadline and registration arguments')
# Exercise the actual startup path with real temporary Git repositories. Only
# service-facing calls are mocked; prep-check reads real HEAD/index/worktree blobs.
def startup_case(label,skip='1',mutation=None,extra=None,fresh=False,fail='',mutate_preflight=False):
    with tempfile.TemporaryDirectory(prefix='t051-prep-startup-') as tmp:
        base=Path(tmp);root=base/'repo';root.mkdir()
        names=helper['CODE']+[R+'/'+s for s in ['prediction.md','gates.json','plan.json']]
        def git(*args):
            return subprocess.run(['git',*args],cwd=root,check=True,capture_output=True,text=True,timeout=30)
        git('init','-q','-b','claude/keen-ptolemy-87e1d3')
        (root/'seed').write_text('fixture\n')
        if not fresh:
            for name in names:
                p=root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text('PREP fixture\n')
        if extra:
            p=root/extra;p.parent.mkdir(parents=True,exist_ok=True);p.write_text('prior evidence\n')
        git('add','--all')
        git('-c','user.name=T051 fixture','-c','user.email=t051@example.invalid',
            '-c','core.hooksPath=/dev/null','commit','-qm','PREP fixture')
        if mutation:
            kind,name=mutation;p=root/name
            if kind=='missing':p.unlink()
            elif kind=='dirty':p.write_text('uncommitted PREP\n')
            elif kind=='staged':p.write_text('staged PREP\n');git('add','--',name)
            elif kind=='index-only':
                p.write_text('staged PREP\n');git('add','--',name);p.write_text('PREP fixture\n')
            elif kind=='untracked':git('rm','--cached','--',name)
            elif kind=='not-at-head':
                git('rm','--cached','--',name)
                git('-c','user.name=T051 fixture','-c','user.email=t051@example.invalid',
                    '-c','core.hooksPath=/dev/null','commit','-qm','omit PREP file')
                git('add','--',name)
            elif kind=='empty':p.write_text('')
            elif kind=='mode':p.chmod(0o755)
            elif kind=='symlink':p.unlink();p.symlink_to(root/'seed')
            elif kind=='hidden-dirty':
                git('update-index','--assume-unchanged','--',name);p.write_text('hidden change\n')
            elif kind=='outside':p.write_text('untracked outside PREP\n')
            else:raise AssertionError(kind)
        shell=('unset T051_SKIP_PREP\n' if skip is None else 'T051_SKIP_PREP='+shlex.quote(skip)+'\n')
        shell+=definitions.replace('py() {','real_py() {',1)
        shell+='\nREPO='+shlex.quote(str(root))+'\nLOG='+shlex.quote(str(base/'runner.log'))
        shell+='\nTRACE='+shlex.quote(str(base/'trace'))+'\nLOCKDIR='+shlex.quote(str(base/'lock'))
        shell+='\nFAIL_AT='+shlex.quote(fail)+'\nMUTATE_PREFLIGHT='+str(int(mutate_preflight))+'\n'
        shell+='''
idle_count=0 ram_count=0 quota_count=0
trace() { printf '%s\\n' "$*" >>"$TRACE"; [[ $* != "$FAIL_AT" ]]; }
command() { return 0; }
git() {
  case $1 in
    fetch|merge) trace "git:$1";;
    *) builtin command git "$@";;
  esac
}
timeout() { trace "timeout:$1:$2"; }
idle() { idle_count=$((idle_count+1)); trace "idle:$idle_count"; }
ram_ok() { ram_count=$((ram_count+1)); trace "ram:$ram_count"; }
quota_ok() { quota_count=$((quota_count+1)); trace "quota:$quota_count"; }
unused() { trace "unused:$1"; }
no_later_tags() { trace "no_later_tags:$1"; }
py() {
  trace "py:$1" || return 1
  case $1 in
    prep-check) real_py "$@";;
    preflight)
      if ((MUTATE_PREFLIGHT)); then printf 'changed\\n' >>"$REPO/SoC/openlane/soc/flow_t051.py"; fi;;
    scope) :;;
    *) exit 91;;
  esac
}
agent() {
  trace "agent:$3"
  case $3 in
    B0)
      python3 - "$DEADLINE" "$MONO_DEADLINE" <<'CLOCK'
import sys,time
assert 8990 < float(sys.argv[1])-time.time() <= 9000
assert 8990 < float(sys.argv[2])-time.monotonic() <= 9000
CLOCK
      exit 77;;
    REPORT) exit 78;;
    PREP) :;;
    *) exit 92;;
  esac
}
main
'''
        result=subprocess.run(['bash','-s'],input=shell,text=True,capture_output=True,timeout=30,cwd=root)
        log=(base/'runner.log').read_text() if (base/'runner.log').exists() else ''
        events=(base/'trace').read_text().splitlines() if (base/'trace').exists() else []
        passed.append('skip-prep: '+label)
        return result,log,events

for name in helper['CODE']+[R+'/'+s for s in ['prediction.md','gates.json','plan.json']]:
    for kind,diagnostic in [('missing','missing/empty source: '),('dirty','PREP worktree differs from HEAD: ')]:
        result,log,events=startup_case(kind+' '+name,mutation=(kind,name))
        assert result.returncode==1 and 'STOP:' in log and diagnostic+name in log,(result,log)
        assert not any(e.startswith('agent:') for e in events),events
for kind in ['staged','index-only','untracked','not-at-head','empty','mode','symlink','hidden-dirty']:
    result,log,events=startup_case(kind,mutation=(kind,O+'/flow_t051.py'))
    assert result.returncode==1 and 'STOP:' in log and O+'/flow_t051.py' in log,(kind,result,log)
    assert not any(e.startswith('agent:') for e in events),events
for extra in [R+'/BAOCAO',R+'/BAOCAO.md',R+'/RASOAT',R+'/RASOAT.md',R+'/B0/measure.json',
              'AI/T051-BAOCAO.md','AI/T051-RASOAT.md']:
    result,log,events=startup_case('reject prior '+extra,extra=extra)
    assert result.returncode==1 and 'STOP:' in log,(extra,result,log)
    assert not any(e.startswith('agent:') for e in events),events
result,log,events=startup_case('clean PREP skips agent and preserves ordered gates/deadlines')
assert result.returncode==77 and 'agent:PREP' not in events and 'py:scope' not in events,(result,log,events)
assert events==['py:prep-check','git:fetch','git:merge']+['unused:'+p for p in phases]+[
    'idle:1','timeout:30s:docker','timeout:10s:dmesg','ram:1','quota:1','py:preflight','py:prep-check',
    'no_later_tags:B0','idle:2','ram:2','quota:2','agent:B0'],events
for fail in ['unused:QS','idle:1','ram:1','quota:1','py:preflight','no_later_tags:B0','idle:2','ram:2','quota:2']:
    result,log,events=startup_case('gate still blocks '+fail,fail=fail)
    assert result.returncode in [1,78] and 'agent:B0' not in events,(fail,result,log,events)
    if fail in ['unused:QS','idle:1','ram:1','quota:1','py:preflight']:
        assert 'PREP agent skipped' not in log,(fail,log)
    assert 'STOP:' in log or 'quota before B0' in log,(fail,log)
result,log,events=startup_case('untracked outside PREP still blocks',mutation=('outside','outside'))
assert result.returncode==1 and 'tree/index is dirty' in log,(result,log)
result,log,events=startup_case('recheck after preflight catches changed PREP',mutate_preflight=True)
assert result.returncode==1 and 'PREP files/evidence changed before PREP skip' in log,(result,log)
assert 'agent:B0' not in events and 'PREP agent skipped' not in log,events
for skip in [None,'0','2']:
    result,log,events=startup_case('legacy flag '+str(skip)+' rejects existing REP',skip=skip)
    assert result.returncode==1 and 'T051 evidence already exists; never reuse' in log,(result,log)
    assert 'py:prep-check' not in events and 'agent:PREP' not in events,events
    result,log,events=startup_case('legacy flag '+str(skip)+' executes PREP on fresh tree',skip=skip,fresh=True)
    assert result.returncode==77,(result,log,events)
    assert events==['git:fetch','git:merge']+['unused:'+p for p in phases]+[
        'idle:1','timeout:30s:docker','timeout:10s:dmesg','ram:1','quota:1','py:preflight',
        'agent:PREP','py:scope','no_later_tags:B0','quota:2','agent:B0'],events
print('PASS:',len(passed),'fixture/mock cases; no Docker/EDA executable called')
print('Groups:',json.dumps({group:sum(label.startswith(group) for label in passed) for group in ['plan:','R1:','R2:','R3:','R4:','N1:','N2:','gate','quota:','skip-prep:']},sort_keys=True))
PY
}

launch_tag() {
  local phase=$1 supervisor_pid cap
  unused "$phase" && idle || return 1
  ram_ok >>"$LOG" || return 1
  frozen_ok && evidence_ok || return 1
  mkdir -p "$REP/$phase"
  py command "$REPO" "$phase" >"$REP/$phase/command.json" || return 1
  py parents "$REPO" "$phase" >"$REP/$phase/parents.json" || return 1
  # Check the seal again after the adapter, before creating started/tag.
  frozen_ok && evidence_ok || return 1
  (( $(remaining)>0 )) || return 1
  setsid --wait nohup bash "$REPO/AI/run_t051_sangloc_all.sh" --supervise "$phase" "$DEADLINE" "$MONO_DEADLINE" "$REG_COMMIT" "$REG_SHA" \
    </dev/null >>"$LOG" 2>&1 &
  supervisor_pid=$!
  say "supervisor phase=$phase pid=$supervisor_pid"
  cap=$(( $(date +%s)+2460 ))
  while kill -0 "$supervisor_pid" 2>/dev/null; do
    if (( $(date +%s)>cap )); then
      say "supervisor still alive; no later work; independent supervisor retains shared lock"
      return 1
    fi
    sleep 2
  done
  wait "$supervisor_pid" || return 1
  [[ -s $REP/$phase/finished.json ]] && idle
}

main() {
  local cmd p status=PASS reason='' cap verdict rc
  case "$WORKER" in codexA) REVIEWER=codexB;; codexB) REVIEWER=codexA;; *) die 'invalid T051_WORKER';; esac
  cd "$REPO"
  mkdir "$LOCKDIR" || die 'runner lockdir already exists; inspect previous session'
  # shellcheck disable=SC2034 # Read by the EXIT trap below.
  LOCK_OWNED=1
  trap 'if ((LOCK_OWNED)); then rmdir "$LOCKDIR"; fi' EXIT
  say "T051 runner pid=$$ worker=$WORKER reviewer=$REVIEWER AGY_MODEL=${AGY_MODEL:-disabled}; agy manual only"
  for cmd in git python3 docker timeout flock setsid nohup rg "$WORKER" "$REVIEWER"; do
    command -v "$cmd" >/dev/null || die "missing $cmd"
  done
  [[ $(git branch --show-current) == "$BR" ]] || die 'wrong branch'
  if [[ $SKIP_PREP == 1 ]]; then
    py prep-check "$REPO" >>"$LOG" 2>&1 || die 'T051_SKIP_PREP=1 requires nine clean PREP files tracked at HEAD and no prior evidence (see log)'
  fi
  [[ -z $(git status --porcelain --untracked-files=all) ]] || die 'tree/index is dirty (including untracked)'
  git fetch origin "$BR" >>"$LOG" 2>&1 || die 'fetch failed'
  git merge --ff-only FETCH_HEAD >>"$LOG" 2>&1 || die 'merge is not a clean fast-forward'
  [[ -z $(git status --porcelain --untracked-files=all) ]] || die 'tree became dirty after merge'
  [[ $(git branch --show-current) == "$BR" ]] || die 'branch changed'
  [[ ( $SKIP_PREP == 1 || ! -e $REP ) && ! -e $BAOCAO && ! -e $RASOAT ]] || die 'T051 evidence already exists; never reuse'
  git status --short --branch >>"$LOG"
  for p in "${PHASES[@]}"; do unused "$p" || die "tag $p already used"; say "unused tag=$(tag_for "$p")"; done
  idle || die 'Docker must be idle and shared lock free'
  timeout 30s docker image inspect "$IMAGE" --format '{{json .RepoDigests}} {{.Id}}' >>"$LOG" 2>&1 || die 'pinned local image unavailable'
  timeout 10s dmesg --color=never >/dev/null 2>>"$LOG" || die 'kernel OOM evidence unreadable before any tag'
  ram_ok >>"$LOG" || die 'less than 10 GiB available'
  quota_ok || die 'quota missing/stale/below fixed safety floor (see nulls in log)'
  py preflight "$REPO" >>"$LOG" 2>&1 || die 'input hash/view preflight failed'
  if [[ $SKIP_PREP == 1 ]]; then
    # Recheck after the fast-forward and all startup gates, before skipping PREP.
    py prep-check "$REPO" >>"$LOG" 2>&1 || die 'PREP files/evidence changed before PREP skip (see log)'
  else
    mkdir -p "$REP"
  fi
  COMMON="Repo $REPO. Đọc AI/AGENTS.md và toàn bộ $DE (đặc biệt 3--8), AI/T051-RUNNER-DE.md và runner này. Vai người làm $WORKER. Không Docker/OpenLane/OpenROAD/STA/Magic ngoài container do runner quản lý, không tự mở tag, không commit/push, không gọi mô hình/dịch vụ khác. Không sửa runner hoặc file ngoài sáu mã T051 mục4, $REP/, $BAOCAO; giữ nguyên RTL/fw/model/SPEC/SDC/Liberty/208 ngoại lệ/PDN/macro/run cũ. Không sửa $RASOAT. Thiếu số=null+CHƯA KIỂM, không zero; không tự duyệt/đạt10(e). Không retry/fallback/tag cứu. Code/comment tiếng Anh, báo cáo tiếng Việt. Hợp đồng JSON đọc bằng bash AI/run_t051_sangloc_all.sh --contract. run_t051_tag.sh --print-command PHASE chỉ in JSON argv, không chạy công cụ. Các entrypoint trong image chỉ ghi /out, nguồn /work và /pdk chỉ đọc; không dịch vụ ngoài. Nêu lỗi/cách xử lý."
  if [[ $SKIP_PREP == 1 ]]; then
    say 'T051_SKIP_PREP=1: reusing nine clean PREP files from HEAD; PREP agent skipped'
  else
    agent "$WORKER" 14400 PREP "$COMMON CHỈ viết sáu file mã mục4 và dự thảo prediction.md/gates.json/plan.json trong $REP; không chạy collector/replay/đo offline ở PREP (thời gian đo tính từ B0). Plan.phases có đủ7phase; mỗi phase dùng initial_state,cts_wire_length,insertion,roots,step_ids đúng hàm check_plan trong runner; G40 initial_state=C600:checkpoint36 là tham chiếu đo sau C600, không đường dẫn đoán. Plan schema đóng theo check_plan; dry mode=capability-probes/source_states d36+d42/scratch_only true, BASE mode=read-only-sta/measurements GRT3 d36+d39 và d42/d52 RCX9, cả hai step_ids rỗng. config_overrides chỉ CTS=600 cho C600/G40, phase khác rỗng. Mẫu có buffer_count=1 và metric inserted_buffer_count=1. G40 root_groups bằng manifest nguồn T050. mapping_algorithm chỉ file insert_t051.py, sha256, function top-level; khóa thuật toán chọn site/cell/nhánh/map CTS600 và mọi ID tail thực, đúng37/38/39/antenna42 một lần; không streamout/LVS/Magic. Adapter --print-command nhận dry|BASE|C600|QS|QU|QC|G40; in đúng argv theo comment đầu runner, không EDA. Runtime nằm /out. BASE dùng nguồn d36/d39 GRT3 và d42 RCX9 không sửa DB. QS/QU/QC độc lập d36 CTS1000, C600 từ d29 CTS600 insertion off, G40 từ checkpoint36 C600 PASS, output state/path resolve /work/... từ host. Parser measure_t051.py tính mọi summary metric và nguồn/hash theo --contract, không lấy status tự báo thay phép đo. Viết thuật toán B0 tạo input-hashes.json, manifest-324.json,whitelist.json và replay; chưa chạy ở PREP, chưa commit/tag."
    py scope "$REPO" >>"$LOG" 2>&1 || die 'PREP touched a forbidden/staged path'
  fi
  no_later_tags B0 || die 'tag appeared during PREP'
  # Code writing/review is excluded; all actual B0/tag/model measurement starts now.
  read -r DEADLINE MONO_DEADLINE < <(python3 -c 'import time; print(time.time()+9000, time.monotonic()+9000)')
  if [[ $SKIP_PREP == 1 ]]; then
    idle || die 'Docker must be idle and shared lock free before B0'
    ram_ok >>"$LOG" || die 'less than 10 GiB available before B0'
  fi
  if ! quota_ok; then status=CANNOT-VERIFY; reason='quota before B0'; fi
  if [[ $status == PASS ]]; then
    cap=$(remaining)
    if ! agent "$WORKER" "$cap" B0 "$COMMON CHỈ B0 offline mới T051 mục5. Tạo manifest-324.json,whitelist.json,input-hashes.json map đường dẫn:sha256 đủ4input T050,state/view d29/36/39,Liberty/LEF gốc,nguồn replay/gate/helper import. Replay thật d2664/0 mới, P2=2563/357 mới/99 chân;15/45 clock thiếu phủ trả UNKNOWN có hai tập tên (historical riêng, không là unknown ứng viên);46 giao khóa, pin edge collector đủ mọi loại. Thiếu bank5 nền cũ ghi pending B2, không skip QC. Ghi $REP/B0/measure.json và verdict.json đúng --contract; hoàn tất prediction/plan/parser/hash trước đăng ký. Không đăng ký commit, không tag."; then
      status=CANNOT-VERIFY; reason='B0 worker exit/timeout'
    elif ! py scope "$REPO" >>"$LOG" 2>&1; then
      status=FAIL; reason='B0 touched forbidden/staged path'
    elif py gate "$REPO" B0 '' >>"$LOG" 2>&1; then
      if ! no_later_tags B0; then
        status=FAIL; reason='early tag during B0'
      else
        seal_phase B0 || die 'cannot freeze B0 evidence'
        REG_COMMIT=$(py register "$REPO" 2>>"$LOG" | tail -n 1) || die 'registration commit failed'
        REG_SHA=$(sha256sum "$REP/hashes.json"); REG_SHA=${REG_SHA%% *}
        REG_TIME=$(git show -s --format=%cI "$REG_COMMIT")
        frozen_ok && evidence_ok || die 'registration verification failed'
        say "registration commit=$REG_COMMIT utc=$REG_TIME seal=$REG_SHA (before dry started)"
      fi
    else
      rc=$?; status=CANNOT-VERIFY; [[ $rc != 2 ]] || status=FAIL
      reason='B0 file gate blocks'
    fi
  fi
  for p in "${PHASES[@]}"; do
    [[ $status == PASS ]] || break
    if ! quota_ok || (( $(remaining)<=0 )); then
      status=CANNOT-VERIFY; reason="quota/150-minute budget boundary $p"; break
    fi
    if ! frozen_ok || ! evidence_ok; then
      status=FAIL; reason="registration/tag precondition $p"; break
    fi
    if [[ $p == dry ]] && ! no_later_tags B0; then
      status=FAIL; reason='tag exists before dry'; break
    fi
    if ! launch_tag "$p"; then
      status=CANNOT-VERIFY; reason="supervisor/lifecycle $p"; break
    fi
    if ! no_later_tags "$p"; then status=FAIL; reason="later tag appeared at $p"; break; fi
    cap=$(remaining)
    if ((cap<=0)); then status=CANNOT-VERIFY; reason="total budget after $p"; break; fi
    if ! agent "$WORKER" "$cap" "COLLECT-$p" "$COMMON CHỈ đọc output $RUNS/$(tag_for "$p") và parse $p bằng parser đã đăng ký commit $REG_COMMIT. Không sửa mã/prediction/gates/plan/hash, không công cụ EDA. Ghi $REP/$p/measure.json và verdict.json kèm sources+sha256. Đối chiếu started/finished, exit/timeout/OOM/kernel/RAM/C5; lỗi/thiếu=null+CANNOT-VERIFY, số trượt=FAIL. Đủ báo cáo/corner/hash/marker/coverage bank5/resetn/macro/sink2cạnh, đúng cha và topology. C600 lưu checkpoint36 đúng step ID RepairDesignPostGRT, config CTS600 thực chỉ đổi đúng maxwire và config.meta.step và state/view cùng thư mục step đều vào sources; tạo sink_map có checkpoint36,mapping_algorithm,unknown=0,roots[{anchor,group,sinks:{pin:net},mapped_nets}] cho đủ324 neo gốc, đối chiếu terminal với DEF C600 thật, không hardcode net clock d; tất cả vào sources; QS/QU/QC đủ H1..H6+H8,9góc/điện/clock/V mới/antenna/DRC/open; C600/G40 H4 CHUA-KIEM. Nếu $p=G40, làm mô hình offline khóa thuật toán phủ324/hậu duệ/net kề/cell mới theo nhóm/biên sai số, tái hiện351/284; ghi model-324.json, H7 giảm150/150+0UNKNOWN/0mới, H9 cận trên60/60 và kế hoạch full2 từng lỗi. Không đủ chứng cứ thì UNKNOWN, không thêm mẫu. H7/H9 các phase khác CHUA-KIEM."; then
      status=CANNOT-VERIFY; reason="collector exit/timeout $p"; break
    fi
    if ! py scope "$REPO" >>"$LOG" 2>&1 || ! frozen_ok || ! evidence_ok; then
      status=FAIL; reason="scope/hash changed at $p"; break
    fi
    if py gate "$REPO" "$p" "$REG_TIME" >>"$LOG" 2>&1; then :; else
      rc=$?; status=CANNOT-VERIFY; [[ $rc != 2 ]] || status=FAIL
      reason="file verdict blocks $p (see all failed/missing gates)"; break
    fi
    seal_phase "$p" || { status=CANNOT-VERIFY; reason="evidence seal $p"; break; }
    say "phase=$p: file verdict PASS; next boundary requires quota/hash again"
  done
  if [[ $status == PASS ]] && (( $(remaining)<=0 )); then
    status=CANNOT-VERIFY; reason='150-minute budget including final model/seal exceeded'
  fi
  say "measurement chain stopped: $status reason=$reason remaining_seconds=$(remaining)"
  # Never let a report/review session proceed beside an unknown/live container.
  idle || die 'container/lock still active; supervisor continues, no report/commit/push'
  if [[ -n $REG_COMMIT ]]; then frozen_ok && evidence_ok || die 'registration/evidence changed before report'; fi
  quota_ok || die 'quota at report boundary; evidence preserved, no more agents'
  agent "$WORKER" 3600 REPORT "$COMMON CHỈ báo cáo trên bằng chứng hiện có; chuỗi $status lý do $reason (chi tiết $LOG). Không tag/mô hình mới/công cụ EDA, không sửa chứng cứ/cổng. Viết $BAOCAO <=200 dòng theo mục8, B0--B5/H1--H9 đúng applicability, dự đoán ĐÚNG/SAI/CHƯA KIỂM riêng với verdict, phần dư/60/60 và326/259, phút/tag/RAM/quota/quỹ2full+1Magic chưa mở. Chưa chạy=null+CHƯA KIỂM, không tạo started/finished/measure/verdict cho tag chưa chạy. Dừng thì giữ d351/284, nêu lỗi/cách xử lý/Đã kiểm/Chưa kiểm. Cuối T051-BAOCAO: DONE. COMMIT-LIST.txt liệt kê tường minh hồ sơ nhỏ có thật dưới $REP/, <1MiB/file; không runs/ODB/DEF/SPEF/GDS, không khóa/token." || die 'report worker failed'
  [[ $(tail -n 1 "$BAOCAO") == 'T051-BAOCAO: DONE' ]] || die 'report incomplete'
  (( $(wc -l <"$BAOCAO")<=200 )) || die 'report longer than 200 lines'
  quota_ok || die 'quota at independent review boundary'
  agent "$REVIEWER" 10800 REVIEW "Repo $REPO. Đọc AI/AGENTS.md, $DE, $BAOCAO, hồ sơ $REP và $LOG. Người rà độc lập $REVIEWER, worker $WORKER. CHỈ ghi $RASOAT, không sửa file khác, không Docker/OpenLane/OpenROAD/STA/Magic/tag/commit/push, không gọi mô hình/dịch vụ. Theo mục8 tự viết Python chỉ đọc độc lập, không import parser/collector người làm: dựng whitelist/mapping từ nguồn, parse9góc so V/điện/RCX/geometry/clock, quota/hash/đăng ký trước dry/parent/tag một lần/lifecycle/C5/40phút+150phút, replay/UNKNOWN/mô hình/cận/H7/H9/full2; kiểm không lách cổng/chi phí/0 giả. Thiếu runtime thì CHƯA KIỂM; báo cáo dừng đúng có thể rà PASS nhưng không là sàng lọc PASS. Nêu lỗi số/file:dòng, chưa kiểm, cuối T051-REVIEW: PASS|FAIL|CANNOT-VERIFY chọn một. Không tự duyệt10(e)." || die 'review failed'
  verdict=$(tail -n 1 "$RASOAT")
  [[ $verdict == 'T051-REVIEW: PASS' ]] || die "independent review blocks publication: $verdict"
  idle || die 'container/lock appeared during reporting'
  if [[ -n $REG_COMMIT ]]; then frozen_ok && evidence_ok || die 'hash/evidence drift at final boundary'; fi
  [[ $(git branch --show-current) == "$BR" ]] || die 'branch changed before final commit'
  py final-commit "$REPO" >>"$LOG" 2>&1 || die 'explicit result commit failed'
  # Push only this branch, with no merge/retry that could change registered inputs.
  git fetch origin "$BR" >>"$LOG" 2>&1 || die 'final fetch failed'
  git merge-base --is-ancestor "origin/$BR" HEAD || die 'remote moved/diverged; no automatic merge after data'
  if git log "origin/$BR..HEAD" --format=%B | rg -i 'Co-Authored-By:|Claude-Session:|Generated with' >/dev/null; then
    die 'AI attribution in unpushed history'
  fi
  if git log --name-only --format= "origin/$BR..HEAD" | rg '^SoC/(rtl/|fw/|model/|SPEC\.md)|(^|/)runs/|\.(odb|def|spef|gds)(\.|$)' >/dev/null; then
    die 'forbidden change in unpushed history'
  fi
  git push origin "HEAD:$BR" >>"$LOG" 2>&1 || die 'push failed; no retry'
  say "published evidence; screening=$status; $verdict; Claude/Quân decide separately; no full/Magic authorized"
  [[ $status == PASS ]]
}

case ${1:-} in
  --contract) py contract;;
  --self-test) self_test;;
  --check-plan)
    [[ $# == 2 ]] || exit 2
    py plan "$2";;
  --check-gate)
    [[ $# == 4 ]] || { printf 'usage: --check-gate ROOT PHASE REGISTRATION_UTC\n' >&2; exit 2; }
    py gate "$2" "$3" "$4";;
  --supervise)
    [[ $# == 6 ]] || exit 2
    case $2 in dry|BASE|C600|QS|QU|QC|G40) ;; *) exit 2;; esac
    cd "$REPO"
    REG_COMMIT=$5; REG_SHA=$6
    py frozen "$REPO" "$REG_COMMIT" "$REG_SHA" >>"$LOG" 2>&1 || exit 3
    REG_TIME=$(git show -s --format=%cI "$REG_COMMIT")
    py gate "$REPO" B0 '' >>"$LOG" 2>&1 || exit 3
    for previous in "${PHASES[@]}"; do
      [[ $previous != "$2" ]] || break
      py gate "$REPO" "$previous" "$REG_TIME" >>"$LOG" 2>&1 || exit 3
    done
    supervise "$2" "$3" "$4";;
  '') main;;
  *) printf 'unknown option\n' >&2; exit 2;;
esac
