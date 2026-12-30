# Related repository checkpoints

The probe repository owns ESP32 firmware, source pins, generic host tools,
integration templates, documentation and experiment evidence. Target application
changes and the desktop application stay in their own repositories.

The local working layout used in this chat is:

```text
GitHub/
  wireless-debug/   ESP32 probe, pinned SEGGER/BMD, documentation and benchmarks
  robot_firmware/   F407 normal firmware and opt-in isolated RTT benchmark
  scv2/             G431 telemetry mirror, RTT CLI, provisioning and IDE guards
  scv2-dashboard/   raw RTT transport, checked CLI, ownership and manual recovery
```

These revision references identify the matching local checkpoint commits.
The commits are local; they must be
pushed to the respective remotes before commit URLs can be resolved online.

| Repository | Local checkpoint | Contents |
| --- | --- | --- |
| [robot_firmware](https://github.com/nuscaliburrobotics/robot_firmware/tree/d356a5e06a95839c139d4d7578434cb4ae3076fa) | `d356a5e06a95839c139d4d7578434cb4ae3076fa` | F407 wireless IDE setup and isolated RTT benchmark |
| [scv2](https://github.com/weiliangng/scv2/tree/67ec8ddcd30d5980dce1d37271e327d83a0ee2e1) | `67ec8ddcd30d5980dce1d37271e327d83a0ee2e1` | G431 RTT/CLI, provisioning guards and VS Code integration |
| [scv2-dashboard](https://github.com/weiliangng/scv2-dashboard/tree/5a0ca66a4b35fbb586c8d690748f1020ce034c39) | `5a0ca66a4b35fbb586c8d690748f1020ce034c39` | Raw RTT, checked CLI, ownership status and explicit recovery |

The F407 benchmark deliberately references the sibling wireless-debug SEGGER
source path through WIRELESS_DEBUG_ROOT. Override that CMake path when using a
different layout. The normal robot Debug application remains independent of the
opt-in RTT benchmark. SCV2 includes its own pinned SEGGER source copy and can
build independently of a sibling checkout.

Offline prerequisites are repository-specific: the ESP32 uses the pinned
PlatformIO/IDF cache, STM32 targets use installed CubeCLT/CMake/Ninja and Arm GCC,
and dashboard tests/packaging need its existing Python/Qt environment. Toolchains,
virtual environments and output binaries are not committed.

Unrelated Energy Observer edits in the dashboard working tree are deliberately
excluded from the probe checkpoint and retained in place. The staged dashboard
source is tested/exported separately so it does not silently depend on those edits.
No source/hardware migration or new live-expression feature is part of these commits.
