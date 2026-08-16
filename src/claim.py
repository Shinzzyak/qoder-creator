"""
Qoder Creator - Auto Claim
Cek eligibility + claim semua aktivitas gratis (qwen38_800, qwen38_2000, dst).
Setelah signup selesai, PAT langsung dipakai utk claim.
"""

import json
import urllib.error
import urllib.request
from typing import Dict, List, Optional

from .config import QODER_OPENAPI
from .utils import write_log


class ClaimManager:
    """Auto-claim gratis Qoder via PAT/device token."""

    def __init__(self, token: str = None):
        self.token = token or ""

    def set_token(self, token: str):
        self.token = token

    def _request(self, method: str, path: str, body: dict = None) -> dict:
        url = f"{QODER_OPENAPI}{path}"
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(
            url,
            data=data,
            headers={
                "Authorization": f"Bearer {self.token}",
                "Content-Type": "application/json",
                "Accept": "application/json",
                "User-Agent": "qodercli/1.1.14",
            },
            method=method,
        )
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                return json.loads(resp.read().decode())
        except urllib.error.HTTPError as e:
            try:
                body = e.read().decode()[:200]
            except Exception:
                body = ""
            return {"_http_error": e.code, "_body": body}
        except Exception as e:
            return {"_error": str(e)[:150]}

    def eligibility(self) -> List[Dict]:
        """List semua aktivitas + status claim."""
        r = self._request("GET", "/api/v2/activity/claim/eligibility")
        return r.get("data", [])

    def claim(self, activity_id: str) -> Dict:
        """Claim satu aktivitas."""
        return self._request(
            "POST", f"/api/v2/activity/claim?activityId={activity_id}"
        )

    def claim_all(self) -> List[Dict]:
        """Claim semua aktivitas yang bisa di-claim. Return hasil per aktivitas."""
        results = []
        activities = self.eligibility()
        if not activities:
            write_log("No activities found for claim", "WARNING")
            return results

        for act in activities:
            aid = act.get("activityId", "")
            can = act.get("canClaim", False)
            claimed = act.get("claimed", False)
            reason = act.get("reason", "")
            if claimed:
                results.append({"activityId": aid, "status": "already_claimed"})
                continue
            if not can:
                write_log(f"Claim {aid}: not eligible ({reason})", "INFO")
                results.append({"activityId": aid, "status": "not_eligible", "reason": reason})
                continue

            r = self.claim(aid)
            ok = r.get("code") == 0 or r.get("success") is True
            status = "claimed" if ok else f"failed: {json.dumps(r)[:120]}"
            write_log(f"Claim {aid}: {status}", "SUCCESS" if ok else "ERROR")
            results.append({"activityId": aid, "status": status})

        return results
