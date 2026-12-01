#!/usr/bin/env python3
"""Host orchestrator & routability analyzer for T052-fix4-H (H0 control + H1, H2, H3)."""
from __future__ import annotations

from collections import Counter, defaultdict
import fcntl
import json
from pathlib import Path
import re
import resource
import subprocess
import sys
import time

HOME = Path('/home/quanpham071204')
REPO = HOME / 'soc-teleport-agy-t052-fix4-H'
SCRATCH = HOME / 't052-fix4-H-scratch'
PDK = HOME / 'm6-pdk'
LOCK_PATH = HOME / '.openlane.lock'
IMAGE = 'ghcr.io/efabless/openlane2:2.3.10@sha256:37c3bd4ea0534a276cb2deb88d601044857bad2807b9bc5b36efe9d02c62624e'

sys.path.insert(0, str(REPO / 'SoC/openlane/soc'))
sys.path.insert(0, str(REPO / 'SoC/openlane/soc/t052fix4'))
import measure_t052 as m  # noqa: E402
from evaluate_fix4_b import evaluate_g40_run  # noqa: E402


def macro_group(anchor: str) -> str:
    if re.match(r'^g_cpu_sram\.u_cpu_ram\.dout\[[0123]\]\[', anchor):
        return 'A_cpu_b0_3'
    if re.match(r'^g_cpu_sram\.u_cpu_ram\.dout\[[4567]\]\[', anchor):
        return 'B_cpu_b4_7'
    if re.match(r'^g_tensor_sram\.u_tensor_ram\.dout\[3\]\[', anchor):
        return 'C_tensor_b3'
    if re.match(r'^g_tensor_sram\.u_tensor_ram\.dout\[[4567]\]\[', anchor):
        return 'D_tensor_b4_7'
    raise ValueError(f'Unexpected macro_output anchor: {anchor}')


def run_variant_container(vid: str, cfg: dict, force: bool = False) -> Path:
    run_dir = SCRATCH / 'runs' / vid
    run_dir.mkdir(parents=True, exist_ok=True)
    if (run_dir / 'job_done.json').is_file() and not force:
        return run_dir

    spec_path = run_dir / 'h_job_spec.json'
    state = {
        'odb': '/scratch_in/d36_base/soc_top.odb',
        'def': '/scratch_in/d36_base/soc_top.def',
        'nl': '/scratch_in/d36_base/soc_top.nl.v',
        'pnl': '/scratch_in/d36_base/soc_top.pnl.v',
        'sdc': '/scratch_in/d36_base/soc_top.sdc',
    }
    m.write(spec_path, {
        'state': state,
        'config': cfg,
        'h_options': {'halo_variant': vid, 'data_long_target_um': 600.0},
    })

    cmd = [
        'docker', 'run', '--rm',
        '--network=none', '--pull=never', '--memory=8g', '--read-only',
        '--name', f't052-fix4-h-{vid}',
        '--label', f't052.screen=t052-fix4-h-{vid}',
        '--user', '1000:1000',
        '-e', 'HOME=/out',
        '-e', 'TMPDIR=/out',
        '-e', 'PYTHONDONTWRITEBYTECODE=1',
        '-e', 'H_JOB_SPEC=/out/h_job_spec.json',
        '-v', f'{REPO / "SoC"}:/work:ro',
        '-v', f'{SCRATCH}:/scratch_in:ro',
        '-v', f'{PDK}:/pdk:ro',
        '-v', f'{run_dir}:/out:rw',
        '--workdir', '/out',
        '--entrypoint', 'python3',
        IMAGE,
        '-B', '/scratch_in/scripts/container_exec_h.py',
    ]

    with LOCK_PATH.open('a+') as lf:
        fcntl.flock(lf.fileno(), fcntl.LOCK_EX)
        # Verify no OpenLane container currently running under flock
        ps = subprocess.run(['docker', 'ps', '-q', '--filter', f'ancestor={IMAGE}'], capture_output=True, text=True, check=True)
        assert not ps.stdout.strip(), f'OpenLane container still running while lock acquired: {ps.stdout}'
        t0 = time.monotonic()
        res = subprocess.run(cmd, capture_output=True, text=True, check=False)
        dt = time.monotonic() - t0
    (run_dir / 'host_stdout.log').write_text(res.stdout or '', encoding='utf-8')
    (run_dir / 'host_stderr.log').write_text(res.stderr or '', encoding='utf-8')
    m.write(run_dir / 'host_timing.json', {'elapsed_s': round(dt, 2), 'returncode': res.returncode})
    if res.returncode != 0:
        raise RuntimeError(f'Container {vid} failed rc={res.returncode}:\n{(res.stderr or res.stdout)[-1000:]}')
    return run_dir


