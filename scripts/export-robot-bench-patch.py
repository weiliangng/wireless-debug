"""Export the standalone robot bench and VS Code setup for offline reproduction."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile

ROOT=Path(__file__).resolve().parents[1]
ROBOT=ROOT.parent/'robot_firmware'
TRACKED=('.gitignore','CMakeLists.txt','CMakePresets.json',
         'Core/Tasks/Src/master_task.c','Core/Src/freertos.c')
ADDED=('Core/Bench/SEGGER_RTT_Conf.h','Core/Bench/STM32F407IGHX_RTT.ld',
       'Core/Bench/wireless_rtt_stress.c','Core/Bench/wireless_rtt_lean.c',
       'docs/WIRELESS_RTT_BENCH.md', 'docs/VSCODE_WIRELESS_DEBUG.md',
       '.vscode/launch.json', '.vscode/tasks.json', '.vscode/settings.json',
       '.vscode/extensions.json', 'tools/connect-wireless-probe.ps1')


def main():
    metadata=ROOT/'integration/robot-firmware-bench.json'
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base',default=json.loads(metadata.read_text(encoding='utf-8'))['base_commit'])
    args=parser.parse_args()
    # The bench is now committed. Diff against its recorded pre-integration
    # base, rather than assuming all added files are still untracked.
    patch=subprocess.check_output(['git','diff',args.base,'--',*TRACKED,*ADDED],cwd=ROBOT)
    if not patch:raise SystemExit('No benchmark/setup changes relative to base')
    output=ROOT/'integration/robot-firmware-rtt.patch'
    output.write_bytes(patch)
    manifest=dict(base_commit=args.base,
        source_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROBOT,text=True).strip(),
        patch_sha256=hashlib.sha256(output.read_bytes()).hexdigest(),
        files={name:hashlib.sha256((ROBOT/name).read_bytes()).hexdigest() for name in (*TRACKED,*ADDED)},
        apply='From the robot_firmware base commit, git apply path/to/wireless-debug/integration/robot-firmware-rtt.patch')
    metadata.write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')
    # A separate temporary index checks the clean base without changing the
    # owner's real index or the already integrated working tree.
    with tempfile.TemporaryDirectory(prefix='wd-bench-index-') as temporary:
        env=dict(os.environ,GIT_INDEX_FILE=str(Path(temporary)/'index'))
        subprocess.run(['git','read-tree',args.base],cwd=ROBOT,env=env,check=True)
        subprocess.run(['git','apply','--cached','--check',str(output)],cwd=ROBOT,env=env,check=True)
    print('Exported and dry-run checked robot benchmark and VS Code patch')


if __name__=='__main__':main()
