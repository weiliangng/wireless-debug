import argparse
import json
import time
from .adapter import W1Adapter

def main():
    p = argparse.ArgumentParser(description='RTT raw CSV to SCV2 W1 dashboard TCP')
    p.add_argument('--source', default='127.0.0.1')
    p.add_argument('--source-port', type=int, default=19021)
    p.add_argument('--source-ip')
    p.add_argument('--interface-index', type=int)
    p.add_argument('--listen', default='127.0.0.1')
    p.add_argument('--port', type=int, default=8881)
    a = p.parse_args()
    with W1Adapter(a.source,a.source_port,a.listen,a.port,
                   source_bind_host=a.source_ip, source_interface_index=a.interface_index) as adapter:
        print('Dashboard Wi-Fi TCP endpoint %s:%d' % (a.listen,a.port), flush=True)
        try:
            while True:
                time.sleep(5)
                print(json.dumps(adapter.stats.snapshot()), flush=True)
        except KeyboardInterrupt:
            pass

if __name__ == '__main__':
    main()