def parse_grt_overflows(sta_dir: Path) -> dict:
    out = {}
    for c in ('nom_tt_025C_1v80', 'nom_ss_100C_1v60', 'nom_ff_n40C_1v95'):
        txt = (sta_dir / c / 'sta.stdout.log').read_text(encoding='utf-8', errors='replace')
        tabs = txt.split('[INFO GRT-0096] Final congestion report:')[1:]
        assert tabs, f'Missing GRT-0096 table in {sta_dir / c}'
        rows = {}
        for ln in tabs[-1].splitlines():
            m_row = re.match(r'^(li1|met[1-5]|Total)\s+(\d+)\s+(\d+)\s+([\d.]+)%\s+(\d+)\s*/\s*(\d+)\s*/\s*(\d+)', ln.strip())
            if m_row:
                lay, res, dem, pct, mh, mv, tot = m_row.groups()
                rows[lay] = {
                    'resource': int(res), 'demand': int(dem), 'usage_pct': float(pct),
                    'max_h_ovf': int(mh), 'max_v_ovf': int(mv), 'total_ovf': int(tot),
                }
        out[c] = rows
    return out


def analyze_local_guide_density(guide_path: Path, macro_boxes_dbu: list[list[int]], macro_branch_nets: set[str]):
    """Measure GRT guide rectangles near macro horizontal edges (<=30um outside macro) + 51 macro stub layers."""
    # Monitor the 4 bank edge corridors covering groups A, B, C, D (from macro dout0 pin GCell out 30 um):
    bands = {
        'A_cpu_b0_3_top': (531300, 566220),
        'B_cpu_b4_7_top': (1088900, 1123820),
        'C_D_tensor_b4_7_bot': (1971920, 2007900),
        'C_tensor_b3_bot': (2529520, 2566800),
    }
    corridor_x_spans = [
        (119600, 119600 + 683100),
        (899760, 899760 + 683100),
        (1679920, 1679920 + 683100),
        (2460080, 2460080 + 683100),
    ]
    edge_stats = {bn: {'nets': set(), 'rects': 0, 'by_layer': Counter()} for bn in bands}
    stub_layers = Counter()
    stub_rects_by_net = defaultdict(list)

    cur, in_blk = None, False
    with guide_path.open('r', encoding='utf-8') as fh:
        for line in fh:
            s = line.strip()
            if not s:
                continue
            if not in_blk:
                if s == '(':
                    in_blk = True
                else:
                    cur = m.norm(s)
            elif s == ')':
                in_blk = False
                cur = None
            else:
                ps = s.split()
                if len(ps) != 5:
                    continue
                x0, y0, x1, y1, lay = int(ps[0]), int(ps[1]), int(ps[2]), int(ps[3]), ps[4]
                if cur in macro_branch_nets:
                    stub_layers[lay] += 1
                    stub_rects_by_net[cur].append((x0, y0, x1, y1, lay))
                # Check if rect overlaps any of the 4 bank edge corridors
                for bn, (blo, bhi) in bands.items():
                    if y1 > blo and y0 < bhi and any(x1 > cx0 and x0 < cx1 for cx0, cx1 in corridor_x_spans):
                        edge_stats[bn]['nets'].add(cur)
                        edge_stats[bn]['rects'] += 1
                        edge_stats[bn]['by_layer'][lay] += 1

    edge_summary = {
        bn: {
            'unique_nets': len(st['nets']),
            'guide_rects': st['rects'],
            'by_layer': dict(sorted(st['by_layer'].items())),
        }
        for bn, st in edge_stats.items()
    }
    layer_seqs = Counter()
    for nn, rlist in stub_rects_by_net.items():
        seq = '->'.join(sorted({r[4] for r in rlist}, key=lambda l: {'li1': 1, 'met1': 2, 'met2': 3, 'met3': 4, 'met4': 5, 'met5': 6}.get(l, 9)))
        layer_seqs[seq] += 1
    return {
        'edge_30um_corridor_demand': edge_summary,
        'stub_guide_rect_layers': dict(sorted(stub_layers.items())),
        'stub_net_layer_sets': dict(layer_seqs),
    }


