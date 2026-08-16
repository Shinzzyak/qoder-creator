"""
Qoder Creator - YYDS Mail Client (thin wrapper atas qoderreg._yyds)
Self-hosted temp mail via YYDS (maliapi.215.im) — menggantikan Tempik.
"""

import asyncio
import os
from typing import Any, Dict, List, Optional

from .utils import write_log

YYDS_BASE = os.getenv("YYDS_BASE", "https://maliapi.215.im/v1")
YYDS_KEY = os.getenv("YYDS_API_KEY", "").strip()
YYDS_DOMAIN = os.getenv("YYDS_DOMAIN", "valerius.biz.id")

try:
    from qoderreg._yyds import (
        yyds_create_inbox as _create,
        yyds_poll_otp as _poll_otp,
        yyds_get_messages as _get_msgs,
    )
except ImportError:
    # Fallback: qoderreg tidak ada di path — import relatif dari repo VansRouter
    import sys
    sys.path.insert(0, "/home/ubuntu/VansRouter/scripts/python")
    from qoderreg._yyds import (
        yyds_create_inbox as _create,
        yyds_poll_otp as _poll_otp,
        yyds_get_messages as _get_msgs,
    )


class YYDSClient:
    """YYDS disposable email API client (requests-based, anti-CF)."""

    def __init__(self, api_key: str = None, domain: str = None):
        self.api_key = (api_key or YYDS_KEY).strip()
        if not self.api_key:
            raise ValueError("YYDS_API_KEY missing — set env YYDS_API_KEY")
        self.domain = domain or YYDS_DOMAIN
        self._email: Optional[str] = None
        self._inbox_id: Optional[str] = None

    def create_inbox(self, local_part: str = None, domain: str = None) -> str:
        """Create a new inbox. Returns email address."""
        dom = domain or self.domain
        self._email, self._inbox_id = _create(self.api_key, dom)
        write_log(f"YYDS inbox: {self._email} (domain={dom})", "INFO")
        return self._email

    def get_messages(self, inbox_id: str = None) -> List[Dict[str, Any]]:
        iid = inbox_id or self._inbox_id
        if not iid:
            raise ValueError("No inbox id")
        return _get_msgs(self.api_key, iid)

    async def wait_for_messages(
        self,
        address: str = None,
        max_wait: int = 180,
        interval: int = 8,
    ) -> List[Dict[str, Any]]:
        """Poll inbox sampai ada message. Return list messages (atau [])."""
        iid = self._inbox_id
        if not iid:
            raise ValueError("No inbox id")
        import time
        deadline = time.time() + max_wait
        while time.time() < deadline:
            msgs = self.get_messages()
            if msgs:
                return msgs
            await asyncio.sleep(interval)
        return []

    def extract_otp(self, messages: List[Dict[str, Any]]) -> Optional[str]:
        """Extract 6-digit OTP dari message list (via qoderreg poll logic)."""
        iid = self._inbox_id
        if not iid:
            return None
        # reuse _poll_otp satu iterasi: get messages + cari verificationCode
        import re as _re
        for m in messages:
            mid = m.get("id")
            if not mid:
                continue
            try:
                from qoderreg._yyds import yyds_get_message as _get_msg
                md = _get_msg(self.api_key, mid)
            except Exception:
                md = {}
            vc = md.get("verificationCode")
            if vc and _re.fullmatch(r"\d{6}", str(vc)):
                return str(vc)
            body = str(md.get("text") or "") + str(md.get("html") or "")
            if "qoder" in body.lower() or "verification" in body.lower():
                m6 = _re.search(r"\b(\d{6})\b", body)
                if m6:
                    return m6.group(1)
        return None

    async def wait_for_otp(
        self,
        address: str = None,
        max_wait: int = 180,
        interval: int = 8,
    ) -> Optional[str]:
        """Poll inbox sampai OTP 6-digit Qoder masuk. Return code atau None."""
        iid = self._inbox_id
        if not iid:
            raise ValueError("No inbox id")
        code = _poll_otp(self.api_key, iid, timeout_s=max_wait, interval=interval)
        if code:
            write_log(f"OTP extracted: {code}", "SUCCESS")
        else:
            write_log("OTP timeout — no code received", "WARNING")
        return code

    @property
    def email(self) -> Optional[str]:
        return self._email
