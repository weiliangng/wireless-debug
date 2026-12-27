"""Generate synthetic T4 using the vendored production dashboard contract."""
import pathlib
import sys

sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'host'))
from wireless_debug import dashboard_contract as dashboard
root = pathlib.Path(__file__).resolve().parents[1]
sample = dashboard.demo_sample(1)
record = 'T4,'+','.join(str(sample.get(field.name,0)) for field in dashboard.T4_FIELDS)
assert dashboard.parse_t1(record)
(root/'fixtures'/'synthetic-t4.csv').write_text(record+'\n',encoding='ascii')
(root/'firmware'/'blackmagic'/'backend'/'test_fixture.h').write_text('#pragma once\n// SYNTHETIC TEST TELEMETRY, never target data.\nstatic const char TEST_RECORD[] = "'+record+'\\n";\n',encoding='ascii')
print('Generated validated synthetic T4, %d bytes' % (len(record)+1))
