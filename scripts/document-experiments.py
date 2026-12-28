"""Generate the complete retained experiment ledger without running hardware.

Reads current/archived JSON and GDB logs, including failures. Summaries are not
counted as extra measurements. --check verifies the committed generated files.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT/'evidence'
OUTPUT = ROOT/'docs/experiments.md'
CATALOG = EVIDENCE/'experiments-index.json'
START = '<!-- EXPERIMENTS_START -->'
END = '<!-- EXPERIMENTS_END -->'

def cell(value):
    if value is None: return 'N/R'
    if isinstance(value, bool): return 'yes' if value else 'no'
    if isinstance(value, float): return f'{value:,.3f}'
    if isinstance(value, int): return f'{value:,}'
    if isinstance(value, (list, dict)): value = json.dumps(value, separators=(',', ':'))
    return str(value).replace('|', '\\|').replace('\n', '<br>')

def table(headers, rows):
    return ('| '+' | '.join(headers)+' |\n|'+ '|'.join(['---']*len(headers))+'|\n'
            + ''.join('| '+' | '.join(cell(x) for x in row)+' |\n' for row in rows)+'\n')

def link(path, prefix='../'):
    return f'[{path.name}]({prefix}{path.relative_to(ROOT).as_posix()})'

def active(d):
    return [p for p in d['phases'] if p.get('attempts') or p.get('received')]

def describe(path, d, number):
    phases = active(d)
    for p in phases:
        assert p['attempts'] == p['accepted']+p['rejected'], path
        assert p['missing_accepted'] == p['accepted']-p['received'], path
    assert sum(p['received'] for p in phases) == d['frames'], path
    offers = sum(p['attempts'] for p in phases)
    accepted = sum(p['accepted'] for p in phases)
    rejected = sum(p['rejected'] for p in phases)
    missing = sum(p['missing_accepted'] for p in phases)
    errors = {k:d.get(k) for k in ('crc_errors', 'pattern_errors', 'duplicate_frames',
              'trailing_partial_bytes', 'discarded_bytes', 'socket_errors', 'pending_target_bytes')}
    bad = bool(missing or d.get('integrity_passed') is False or any(errors.values()))
    verdict = 'FAIL' if bad else 'OVERLOAD' if rejected else 'CLEAN'
    log = path.with_name(path.stem+'.gdb.txt')
    text = log.read_text(errors='replace') if log.exists() else ''
    version = re.search(r'esp32 ([^)]+)', text)
    flash_rate = re.search(r'Transfer rate: ([^\n]+)', text)
    profile = d.get('target_profile', 'RTTStress')
    ring = {'RTTStress':32768, 'RTTLean256':256, 'RTTLean':512, 'RTTLean1K':1024}[profile]
    return dict(id=f'R{number:02}', source=path.relative_to(ROOT).as_posix(),
        log=log.relative_to(ROOT).as_posix() if log.exists() else None,
        profile=profile, ring_bytes=ring, probe_version=version[1] if version else None,
        requested_swd_hz=d['requested_swd_hz'], measured_swd_hz=None,
        active_phases=len(phases), producer_ms_per_phase=d['phase_ms'],
        offered_records=offers, accepted_records=accepted, received_records=d['frames'],
        target_rejected_records=rejected, target_rejection_percent=rejected/offers*100 if offers else None,
        accepted_missing_records=missing, accepted_delivery_percent=d['frames']/accepted*100 if accepted else None,
        accepted_bytes=sum(p['accepted_bytes'] for p in phases),
        received_complete_bytes=sum(p['received_bytes'] for p in phases), raw_tcp_bytes=d['received_tcp_bytes'],
        total_KiB_s=d.get('drain_inclusive_goodput_bytes_s', 0)/1024 if d.get('drain_inclusive_goodput_bytes_s') is not None else None,
        value_KiB_s=d['variable_payload_bytes_s']/1024 if d.get('variable_payload_bytes_s') is not None else None,
        producer_elapsed_percent=d.get('producer_elapsed_percent'),
        max_producer_ms=max((p['max_producer_ms'] for p in phases if 'max_producer_ms' in p), default=None),
        max_host_gap_ms=max((p['max_arrival_gap_ms'] for p in phases if 'max_arrival_gap_ms' in p), default=None),
        stack_free_words=d.get('stack_free_words'), errors=errors,
        recorded_integrity_flag=d.get('integrity_passed'), verdict=verdict,
        performance_comparison_eligible=not bad, gdb_flash_report=flash_rate[1] if flash_rate else None)

def overview(runs, prefix):
    rows = []
    for r in runs:
        file = Path(r['source'])
        rate = r['total_KiB_s'] if r['performance_comparison_eligible'] else 'excluded'
        duration = f"{r['active_phases']} x {r['producer_ms_per_phase']/1000:g}"
        rows.append([f"[{r['id']}]({prefix}{r['source']})", file.stem,
            duration, r['offered_records'], r['accepted_records'], r['received_records'],
            r['target_rejected_records'], rate, r['value_KiB_s'], r['verdict']])
    return table(['Run / raw JSON', 'Experiment', 'Producer s (phases x each)', 'Offered',
                  'Accepted', 'Received', 'Target rejected', 'Record KiB/s', 'Value KiB/s', 'Outcome'], rows)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    paths = sorted(p for p in EVIDENCE.rglob('*.json') if p != CATALOG)
    source = {p:json.loads(p.read_text()) for p in paths}
    stress = [(p,d) for p,d in source.items() if 'phases' in d]
    runs = [describe(p,d,i) for i,(p,d) in enumerate(stress, 1)]
    radio = [(p,d) for p,d in source.items() if 'validated_frames' in d and 'phases' not in d]
    orphan = [p for p in sorted(EVIDENCE.glob('*.gdb.txt'))
              if not p.with_name(p.name.replace('.gdb.txt','.json')).exists()]
    classification = {}
    for p,d in source.items():
        classification[p.relative_to(ROOT).as_posix()] = (
            'physical SWD transfer' if 'phases' in d else
            'mock radio' if d.get('mode') == 'MOCK_TRANSPORT_ONLY' and 'validated_frames' in d else
            'local-memory SEGGER/BMD radio' if 'validated_frames' in d else 'supporting / summary')
    counts = Counter(classification.values())
    catalog = dict(scope='Every retained JSON and unmatched GDB trial; no new hardware runs',
        source_counts=dict(counts), verdict_counts=dict(Counter(r['verdict'] for r in runs)),
        sources=classification, incomplete_gdb_only=[p.relative_to(ROOT).as_posix() for p in orphan], runs=runs)
    title = '# Complete experiment ledger\n\n'
    title += (f"This ledger inventories **{len(stress)} physical-SWD transfer JSON files**, "
        f"**{counts['local-memory SEGGER/BMD radio']} local-memory radio runs**, "
        f"**{counts['mock radio']} archived mock-radio run**, and **{len(orphan)} incomplete GDB-only trial**. "
        f"All **{len(source)} source JSON artifacts** are classified at the end; provenance/summary files "
        'are not counted again as independent transfers.\n\n'
        'Both the first implementation and intermediate optimization variants are retained. '
        'Archived mock evidence was recovered from Git commit `8cd5305`; its firmware is no longer supported. '
        'Historical reports describe their bench state at that time. The current release subsequently flashed '
        'the normal robot Debug application. No board was flashed or benchmark rerun to produce this documentation.\n\n'
        'Regenerate with `python scripts/document-experiments.py`; use `--check` to verify generated documentation. '
        'Machine-readable counterpart: [experiments-index.json](../evidence/experiments-index.json).\n\n')
    notes = '''## Units, scope and outcome rules

- **CLEAN**: all recorded offers accepted/received, recorded integrity checks clear, and no recorded final backlog. **OVERLOAD**: accepted data complete but offers skipped by the nonblocking target ring. **FAIL**: a recorded collector/transport/integrity error, accepted-data loss or backlog. For older files, these are derived labels; the original `integrity_passed` flag is shown separately. **N/R** means not recorded, never zero.
- Target rejections are offers that never entered RTT. Missing accepted records are a separate, more serious delivery loss. `integrity_passed=true` alone does not mean every offered snapshot survived.
- **KiB/s = B/s / 1024**. Record rate includes frame header/CRC. Lean RFL1 records carry 48 value bytes in each 64-byte record. RFS1 bulk frames include generated padding, so their value-only rate is N/R. Files named `128kbps`/`96kbps` use historical names: the recorded offer was bytes/s, not kilobits/s.
- Stored goodput uses first-to-last complete host frame arrival plus one batch interval, including drain. Mixed-size sweep rates include low-rate phases/gaps; they are not sustained-reader ceilings. Failed-run rates are retained in details but excluded from successful throughput comparisons. Total `elapsed_s` also includes setup/GDB work and is a different denominator.
- `batch_ms` schedules the target producer. It is not a forced Wi-Fi transmit interval: the ESP32 sender streams available buffered bytes. The baseline used 100-ms producer batches; optimized runs also use 1/2/4/20-ms schedules.
- Requested SWD frequency is a **software timing limit**. Actual SWCLK was not measured. A 120 MHz request removes inserted delay; it does not establish 120 MHz on the wires. Poll timing is separate from bit timing.
- The normal VS Code profile requests 4 MHz; maximum-rate RTT trials generally requested the 120 MHz software limit. GDB's separately reported flash-programming `KB/sec` figures are retained verbatim and are not RTT variable-read goodput.
- Producer elapsed percentage/cycles include preemption and are not total application CPU utilization. Maximum producer time is snapshot/CRC/enqueue test work, not isolated RTT-write cost. Host arrival gaps are not one-way latency.
- ESP32 staging `high` and `min_heap` are since boot, not reset per run. Queued/sent/rejected/stalls/connection **deltas** use first and final snapshots. Stalls count sender retry events, not lost packets. RTT `100 errors allowed` in GDB logs is a configured tolerance, not 100 observed errors.
- UART 921600 baud / 8-N-1 has a calculated 92,160 B/s = 90 KiB/s byte capacity. With the same 48/64 value framing it would carry at most 67.5 KiB/s of values. An actual UART bridge A/B test was not performed.
- The physical benchmark used standalone F407 profiles with control/actuator task startup bypassed. Normal robot debug/UI results are separate; the benchmark is not a loaded actuating-robot test. Referee input was real received state, but the external sender's origin was unidentified.

## Experiment families and changes exercised

| Stage | What was exercised | Evidence family |
|---|---|---|
| Isolated mock | Synthetic Wi-Fi/T4/W1/parser plumbing and viewer reconnects, before a target was soldered | Archived `8cd5305` mock JSON/reports; no physical RTT/SWD |
| Real SEGGER/BMD local memory | Actual SEGGER ring and BMD reader with an ESP32-local target callback; radio, parsing and no-viewer behavior | `blackmagic-radio`, `optimized-radio-selftest`, `optimized-v4-radio-selftest`, `release-v0.1.0-radio` |
| Baseline F407 | 128..8192-byte / 100-ms mixed sweeps at 100 kHz and 1 MHz requests; 1 KiB soak; 2/4/8/40 MHz-request bulk sweeps | `robot-rtt-*` |
| First optimized / rtt2 | Posted SWD AP-read pipeline, reduced transaction/idle overhead, larger bounded reads, 64 KiB ESP32 staging and retention/backpressure; 512-byte and 1 KiB target rings | `optimized-lean512-*`, `optimized-v2-*` |
| rtt3 | Reduced GPIO/SWD execution overhead; 256/512/1024-byte target-ring tradeoffs, 60-s load/operating-point trials and large-ring padding transfer | `optimized-v3-*` |
| rtt4 | Select the fast no-added-delay TAP loop when divider is zero, avoiding per-bit volatile delay-counter setup; repeat ring sizes, saturation, fixed producer rates and adaptive versus constant polling | `optimized-v4-*` |
| Intentional host stalls | Pause PC reads for 2 s at 32,000 and 96,000 B/s; measure finite-buffer survival, high water and backpressure | `optimized-v4-lean1k-pause-*` |
| Release regression / workflow | Unique AP and CCMP profile, two external RTT load levels, verified normal robot programming, debugger/UI and adapter reconnect | `release-v0.1.0*`, `vscode-panels-*` |

Variant names identify the recorded implementations, not a controlled single-variable causal study. No per-function profiler or wire-clock trace was captured, so observed speedups cannot be apportioned precisely between GPIO, protocol work, polling and RF/scheduling effects.

## All retained physical transfer results

Open a run's JSON for every raw counter. Full conditions, timing, error flags, per-phase results and both ESP32 transport snapshots follow below. Rows with the same rate or file-name variant are retained separately rather than silently deduplicated.

'''
    body = title + notes + overview(runs, '../')
    body += '## Reliability, producer cost and scheduling\n\n'
    body += table(['Run', 'Requested MHz', 'Ring B', 'Reject %', 'Accepted delivery %',
        'Producer elapsed %', 'Max producer ms', 'Max host gap ms', 'Stack free words', 'CRC / pattern / duplicate / partial B / discarded B / socket errors / pending B'],
        [[f"[{r['id']}](#"+r['id'].lower()+')', r['requested_swd_hz']/1e6, r['ring_bytes'],
          r['target_rejection_percent'], r['accepted_delivery_percent'], r['producer_elapsed_percent'],
          r['max_producer_ms'], r['max_host_gap_ms'], r['stack_free_words'],
          ' / '.join(cell(len(v) if isinstance(v,list) else v) for v in r['errors'].values())] for r in runs])
    body += '''## Target footprint and stream architecture

These are the final measured lean configurations from [the pinned summary](../evidence/optimized-rtt-summary.json), not a claim that every earlier ELF had the same footprint.

| Target ring B | Retained SEGGER flash B | SEGGER state/console RAM B | Record B | Stream RAM B |
|---:|---:|---:|---:|---:|
| 256 | 553 | 128 | 64 | 448 |
| 512 | 553 | 128 | 64 | 704 |
| 1024 | 553 | 128 | 64 | 1216 |

Stream RAM excludes alignment, benchmark counters (304 B), its 256-word/1 KiB task stack and TCB, producer code and shared C-library code. Test producer/task code was 824 flash bytes including measurement machinery; this is not a measured production SCV2 integration delta. Observed stack high-water space is not a safe minimum stack allocation recommendation.

The optimized ESP32 uses a 65,536-byte staging ring, 240 MHz CPU and 1 kHz FreeRTOS tick. A separate unpinned task sends raw TCP on port 19021 with TCP_NODELAY; RTT polling remains in the serialized GDB/SWD task, also without explicit core affinity. Explicit `WIFI_PS_NONE` was not implemented. The baseline used eight chunks of up to 1024 bytes and a 100-ms send deadline; later byte-ring/backpressure work preserved unsent data instead of disconnecting at that deadline. See [optimization analysis](optimized-rtt-2026-12-28.md).

## Local-memory and archived mock radio checks

These exercise Wi-Fi and parsing. They do not measure physical SWD extraction. The old no-viewer drop policy and later retained-delivery policy are both shown.

'''
    for p,d in radio:
        body += f'### {p.stem}\n\n{link(p)}\n\n'
        body += table(['KPI', 'Recorded result'], [[k,v] for k,v in d.items() if k not in ('gdb','adapter','status')])
        if 'adapter' in d: body += 'Adapter counters:\n\n'+table(['Counter','Value'], list(d['adapter'].items()))
        if 'gdb' in d:
            body += 'GDB/self-test replies (including the no-viewer outcome):\n\n'
            body += table(['Command','Reply / console'], [(k,v) for k,v in d['gdb'].items()])
        if 'status' in d: body += 'Pre-test status snapshot:\n\n'+table(['Field','Value'], list(d['status'].items()))
    body += '''## Build, hardware, network and debugger gates

| Gate | Recorded result | Evidence |
|---|---|---|
| Initial USB adapter connectivity | 433.3 Mb/s reported home-Wi-Fi link; bound HTTPS operation 188 ms / 557 bytes; receive/transmit packet errors 0/0. Link rate is not measured RTT bandwidth. | [Preflight](../evidence/hardware-connectivity-2026-12-27.json) |
| Initial SWD identification | Requested 100 kHz; one STM32F40x M4 target found over USB Wi-Fi source 192.168.4.2 | [Scan](../evidence/f407-swd-scan-2026-12-27.json) |
| Archived Arduino mock image | 779,824-byte application; flash hash verified; eight host tests passed. No real target/GDB/RTT extraction support. | [Firmware](../evidence/archive/8cd5305/evidence/firmware.json), [host tests](../evidence/archive/8cd5305/evidence/host-tests.txt) |
| First actual Black Magic + RTT image | 937,155 program bytes, 43,460 static-RAM bytes; app image 937,552 bytes; flash verified | [Build/flash identity](../evidence/blackmagic-firmware.json) |
| First guarded source-only build | 11/11 tests passed in 0.771 s after a 15.10-s cached build; pip/component fetching disabled | [Offline log](../evidence/offline-build.txt) |
| Original physical RTT parser stage | 15 host checks reported passed; source report retains baseline source/bench scope | [Baseline report](robot-rtt-bandwidth-2026-12-27.md) |
| Optimized host/native checks | Earlier 1/17 failure retained; final 18/18 passed, including posted reads, 1 KiB boundaries, injected faults, fallbacks, 100,000 randomized ring operations and 32-bit counter wrap | [Failure](../evidence/diagnostics/native-regression-failure.txt), [passing log](../evidence/diagnostics/optimized-offline-build-and-tests.txt) |
| Release guarded build | 18/18 passed in 7.296 s; probe RAM 112,148 B; program 966,763 B; app image 967,168 B; full image 1,032,704 B | [Build log](../evidence/diagnostics/release-offline-build-and-tests.txt), [flash log](logs/v0.1.0-esp32-flash.txt) |
| Normal robot Debug footprint | Text 162,008 B, data 772 B, BSS 118,944 B; flash text+data 162,780 B (linker usage includes small gaps) | [Baseline build report](robot-rtt-bandwidth-2026-12-27.md) |
| Release GDB workflow | Seven loadable sections matched; source breakpoint, step, watch, CPUID 0x410fc241, 168 MHz clock, software reset to main, attach without flash/reset and disconnect passed; zero failed DAP responses | [Release summary](../evidence/release-v0.1.0.json), [complete GDB/DAP logs](logs/v0.1.0-vscode-gdb.txt) |
| USB Wi-Fi stickiness | Seven other profiles manual; 12-s probe reset caused no home fallback; automatic reconnect 13.204 s; GDB source 192.168.4.2, internet source 192.168.1.3 | [Network regression](../evidence/release-v0.1.0-wifi.json) |
| Basic debugging panels | 12/12 live watches valid; seven empty provider views hidden; 168 MHz, 13 tasks, 25,944 B free target RTOS heap | [Panel evidence](../evidence/vscode-panels-2026-12-28.json) |
| Host FreeRTOS view | User-supplied final screenshot shows 13 tasks and partial stack metadata. `???` fields are unmeasured; no separate timing trial was recorded. | [Screenshot](images/vscode-final-debug-setup.png) |

Final release full-image SHA256: `cc48dc86cdb4e302a266f786feefc5782541c59160ac9a5bdc691ba791d4fc33`; application SHA256: `4746a1733556837bc2cfba6a609fec58d377a5554bf45c004206668d607d46b9`. Final optimized pre-release rebuild matched the flashed image according to [its summary](../evidence/optimized-rtt-summary.json). Build durations have different cache states and must not be treated as an optimization speedup.

## Failures and incomplete trials

The [failure ledger](experiment-failures.md) retains hardware/download, Wi-Fi/profile, mock-send, build/offline, native-regression, collector, TCP-loss, missing-symbol, offer-rejection, buffering, GDB command/memory-policy, DAP harness, packaging, UI and publication failures. Not every failed attempt produced a complete performance JSON; those remain N/R rather than being assigned a successful rate.

'''
    for p in orphan:
        body += f'- {link(p)}: incomplete trial; no paired KPI JSON. The retained smoke log ends on an unknown-type GDB error before target parameters could be set.\n'
    body += '\n## Per-run conditions and complete KPIs\n\n'
    for r,(p,d) in zip(runs,stress):
        body += f"### {r['id']}\n\n<details>\n<summary>{p.stem} — {r['verdict']}</summary>\n\n"
        body += f"Source: {link(p)}"
        if r['log']: body += f"; [GDB transcript](../{r['log']})"
        body += '\n\nDerived counters/outcome (raw partial rates retained even for FAIL):\n\n'
        body += table(['KPI','Value'], [(k,v) for k,v in r.items() if k not in ('source','log','errors')])
        body += 'Recorded run fields (N/R fields are absent in the original file):\n\n'
        keys = ['requested_swd_hz','phase_ms','batch_ms','frames_per_batch','poll_min_ms','poll_max_ms',
            'host_read_pauses','elapsed_s','elf_sha256','interface','source_ip','received_tcp_bytes','frames',
            'drain_inclusive_goodput_bytes_s','variable_payload_bytes_s','producer_elapsed_cycles',
            'producer_elapsed_percent','stack_free_words','referee_input_observed','integrity_passed',*r['errors']]
        body += table(['Field','Recorded value'], [(k,d.get(k)) for k in keys])
        body += 'Active phases; unused zero-counter phases remain in the source JSON:\n\n'
        fields = ['phase','frame_bytes','start_ms','end_ms','attempts','accepted','rejected','offered_bytes',
                  'accepted_bytes','received','received_bytes','missing_accepted','offered_bytes_s',
                  'max_cycles','max_producer_ms','median_arrival_gap_ms','max_arrival_gap_ms']
        body += table(fields, [[phase.get(k) for k in fields] for phase in active(d)])
        snapshots = d.get('transport_snapshots', [])
        if snapshots:
            body += 'ESP32 transport snapshots (counters/high water/minimum heap are since boot):\n\n'
            fields = sorted(set().union(*(s.keys() for s in snapshots)))
            body += table(['Snapshot',*fields], [[i,*[s.get(k) for k in fields]] for i,s in enumerate(snapshots)])
            deltas = {k:snapshots[-1][k]-snapshots[0][k] for k in
                      ('queued','sent','rejected','stalls','connections')
                      if k in snapshots[0] and k in snapshots[-1]}
            body += 'Run deltas:\n\n'+table(['Counter','Delta'], list(deltas.items()))
        else: body += 'ESP32 occupancy/heap/stall snapshots: N/R.\n\n'
        body += '</details>\n\n'
    body += '## Source-artifact coverage\n\n'
    body += table(['Source JSON','Classification'], [(f'[{p}]({"../"+p})',kind) for p,kind in classification.items()])
    body += ('Additional negative/build logs are under [evidence/diagnostics](../evidence/diagnostics); '
             'archived mock reports/tests under [evidence/archive/8cd5305](../evidence/archive/8cd5305). '
             'Original higher-level narratives remain linked from the README.\n')
    block = ('<!-- Generated by scripts/document-experiments.py; do not hand-edit this block. -->\n\n'
        f"All **{len(stress)} retained physical transfer runs**, including the collector/socket failures, "
        'are listed below. **OVERLOAD** means accepted data arrived intact but target offers were skipped; '
        '**FAIL** means the stored result includes a collector/transport/integrity error. '
        'A failed run does not qualify as a throughput maximum. N/R means not recorded.\n\n'
        '<details>\n<summary>Every retained physical transfer result, including intermediate variants and failures</summary>\n\n'
        +overview(runs, '')+'</details>\n\n'
        'The [complete KPI ledger](docs/experiments.md) adds exact SWD/poll/batch settings, per-phase timing, '
        'payload rates, rejection/delivery percentages, CRC/padding/duplicate/partial/socket errors, '
        'backlog, producer cost, stack headroom, ESP32 staging/stall/heap counters, flash rates and source identities. '
        'It also includes all local-memory/mock radio, hardware, build, debugger and Wi-Fi checks. '
        'The [failure ledger](docs/experiment-failures.md) documents incomplete/setup attempts and fixes; '
        '[machine-readable results](evidence/experiments-index.json) classify every source JSON.\n')
    readme_path = ROOT/'README.md'
    readme = readme_path.read_text()
    assert readme.count(START)==readme.count(END)==1, 'README experiment markers missing'
    before,rest=readme.split(START);_,after=rest.split(END)
    new_readme=before+START+'\n'+block+END+after
    outputs = {OUTPUT:body, CATALOG:json.dumps(catalog,indent=2)+'\n', readme_path:new_readme}
    for path,text in outputs.items():
        if args.check:
            assert path.exists() and path.read_text()==text, f'Stale generated file: {path}'
        else: path.write_text(text,newline='\n')
    print(f"{'Checked' if args.check else 'Documented'} {len(runs)} transfers, {len(radio)} radio trials, "
          f"{len(orphan)} incomplete log and {len(source)} source JSON artifacts; outcomes {dict(Counter(r['verdict'] for r in runs))}")

if __name__ == '__main__': main()
