"""Local raw RTT stream simulator. Does not emulate a debug probe."""
import argparse
import pathlib
import socket
import time

p=argparse.ArgumentParser()
p.add_argument('--port',type=int,default=19021)
a=p.parse_args()
record=(pathlib.Path(__file__).resolve().parents[1]/'fixtures'/'synthetic-t4.csv').read_bytes()
with socket.create_server(('127.0.0.1',a.port)) as server:
    print('MOCK RTT source on loopback port',a.port,flush=True)
    while True:
        client,_=server.accept()
        with client:
            try:
                while True:
                    client.sendall(record)
                    time.sleep(.1)
            except OSError:
                pass
