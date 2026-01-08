import logging
import random
import re
import string
import time
from datetime import datetime
from dataclasses import dataclass
from typing import Dict, List, Optional, Set

import requests


@dataclass(frozen=True)
class MailTmAccount:
    address: str
    password: str
    account_id: str


class MailTmClient:
    def __init__(
        self,
        session: Optional[requests.Session] = None,
        base_url: str = "https://api.mail.tm",
        user_agent: Optional[str] = None,
        timeout_seconds: float = 20,
    ) -> None:
        self._session = session or requests.Session()
        # Avoid inheriting broken system proxy env vars (common on Windows/CI)
        try:
            self._session.trust_env = False
        except Exception:
            pass
        self._base_url = base_url.rstrip("/")
        self._timeout = timeout_seconds
        self._ua = user_agent or (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Safari/537.36"
        )

        self.account: Optional[MailTmAccount] = None
        self._token: Optional[str] = None

    def _headers(self) -> dict:
        headers = {"User-Agent": self._ua, "Accept": "application/json"}
        if self._token:
            headers["Authorization"] = f"Bearer {self._token}"
        return headers

    def _post(self, path: str, json: dict) -> requests.Response:
        url = f"{self._base_url}{path}"
        return self._session.post(url, headers=self._headers(), json=json, timeout=self._timeout)

    def _get(self, path: str) -> requests.Response:
        url = f"{self._base_url}{path}"
        return self._session.get(url, headers=self._headers(), timeout=self._timeout)

    def get_domains(self) -> List[str]:
        resp = self._get("/domains")
        resp.raise_for_status()
        data = resp.json()
        domains = []
        
        # Robust check for data type
        if isinstance(data, list):
            items = data
        elif isinstance(data, dict):
            items = data.get("hydra:member", [])
        else:
            logging.error(f"Unexpected data type from /domains: {type(data)}")
            return []

        for item in items:
            if isinstance(item, dict) and item.get("isActive") and item.get("domain"):
                domains.append(item["domain"])
        return domains

    def _random_local_part(self, length: int = 10) -> str:
        alphabet = string.ascii_lowercase + string.digits
        return "".join(random.choices(alphabet, k=length))

    def _random_password(self, length: int = 18) -> str:
        alphabet = string.ascii_letters + string.digits
        return "".join(random.choices(alphabet, k=length))

    def create_account(self, domain: Optional[str] = None) -> MailTmAccount:
        domains = None
        if not domain:
            domains = self.get_domains()
            if not domains:
                raise RuntimeError("No active mail.tm domains available")
            domain = random.choice(domains)

        address = f"{self._random_local_part()}@{domain}"
        password = self._random_password()

        resp = self._post("/accounts", {"address": address, "password": password})
        resp.raise_for_status()
        data = resp.json()
        
        logging.debug(f"mail.tm /accounts response: {data}")

        if not isinstance(data, dict):
            logging.error(f"mail.tm account creation failed: expected dict, got {type(data)}: {data}")
            raise RuntimeError(f"mail.tm account creation failed: unexpected response type {type(data)}")

        account_id = data.get("id")
        created_address = data.get("address") or address
        if not account_id:
            logging.error(f"mail.tm account creation failed: missing id in response {data}")
            raise RuntimeError(f"mail.tm account creation failed: missing id in {data}")

        account = MailTmAccount(address=created_address, password=password, account_id=account_id)
        self.account = account

        self._token = None
        self._token = self.create_token(account.address, account.password)

        return account

    def login(self, address: str, password: str) -> bool:
        """Login to an existing account by creating a token"""
        try:
            self.create_token(address, password)
            # We don't have account_id here but it's often not needed for message listing
            self.account = MailTmAccount(address=address, password=password, account_id="")
            return True
        except Exception as e:
            logging.error(f"mail.tm login failed: {e}")
            return False

    def create_token(self, address: str, password: str) -> str:
        resp = self._post("/token", {"address": address, "password": password})
        resp.raise_for_status()
        data = resp.json()
        if not isinstance(data, dict):
            raise RuntimeError(f"mail.tm token creation failed: unexpected response type {type(data)}")
        token = data.get("token")
        if not token:
            raise RuntimeError(f"mail.tm token creation failed: missing token in {data}")
        self._token = token
        return token

    def refresh_token(self) -> bool:
        if not self.account:
            return False
        try:
            self.create_token(self.account.address, self.account.password)
            return True
        except Exception:
            return False

    def list_messages(self, page: int = 1) -> List[Dict]:
        resp = self._get(f"/messages?page={page}")
        if resp.status_code == 401:
            if self.refresh_token():
                resp = self._get(f"/messages?page={page}")
        resp.raise_for_status()
        data = resp.json()
        
        logging.debug(f"mail.tm /messages response: {data}")
        
        if isinstance(data, list):
            items = data
        elif isinstance(data, dict):
            items = list(data.get("hydra:member", []))
        else:
            logging.error(f"Unexpected data type from /messages: {type(data)}")
            return []
            
        # Ensure items is a list of dicts
        valid_items = []
        for i, item in enumerate(items):
            if isinstance(item, dict):
                valid_items.append(item)
            else:
                logging.warning(f"mail.tm message item {i} is not a dict: {type(item)}")
        return valid_items

    def get_message_content(self, message_id: str) -> str:
        resp = self._get(f"/messages/{message_id}")
        if resp.status_code == 401:
            if self.refresh_token():
                resp = self._get(f"/messages/{message_id}")
        resp.raise_for_status()
        data = resp.json()

        if not isinstance(data, dict):
            logging.error(f"Unexpected data type from /messages/{message_id}: {type(data)}")
            return ""

        html_parts = data.get("html")
        if isinstance(html_parts, list) and html_parts:
            return "\n".join(str(x) for x in html_parts)

        text = data.get("text") or data.get("intro") or ""
        return str(text)

    def wait_for_6digit_code(
        self,
        timeout_seconds: float = 180,
        poll_interval_seconds: float = 3,
        sender_contains: Optional[str] = None,
        subject_contains: Optional[str] = None,
        code_regex: str = r"\b(\d{6})\b",
    ) -> Optional[str]:
        if not self.account:
            raise RuntimeError("Account not created; call create_account() first")
        if not self._token:
            raise RuntimeError("Token not available; call create_token() first")

        logger = logging.getLogger(__name__)
        deadline = time.time() + timeout_seconds
        seen_ids: Set[str] = set()

        pattern = re.compile(code_regex)

        def _parse_created_at(item: Dict) -> float:
            try:
                raw = item.get("createdAt") or item.get("created_at") or ""
                if not raw:
                    return 0.0
                dt = datetime.fromisoformat(str(raw).replace("Z", "+00:00"))
                return dt.timestamp()
            except Exception:
                return 0.0

        def _is_plausible(code: str) -> bool:
            if not code or len(code) != 6 or not code.isdigit():
                return False
            # Filter common placeholder/invalid codes like 000000/111111
            if len(set(code)) == 1:
                return False
            return True

        while time.time() < deadline:
            try:
                messages = self.list_messages(page=1)
            except Exception as e:
                logger.warning(f"mail.tm list_messages failed: {e}")
                time.sleep(poll_interval_seconds)
                continue

            try:
                messages = sorted(list(messages), key=_parse_created_at, reverse=True)
            except Exception:
                pass

            for item in messages:
                msg_id = item.get("id")
                if not msg_id or msg_id in seen_ids:
                    continue

                seen_ids.add(msg_id)

                from_obj = item.get("from") or {}
                from_addr = (from_obj.get("address") or "").lower()
                subj_raw = item.get("subject") or ""
                subj = str(subj_raw).lower()

                if sender_contains and sender_contains.lower() not in from_addr:
                    continue
                if subject_contains and subject_contains.lower() not in subj:
                    continue

                # Fast path: many providers include OTP directly in subject, e.g. "123456 - Verify your Email ..."
                try:
                    subj_match = pattern.search(str(subj_raw))
                    if subj_match:
                        code = subj_match.group(1)
                        if _is_plausible(code):
                            logger.info(
                                "mail.tm OTP found in subject: from=%s subject=%s code=%s",
                                from_addr,
                                str(subj_raw)[:120],
                                code,
                            )
                            return code
                except Exception:
                    pass

                try:
                    content = self.get_message_content(msg_id)
                except Exception as e:
                    logger.warning(f"mail.tm get_message_content failed: {e}")
                    continue

                match = pattern.search(content)
                if match:
                    code = match.group(1)
                    if _is_plausible(code):
                        logger.info(
                            "mail.tm OTP found in body: from=%s subject=%s code=%s",
                            from_addr,
                            str(subj_raw)[:120],
                            code,
                        )
                        return code

            time.sleep(poll_interval_seconds)

        return None