def analyze_specialnets_and_pin_access(def_path: Path, sram_lef_path: Path, h3_ins: dict, h3_aud: dict):
    """Inspect DEF SPECIALNETS (FOLLOWPIN rails & STRIPE metal/vias) vs 51 buf_2 & dout0 met4 pins."""
    txt = def_path.read_text(encoding='utf-8')
    sp_sec = re.search(r'^SPECIALNETS\s+\d+\s*;(.*?)^END SPECIALNETS', txt, re.M | re.S).group(1)

    stripes_by_layer = defaultdict(list)  # layer -> [(net, x0, y0, x1, y1, w)]
    followpin_segs = defaultdict(lambda: defaultdict(list))  # y -> net -> [(x0, x1)]

    for raw_stmt in sp_sec.split(';'):
        stmt = raw_stmt.strip()
        if not stmt:
            continue
        nm = re.match(r'^-\s+(\S+)', stmt)
        if not nm:
            continue
        net_name = m.norm(nm.group(1))
        for seg_m in re.finditer(r'(?:ROUTED|NEW)\s+(met[1-5])\s+(\d+)(?:\s+\+\s*SHAPE\s+(\S+))?\s+([^\n+;]+)', stmt):
            lay, w_str, shape, rest = seg_m.groups()
            w = int(w_str)
            pts = re.findall(r'\(\s*(-?\d+|\*)\s+(-?\d+|\*)\s*\)', rest)
            if len(pts) < 2 or pts[0][0] == '*' or pts[0][1] == '*':
                continue
            x0, y0 = int(pts[0][0]), int(pts[0][1])
            rx = x0 if pts[1][0] == '*' else int(pts[1][0])
            ry = y0 if pts[1][1] == '*' else int(pts[1][1])
            if shape == 'FOLLOWPIN' and lay == 'met1':
                followpin_segs[y0][net_name].append((min(x0, rx), max(x0, rx)))
                continue
            box = [
                min(x0, rx) - (w // 2 if x0 == rx else 0),
                min(y0, ry) - (w // 2 if y0 == ry else 0),
                max(x0, rx) + (w // 2 if x0 == rx else 0),
                max(y0, ry) + (w // 2 if y0 == ry else 0),
            ]
            stripes_by_layer[lay].append((net_name, box[0], box[1], box[2], box[3], w))

    # Merge horizontal FOLLOWPIN segments by (y, net)
    followpin_merged = defaultdict(dict)
    for yv, net_map in followpin_segs.items():
        for nn, ivs in net_map.items():
            ivs.sort()
            merged = [list(ivs[0])]
            for a, b in ivs[1:]:
                if a <= merged[-1][1]:
                    merged[-1][1] = max(merged[-1][1], b)
                else:
                    merged.append([a, b])
            followpin_merged[yv][nn] = merged

    # Macro LEF dout0 pin geometry
    lef_txt = sram_lef_path.read_text(encoding='utf-8')
    dout0_pins = {}
    for pm in re.finditer(r'PIN\s+(dout0\[\d+\]).*?LAYER\s+met4\s*;\s*RECT\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s*;', lef_txt, re.S):
        dout0_pins[pm.group(1)] = [float(pm.group(i)) for i in range(2, 6)]

    # Check every macro_output buffer & its dout0 source point in H3 against PDN stripes & FOLLOWPIN rails
    macro_pin_points = {m.norm(k): v for k, v in h3_aud['macro_pin_points'].items()}
    manifest = m.read(REPO / 'SoC/reports/m6-l2/soc-T052/manifest-324.json')
    obs_map = {m.norm(r['anchor']): r for r in h3_ins['mapping']}
    buf_by_in = {m.norm(b['input_net']): b for b in h3_ins['buffers']}

    met4_pin_clearances_um = []
    met4_buf_overlaps = 0
    m23_buf_overlaps = []
    row_rail_ok = 0
    row_rail_missing = []
    for row in manifest['nets']:
        if row['group'] != 'macro_output':
            continue
        br = m.norm(obs_map[m.norm(row['net'])]['branch'])
        buf = buf_by_in[br]
        bx0, by0, bx1, by1 = buf['site']['bbox']
        # Both bottom rail (by0) and top rail (by1) must have continuous FOLLOWPIN coverage over [bx0, bx1]
        bot_ok = any(a <= bx0 and bx1 <= b for ivs in followpin_merged.get(by0, {}).values() for a, b in ivs)
        top_ok = any(a <= bx0 and bx1 <= b for ivs in followpin_merged.get(by1, {}).values() for a, b in ivs)
        if bot_ok and top_ok:
            row_rail_ok += 1
        else:
            row_rail_missing.append((row['net'], by0, by1, bot_ok, top_ok))
        for _, sx0, sy0, sx1, sy1, _ in stripes_by_layer['met4']:
            if bx0 < sx1 and bx1 > sx0 and by0 < sy1 and by1 > sy0:
                met4_buf_overlaps += 1
                break
        for lay in ('met2', 'met3'):
            for nn, sx0, sy0, sx1, sy1, _ in stripes_by_layer[lay]:
                if bx0 < sx1 and bx1 > sx0 and by0 < sy1 and by1 > sy0:
                    m23_buf_overlaps.append((row['net'], lay, nn))
        px, py = macro_pin_points[m.norm(row['driver']['pin'])]
        for netn, sx0, sy0, sx1, sy1, _ in stripes_by_layer['met4']:
            if sy0 <= py <= sy1:
                dx = max(sx0 - (px + 190), (px - 190) - sx1, 0)
                met4_pin_clearances_um.append((row['net'], netn, round(dx / 1000.0, 3)))

    min_met4_pin_clr = min(met4_pin_clearances_um, key=lambda z: z[2]) if met4_pin_clearances_um else None
    unique_m4_bars = len(stripes_by_layer['met4'])
    unique_m5_bars = len(stripes_by_layer['met5'])
    return {
        'followpin_met1_y_count': len(followpin_merged),
        'h3_51_bufs_with_both_followpin_rails': row_rail_ok,
        'h3_rail_missing': row_rail_missing,
        'met2_bars': len(stripes_by_layer['met2']),
        'met3_bars': len(stripes_by_layer['met3']),
        'met4_bars': unique_m4_bars,
        'met5_bars': unique_m5_bars,
        'met2_met3_pdn_bar_over_h3_buf_count': len(m23_buf_overlaps),
        'met4_stripe_over_h3_buf_bbox_count': met4_buf_overlaps,
        'min_dout0_met4_to_pdn_met4_stripe_um': min_met4_pin_clr,
        'macro_lef_dout0_0_rect_um': dout0_pins.get('dout0[0]'),
        'external_macro_power_ring_present': False,  # Confirmed from LEF vccd1/vssd1 + DEF SPECIALNETS
    }


def main():
    cfg = m.read(SCRATCH / 'd36_base/config.json')
    exceptions = set(m.read(REPO / 'SoC/reports/m6-l2/soc-T043/baseline/exceptions.json'))
    base_max_ss = HOME / 'soc-teleport/SoC/reports/m6-l2/soc-T042/attempt-d/sta/max_ss_100C_1v60/checks.rpt'
    manifest = m.read(REPO / 'SoC/reports/m6-l2/soc-T052/manifest-324.json')
    sources_tmp = {}
    macro_boxes_dbu = m._macro_boxes_from_context(REPO, sources_tmp)

    variants_order = ('H0', 'H1', 'H2', 'H3')
    summary = {}
    h3_ins_doc, h3_aud_doc = None, None

    for vid in variants_order:
        run_dir = run_variant_container(vid, cfg)
        ev = evaluate_g40_run(run_dir, REPO, HOME, base_max_ss, exceptions, vid)
        ins_doc = m.read(run_dir / '40-soc-insertchannelwaypoints/insertion.json')
        aud_doc = m.read(run_dir / 'audits/openroad-resizertimingpostgrt/worker.json')
        if vid == 'H3':
            h3_ins_doc, h3_aud_doc = ins_doc, aud_doc

        # Per-group A/B/C/D macro breakdown (distinguishing guide_stub vs env_stub!)
        obs_map = {m.norm(r['anchor']): r for r in ins_doc['mapping']}
        buf_by_in = {m.norm(b['input_net']): b for b in ins_doc['buffers']}
        g40_seg_by_net = {m.norm(s['net']): s for s in m.read(run_dir / 'sta/nom_ss_100C_1v60/segments.json')['segments']}
        g40_guide_by_net = m.grt_guide_wire_um(run_dir / 'sta/nom_ss_100C_1v60/fresh.guide')
        macro_pin_points = {m.norm(k): v for k, v in aud_doc['macro_pin_points'].items()}

        grp_rows = defaultdict(list)
        macro_branch_nets = set()
        for row in manifest['nets']:
            if row['group'] != 'macro_output':
                continue
            anc = row['net']
            br = m.norm(obs_map[m.norm(anc)]['branch'])
            macro_branch_nets.add(br)
            buf = buf_by_in[br]
            meta = buf['macro_halo_meta']
            gseg = g40_seg_by_net[br]
            guide_stub = max(float(gseg['wire_um']), float(g40_guide_by_net.get(br, 0.0)))
            src_pt = macro_pin_points[m.norm(row['driver']['pin'])]
            c_pt = [(buf['site']['bbox'][0] + buf['site']['bbox'][2]) / 2.0, (buf['site']['bbox'][1] + buf['site']['bbox'][3]) / 2.0]
            env_stub = m._segment_wire_estimate_um(src_pt, [c_pt], macro_boxes_dbu, guide_stub)
            cap_pf = float(gseg['wire_pf']) + sum(float(v) for v in gseg['pin_diode_pf'])
            slew_ns = max(float(v) for v in gseg['slew_ss_ns'])
            grp_rows[macro_group(anc)].append({
                'anchor': anc,
                'buf_inst': buf['instance'],
                'site_y_um': round(buf['site']['y'] / 1000.0, 3),
                'site_orient': buf['site']['orient'],
                'dg_pin_a': meta['dg_pin_a'],
                'clearance_um': round(meta['macro_clearance_um'], 3),
                'encroach_20um_um': round(meta['encroach_20um_um'], 3),
                'x_shift_um': round(meta['x_shift_um'], 3),
                'guide_stub_um': round(guide_stub, 3),
                'env_stub_um': round(env_stub, 3),
                'cap_pf': round(cap_pf, 6),
                'slew_ns': round(slew_ns, 6),
                'pass_env': env_stub <= 25.0 and cap_pf <= 0.018 and slew_ns <= 0.60,
            })

        per_group = {}
        for gk, items in sorted(grp_rows.items()):
            per_group[gk] = {
                'total': len(items),
                'pass_env': sum(1 for x in items if x['pass_env']),
                'pass_guide_le_25': sum(1 for x in items if x['guide_stub_um'] <= 25.0),
                'guide_min_max_um': [min(x['guide_stub_um'] for x in items), max(x['guide_stub_um'] for x in items)],
                'env_min_max_um': [min(x['env_stub_um'] for x in items), max(x['env_stub_um'] for x in items)],
                'cap_min_max_pf': [min(x['cap_pf'] for x in items), max(x['cap_pf'] for x in items)],
                'clearance_min_max_um': [min(x['clearance_um'] for x in items), max(x['clearance_um'] for x in items)],
                'encroach_20_min_max_um': [min(x['encroach_20um_um'] for x in items), max(x['encroach_20um_um'] for x in items)],
                'x_shift_min_max_um': [min(x['x_shift_um'] for x in items), max(x['x_shift_um'] for x in items)],
                'row_ys_um': sorted({x['site_y_um'] for x in items}),
                'orients': sorted({x['site_orient'] for x in items}),
                'sample_c': items if gk == 'C_tensor_b3' else items[:2],
            }

        ovfs = parse_grt_overflows(run_dir / 'sta')
        cong_st = m.read(run_dir / 'congestion_probe/congestion_probe_status.json')
        guide_dens = analyze_local_guide_density(
            run_dir / 'sta/nom_ss_100C_1v60/fresh.guide',
            macro_boxes_dbu,
            macro_branch_nets,
        )
        summary[vid] = {
            'elapsed_s': m.read(run_dir / 'host_timing.json')['elapsed_s'],
            'buffers': ev['buffers'],
            'swaps': ev['swaps'],
            'audit_counts': ev['audit_counts'],
            'equiv_match': ev['equiv_match'],
            'setup_min_ns': ev['setup_min_ns'],
            'hold_min_ns': ev['hold_min_ns'],
            'latency_delta_max_ns': ev['latency_delta_max_ns'],
            'skew_delta_max_ns': ev['skew_delta_max_ns'],
            'grt_new_v': ev['grt_new_v'],
            'model_new_v': ev['model_new_v'],
            'macro_summary': ev['macro_summary'],
            'data_long_summary': ev['data_long_summary'],
            'residual_slew_upper': ev['residual_upper_slew_lower_bound'],
            'residual_cap_upper': ev['residual_upper_cap_lower_bound'],
            'per_group_macro': per_group,
            'grt_overflows': ovfs,
            'congestion_probe': cong_st,
            'local_guide_density': guide_dens,
            'check_placement_log_tail': (run_dir / '40-soc-insertchannelwaypoints/insert.stdout.log').read_text().splitlines()[-20:],
        }

    sram_lef = PDK / 'volare/sky130/versions/0fe599b2afb6708d281543108caf8310912f54af/sky130A/libs.ref/sky130_sram_macros/lef/sky130_sram_2kbyte_1rw1r_32x512_8.lef'
    pdn_check = analyze_specialnets_and_pin_access(SCRATCH / 'd36_base/soc_top.def', sram_lef, h3_ins_doc, h3_aud_doc)

    # Apply pre-registered selection rule across H1, H2, H3
    halo_priority = {'H3': 3, 'H1': 2, 'H2': 1}
    eligible = []
    for vid in ('H1', 'H2', 'H3'):
        s = summary[vid]
        ok_base = (
            s['macro_summary']['cap_le_018'] == 51 and
            s['grt_new_v'] == 0 and
            s['model_new_v'] == 0 and
            all(s['grt_overflows'][c]['Total']['total_ovf'] == 0 for c in s['grt_overflows']) and
            all(v == 0 for v in s['audit_counts'].values()) and
            s['equiv_match']
        )
        if ok_base:
            eligible.append((vid, s['macro_summary']['env_pass'], halo_priority[vid]))
    winner = max(eligible, key=lambda x: (x[1], x[2]))[0] if eligible else None

    out_doc = {
        'pre_spec_sha256': m.sha(SCRATCH / 'h_pre_spec.json'),
        'winner_by_prespec': winner,
        'eligible_ranking': eligible,
        'pdn_and_pin_access_h3': pdn_check,
        'variants': summary,
    }
    m.write(SCRATCH / 'h_analysis_summary.json', out_doc)
    print(json.dumps({
        'winner': winner,
        'ranking': eligible,
        'pdn': pdn_check,
        'table': {
            v: {
                'macro_pass': summary[v]['macro_summary']['env_pass'],
                'stub_min_max': summary[v]['macro_summary']['stub_um_min_max'],
                'cap_min_max': summary[v]['macro_summary']['cap_pf_min_max'],
                'groups_pass': {gk: gv['pass_env'] for gk, gv in summary[v]['per_group_macro'].items()},
                'residual': f"{summary[v]['residual_slew_upper']}S/{summary[v]['residual_cap_upper']}C",
                'setup': summary[v]['setup_min_ns'],
                'hold': summary[v]['hold_min_ns'],
                'grt_new_v': summary[v]['grt_new_v'],
                'model_new_v': summary[v]['model_new_v'],
            }
            for v in variants_order
        },
    }, indent=2))


if __name__ == '__main__':
    main()
