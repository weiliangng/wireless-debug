"""Generate synthetic T4 using the actual sibling dashboard field order."""
import argparse
import pathlib
import sys

p = argparse.ArgumentParser()
p.add_argument('--dashboard',type=pathlib.Path,default=pathlib.Path(__file__).resolve().parents[2]/'scv2-dashboard')
a = p.parse_args()
sys.path.insert(0,str(a.dashboard/'src'))
import scv2_dashboard as dashboard
root = pathlib.Path(__file__).resolve().parents[1]
sample = dashboard.demo_sample(1)
record = 'T4,'+','.join(str(sample.get(field.name,0)) for field in dashboard.T4_FIELDS)
assert dashboard.parse_t1(record)
(root/'fixtures'/'synthetic-t4.csv').write_text(record+'\n',encoding='ascii')
(root/'src'/'fixture.h').write_text('#pragma once\n// SYNTHETIC TEST TELEMETRY, never target data.\nstatic const char TEST_RECORD[] = "'+record+'\\n";\n',encoding='ascii')
print('Generated validated synthetic T4, %d bytes' % (len(record)+1))
