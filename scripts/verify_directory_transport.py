"""Safe offline readiness check: does not resolve DNS, connect or inspect webpage data."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.web_sources.directory_policy import load_policy
from src.web_sources.directory_verification import LOCAL_GRANT, implementation_binding


def main():
    policy = load_policy()
    print('Single-directory local configuration: valid (hostname/path not displayed)')
    print('Retrieval activation:', 'ENABLED: requires exact owner grant' if policy.enabled else 'DISABLED')
    print('Owner grant file present:',LOCAL_GRANT.exists())
    print('Transport code binding:',implementation_binding())
    print('Offline check only: no DNS, HTTP, AI or authorization writes.')
    return 0


if __name__=='__main__':
    raise SystemExit(main())
