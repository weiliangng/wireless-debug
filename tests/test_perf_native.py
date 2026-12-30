import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
import importlib.util
import runpy

ROOT = Path(__file__).resolve().parents[1]


class PerformanceCode(unittest.TestCase):
    def test_platformio_prebuild_replaces_stale_overlay(self):
        with tempfile.TemporaryDirectory() as directory:
            generated=Path(directory)/'esp-idf/main/wd-generated/gdb_if.c'
            generated.parent.mkdir(parents=True)
            generated.write_text('old cached generated source')
            class Environment:
                def subst(self, key):
                    return str(ROOT/'firmware/blackmagic') if key=='$PROJECT_DIR' else directory
            runpy.run_path(str(ROOT/'scripts/platformio-overlays.py'),
                          init_globals={'Import':lambda name:None,'env':Environment()})
            current=generated.read_text()
            self.assertIn('char wd_gdb_getchar_idle(void)', current)
            # Connection acceptance preserves a healthy memory AP. Only an
            # actual scan/disconnect invalidates it, avoiding a GDB handshake gap.
            accept=current[current.index('static void gdb_if_accept'):current.index('static void gdb_if_disconnect')]
            self.assertNotIn('wd_rtt_gdb_changed()', accept)

    def test_overlay_generation_keeps_vendor_sources(self):
        spec = importlib.util.spec_from_file_location('prepare_bmd', ROOT/'scripts/prepare-blackmagic.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as directory:
            files = module.generate(Path(directory))
            self.assertEqual(set(files), {'platform.c', 'swdptap.c', 'rtt.c', 'main.c', 'wifi.c',
                                         'gdb_if.c', 'gdb_main.c', 'gdb_packet.c', 'target/adiv5.c', 'target/adiv5_swd.c', 'target/cortexm.c'})
            self.assertIn('wd_probe_cpu_observed_for(target, reason', files['target/cortexm.c'])
            self.assertIn('esp_read_mac(wd_ap_mac, ESP_MAC_WIFI_SOFTAP)', files['wifi.c'])
            self.assertIn('.pairwise_cipher = WIFI_CIPHER_TYPE_CCMP', files['wifi.c'])
            self.assertEqual(files, module.generate(Path(directory)))
            with self.assertRaises(ValueError):
                module.replace_once('changed source', 'missing anchor', 'replacement')

    def test_native_pipeline_and_buffer(self):
        self.compile_and_run('native_perf.c', 'PASS posted SWD reads')

    def test_autonomous_service_with_debugger(self):
        self.compile_and_run('native_rtt_service.c', 'PASS autonomous RTT')

    def test_explicit_recovery_guards(self):
        self.compile_and_run('native_recovery.c','PASS recovery:')

    def compile_and_run(self, filename, expected):
        vcvars = Path(r'C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat')
        compiler = shutil.which('cc') or shutil.which('gcc') or shutil.which('clang')
        with tempfile.TemporaryDirectory(prefix='wd-native-') as directory:
            exe = Path(directory)/('perf.exe' if os.name == 'nt' else 'perf')
            source = ROOT/'tests'/filename
            if os.name == 'nt' and vcvars.exists():
                batch = Path(directory)/'compile.cmd'
                batch.write_text(f'@echo off\ncall "{vcvars}" >nul\nif errorlevel 1 exit /b %errorlevel%\n'
                    f'cl /nologo /W4 /WX /std:c11 /O2 "{source}" /Fe:"{exe}" /Fo:"{Path(directory)/"perf.obj"}"\n')
                result = subprocess.run(['cmd', '/d', '/c', str(batch)], cwd=directory,
                                        capture_output=True, text=True, timeout=60)
            elif compiler:
                result = subprocess.run([compiler, '-std=c11', '-Wall', '-Wextra', '-Werror', '-O2',
                                         str(source), '-o', str(exe)], capture_output=True, text=True, timeout=60)
            else:
                self.skipTest('A native C compiler is needed for the posted-read and ring tests')
            self.assertEqual(result.returncode, 0, result.stdout+result.stderr)
            result = subprocess.run([str(exe)], capture_output=True, text=True, timeout=20)
            self.assertEqual(result.returncode, 0, result.stdout+result.stderr)
            self.assertIn(expected, result.stdout)
