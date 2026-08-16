"""Runner: qoder account batch via qoder-creator (YYDS mail + auto-claim)."""
import asyncio
import os
import sys

sys.path.insert(0, "/tmp/qoder-creator")
sys.path.insert(0, "/home/ubuntu/VansRouter/scripts/python")

# YYDS config
os.environ["YYDS_API_KEY"] = open("/tmp/yyds_key2.txt").read().strip()
os.environ["YYDS_DOMAIN"] = "valerius.biz.id"

from src.signup import SignupManager
from src.utils import setup_logging


async def main():
    setup_logging()
    count = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    # Proxy WARP utk browser (HTTP proxy)
    warp_proxy = {"server": "http://127.0.0.1:40000"}
    manager = SignupManager(proxy_pool=None, headless=True)
    results = []
    for i in range(count):
        print(f"\n=== Account {i+1}/{count} ===")
        r = await manager.create_account(i + 1, proxy=warp_proxy)
        if r:
            results.append(r)
            print(f"  -> email={r.get('email')} pat_valid={r.get('pat_valid')} claims={len(r.get('claims') or [])}")
        await asyncio.sleep(3)
    ok = [r for r in results if r and r.get("pat_valid")]
    print(f"\nDONE: {len(ok)}/{count} valid PAT")
    print(f"Saved: {results}")


if __name__ == "__main__":
    asyncio.run(main())
