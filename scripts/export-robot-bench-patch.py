"""Export the standalone robot bench and VS Code setup for offline reproduction."""
import difflib
import hashlib
import json
from pathlib import Path
import subprocess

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
    patch=subprocess.check_output(['git','diff','--',*TRACKED],cwd=ROBOT,text=True)
    for name in ADDED:
        if subprocess.run(['git','ls-files','--error-unmatch',name],cwd=ROBOT,
                          stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL).returncode==0:
            raise SystemExit('Expected an untracked added bench file: '+name)
        patch+=f'diff --git a/{name} b/{name}\nnew file mode 100644\n'
        patch+=''.join(difflib.unified_diff([], (ROBOT/name).read_text().splitlines(keepends=True),
                                           fromfile='/dev/null',tofile='b/'+name))
    output=ROOT/'integration/robot-firmware-rtt.patch'
    output.write_text(patch,newline='\n')
    manifest=dict(base_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROBOT,text=True).strip(),
        patch_sha256=hashlib.sha256(output.read_bytes()).hexdigest(),
        files={name:hashlib.sha256((ROBOT/name).read_bytes()).hexdigest() for name in (*TRACKED,*ADDED)},
        apply='From the robot_firmware base commit, git apply path/to/wireless-debug/integration/robot-firmware-rtt.patch')
    (ROOT/'integration/robot-firmware-bench.json').write_text(json.dumps(manifest,indent=2)+'\n')
    # A dry run against the unchanged index checks the clean-base application.
    subprocess.run(['git','apply','--cached','--check',str(output)],cwd=ROBOT,check=True)
    print('Exported and dry-run checked robot benchmark and VS Code patch')


if __name__=='__main__':main()
