"""Start a synthetic-only beta backend on loopback; no proxy or deployment."""
import argparse
from contextlib import contextmanager
from tempfile import TemporaryDirectory
from pathlib import Path

from alpha_launch import prepare_demo,CORPUS_ID
from aha_web import make_server
from private_beta_access import PrivateBetaAccess


@contextmanager
def launch(config,port=8765,*,confirm_private_proxy=False):
    if confirm_private_proxy is not True:
        raise ValueError("Explicit private HTTPS proxy acknowledgement required")
    if type(port) is not int or not 0<=port<=65535:
        raise ValueError("Invalid local port")
    access=PrivateBetaAccess.load(config)
    with TemporaryDirectory(prefix="aha-private-beta-") as work:
        root=prepare_demo(work)
        with make_server(root,CORPUS_ID,allow_demo=True,port=port,beta_access=access) as server:
            if server.server_address[0]!="127.0.0.1":
                raise ValueError("Backend must bind only to loopback")
            yield server


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("config",type=Path)
    p.add_argument("--port",type=int,default=8765)
    p.add_argument("--confirm-private-proxy",action="store_true",
                   help="Acknowledge separate operator-controlled HTTPS/private-network requirements")
    a=p.parse_args()
    try:
        with launch(a.config,a.port,confirm_private_proxy=a.confirm_private_proxy) as server:
            print(f"Synthetic beta backend: 127.0.0.1:{server.server_port}. External access not verified.",flush=True)
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                pass
    except Exception as exc:
        p.exit(1,"Private beta launch blocked: "+type(exc).__name__+"\n")


if __name__=="__main__":
    main()
