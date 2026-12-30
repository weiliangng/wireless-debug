# Integration validation and checkpoint

This consolidates the later SCV2/IDE work from the chat. The generated
[experiment ledger](experiments.md) retains all 32 earlier physical transfer
captures, intermediate variants, historical radio checks and their KPI fields.
Results below have different scopes and are not additional peak-bandwidth runs.

## Physical results already recorded

| Check | Observed result / evidence |
| --- | --- |
| SCV2 application flash | 110,468-byte image; eight ELF load sections matched, 12 KiB journal/calibration preserved, all six option words unchanged; [reflash record](../evidence/scv2-wireless-reflash-2026-12-30.json) |
| SCV2 ELF symbols | Host MinSizeRel retains -Oz/-g/LTO; 848 pre-existing function/object addresses/sizes and section layouts checked for one-time symbol reconstruction; optimized locals/unwinding still limited |
| Actual VS Code full launch | Guarded build/backup/program/readback, initial frame Reset_Handler at 0x08014F50, all 14 configured watches typed and valid; [IDE record](../evidence/scv2-vscode-2026-12-30.json) |
| IDE Restart / instruction step | Reset_Handler 0x08014F50 → 0x08014F52; DEMCR 0x01000400, DHCSR 0x00030003; Continue initialized six tasks and tick count 1216 at the check |
| GDB / dashboard ownership | Command and recovery buttons disabled while GDB connected; telemetry paused at stops, resumed after Continue |
| Closing GDB / actual CLI UI | Both controls unlocked; real dashboard showed complete 507-character help reply while telemetry continued; helper replies array did not observe it, so actual UI text was read instead |
| Late steady snapshot | Probe transmitted-byte counter 541,843,064, RTT errors 0, two telemetry connections and one earlier stalled disconnect; fresh sample age 0.076 s. This is a snapshot, not a zero-gap or latency benchmark |
| Manual Reset & Run | Completion 0.511/0.533 s, new-boot T4 1.533/1.539 s; 8,692 captured measurements, zero decode errors across deliberate resets; [recovery record](../evidence/swd-recovery-2026-12-30.json) |
| Auto4 steady GDB coexistence | 3,714 T4 / 37.909 s, 999,643 transmitted bytes; zero missing/decode/RTT errors; CLI locked |
| Auto4 standalone CLI + stream | 45/45 checked replies; 5,898 T4 over steady 60 s; zero gaps/decode errors; command median/p95/max 95/1,278.3/1,329.9 ms |
| Auto4 handover loss | 152 samples on attach and 103 on GDB connection close; retained as losses, not a claim of seamless capture |
| Non-reading viewer | Stalled-peer eviction/replacement tested; quiet debugger halts did not evict the healthy idle connection |
| Old target application comparison | Old firmware was restored and later replaced with latest through Wi-Fi; see [compatibility/diagnosis record](../evidence/scv2-old-firmware-compat-2026-12-30.json). No demonstrated old-firmware-induced ESP32 incompatibility or measured power diagnosis follows |

The [complete successful SCV2 programming transcript](logs/scv2-vscode-flash-2026-12-30.txt)
is retained alongside the byte/option preservation manifest in the IDE record.
The full [coexistence and fault matrix](rtt-coexistence-2026-12-30.md) retains
target-reset, probe-reboot, halted-core, abnormal-GDB-cleanup, stale-viewer,
command-takeover and unqualified physical hot-plug cases. Full CLI framing,
corrupt/truncated/oversized requests and the earlier target stack margins are
in [CLI validation](scv2-rtt-cli-2026-12-28.md).

## Failures and corrections retained

| Failure / observation | Correction or remaining boundary |
| --- | --- |
| Windows backslashes in GDB source path were interpreted by MI | Workspace-relative forward-slash source path; failed before flash |
| Quoted GDB logging filename became literal quotes on Windows | Unquoted workspace-relative filenames; host GDB smoke test |
| starti generated asynchronous running/stopped events during IDE startup | Synchronous Black Magic vRun reset, register/frame/data-cache flush and reset-vector PC guard; actual launch/Restart/step passed |
| Toggling mi-async on an attached inferior failed despite a stopped thread report | Removed toggling entirely; normal asynchronous debugging retained |
| xFreeBytesRemaining unavailable on SCV2 | Static allocation has no such heap counter; final list uses records_dropped; remove an old persisted entry manually |
| Native validator mistook a dummy stack frame for a real stop | Explicit Pause and rejection of Cortex-Debug dummy frames |
| Restart DAP request did not return a success response in this extension version | Validation observes subsequent stopped frames rather than awaiting that response |
| Raw debug-register reads blocked by GDB memory-map policy | Final IDE profile uses mem inaccessible-by-default off; deliberate DEMCR/DHCSR reads passed |
| USB adapter stopped scanning while internal Wi-Fi saw AP | Moving to laptop USB port restored it without driver installation/reboot; restart request had been denied by Windows permissions; root cause not isolated |
| Intermittent SWD access | User identified shorting leads; earlier two-ESP32/shared-rail observations did not establish a power fault |
| Stale generated source reused in incremental build | Pre-build overlay regeneration and stale-file regression test |
| Stale/non-reading viewer blocked replacement | Keepalives and bounded stalled-send eviction; finite data retention remains |
| 460800 ESP upload failed before writing | Project upload speed 115200; later write hash verified |

Initial local-memory/mock results are not reclassified as physical SWD. Maximum
F407 RFL1 useful-value bytes are not the same as bulk padding bytes or SCV2
application output. Snapshot read counters, GUI redraw and connected graph
segments are not proofs of synchronized one-way latency or complete delivery.

## Documentation checkpoint software checks

This checkpoint performs software validation only: no new target/probe flash,
power toggle, hot-plug experiment or Live Watch implementation.

- ESP32 source built offline with the pinned cache: linked flash **976,655 B**,
  static RAM **123,268 B**; **21 probe host/native tests passed**.
  [Build and test transcript](logs/checkpoint-offline-build.txt).
- F407 **Debug** and isolated **RTTLean1K** configure/build passed (no work to do).
- SCV2 **MinSizeRel** configure/build passed, three backup-store and six flash-
  guard tests passed. Native real-SEGGER tests passed paired bytes, whole-batch
  drops, wraparound/recovery and CLI CRC/max-frame/corrupt/truncated/bounds checks.
  Unchanged vendor C produces host size-conversion warnings; vendor whitespace
  is preserved rather than cosmetically rewriting the source snapshot.
- Dashboard probe-only snapshot: **109 tests**, source self-test, headless UI
  smoke, Windows executable build and packaged self-test all passed. Unrelated
  Energy Observer changes remain in the original working tree; the validation
  package does not replace the installed app and is not committed. Two initial
  test failures were tab expectations from the excluded feature; the final suite
  uses the matching probe-only tests. Details and package hash are recorded in
  [checkpoint-validation.json](../evidence/checkpoint-validation.json).
- Generated experiment catalog is checked independently of the curated README.
  Local documentation links, JSON and all six copied image hashes are checked.

## Images

Six user-supplied pictures illustrate: ESP32 harness, F407 SWD installation,
SCV2 installation, F407 paused debugging, SCV2 paused/SVD debugging, and SCV2 RTT
dashboard graphs. They are copied without pixel modifications. See
[image source/hash manifest](images/sources.json). Photographs are not measured
pinout/power qualifications; screenshots are not new performance tests.
