"""Refresh generated sources even when PlatformIO reuses its CMake code model."""
import importlib.util
from pathlib import Path

Import('env')
project = Path(env.subst('$PROJECT_DIR'))
root = project.parents[1]
build = Path(env.subst('$BUILD_DIR'))
if not build.is_absolute(): build = project/build
spec = importlib.util.spec_from_file_location('wd_prepare', root/'scripts/prepare-blackmagic.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
module.generate(build/'esp-idf/main/wd-generated')
