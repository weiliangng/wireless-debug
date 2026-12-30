# Third-party source provenance

Both source trees are ordinary Git-tracked files. Building never downloads them.

- `vendor/esp32_blackmagic` comes from Ebiroll/esp32_blackmagic commit
  `dfa618d7b5d6643f934a917fb210e18aa730c745`. Existing notices are retained.
  Wireless Debug changes `main/CMakeLists.txt`, `main/main.c`, and
  `main/platform.c` to build/start the RTT backend and register the local-memory
  bench command. `COPYING` supplies the GPLv3 text referenced by source headers.
  Individual files also carry other notices, including MIT for the RTT engine.
- `vendor/segger-rtt` is the complete SEGGERMicro/RTT source tree at tag
  `V8.58.0`, commit `4d8feab3150f86f37a9d323ddc88d6cdf5673072`.
  The original `LICENSE.md`, source notices and configuration examples remain
  intact. The source files are unchanged. The project supplies a separate
  bench configuration in `firmware/blackmagic/backend/SEGGER_RTT_Conf.h`.
- `vendor/scv2-dashboard-contract` snapshots the user's production parser source
  from the sibling dashboard. `snapshot.json` records hashes and the base Git
  commit. The checkout had local modifications, so the file hashes identify the
  exact contract used. Offline tests execute the original parser definitions
  through AST selection without importing GUI modules.
- Build tools are external prerequisites. Their tested versions are recorded in
  build-tools.lock.json. No compiler, SDK or Python runtime binary is vendored.
  The binary also incorporates [ESP-IDF v5.5.3](https://github.com/espressif/esp-idf/tree/v5.5.3)
  and its components; the release bundle includes its top-level license.

The release's generated compilation overlays also modify Wi-Fi AP identity and
select CCMP explicitly. `scripts/prepare-blackmagic.py` produces these files from
the hash-checked source tree; it does not rewrite the vendored files. The release
bundle retains GPLv3 and SEGGER notices, and its matching source is the public
Git tag linked from the release.

The local-memory bench compiles SEGGER's actual C implementation and the SCV2
sink with the ESP32 compiler. That isolated test is not an ARM/SWD test. The
subsequent physical F407 benchmark and SCV2 telemetry/full-CLI integration are
tracked in their related target repositories, with separate build/flash and
runtime evidence. See docs/related-repositories.md and docs/validation-2026-12-30.md.
