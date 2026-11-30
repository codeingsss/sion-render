from __future__ import annotations

import hashlib
import hmac
import json
import re
import secrets
import time

ACCOUNTS_FILE = "ssh_accounts.json"
PBKDF2_ROUNDS = 600_000
USER_RE = re.compile(r"^[A-Za-z0-9_.-]{3,32}$")


def hash_password(password: str, salt: str | None = None) -> tuple[str, str]:
    raw = secrets.token_bytes(16) if salt is None else bytes.fromhex(salt)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), raw, PBKDF2_ROUNDS)
    return raw.hex(), digest.hex()


def verify_password(password: str, salt: str, digest: str) -> bool:
    try:
        _, candidate = hash_password(password, salt)
    except (TypeError, ValueError):
        return False
    return hmac.compare_digest(candidate, digest)


def make_account(user: str, password: str, tier: str, owner_id: int, host: str = "", port: int = 0) -> dict:
    salt, digest = hash_password(password)
    return {
        "user": user,
        "salt": salt,
        "hash": digest,
        "tier": tier,
        "owner_id": int(owner_id),
        "host": host,
        "port": int(port),
        "created": int(time.time()),
    }


def normalize_accounts(payload) -> list[dict]:
    if isinstance(payload, str):
        try:
            payload = json.loads(payload)
        except ValueError:
            return []
    if not isinstance(payload, list):
        return []
    accounts: list[dict] = []
    for item in payload:
        if not isinstance(item, dict):
            continue
        user = str(item.get("user") or "").strip()
        salt = str(item.get("salt") or "").strip()
        digest = str(item.get("hash") or "").strip()
        if not USER_RE.fullmatch(user) or not salt or not digest:
            continue
        try:
            owner_id = int(item.get("owner_id") or 0)
            port = int(item.get("port") or 0)
            created = int(item.get("created") or 0)
        except (TypeError, ValueError):
            continue
        accounts.append(
            {
                "user": user,
                "salt": salt,
                "hash": digest,
                "tier": str(item.get("tier") or "FREE"),
                "owner_id": owner_id,
                "host": str(item.get("host") or ""),
                "port": port,
                "created": created,
            }
        )
    return accounts


def merge_account(accounts: list[dict], account: dict) -> list[dict]:
    result = [item for item in accounts if item.get("user") != account["user"]]
    result.append(account)
    return result
