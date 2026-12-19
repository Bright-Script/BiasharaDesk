"""Activation keys: long signed strings that only the developer can create.

A key holds a kind (trial, subscription or full), an end date, an optional computer ID and
a random number. It is signed with the developer's private key; the app only holds the public
key, so keys cannot be edited or invented. Everything is checked offline.
"""
import base64
import hashlib
import secrets
import struct
import sys
import uuid
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from app.core import developer

KENYA = timezone(timedelta(hours=3))  # access ends at midnight Kenya time
CLOCK_TOLERANCE = timedelta(hours=24)
EPOCH = date(2020, 1, 1)
PREFIX = "BD1"
LAYOUT = ">BBHH8s4s"  # version, kind, end day, issued day, computer, random
KINDS = {1: "trial", 2: "subscription", 3: "full"}
CODES = {name: code for code, name in KINDS.items()}
SIGNATURE_SIZE = 64


@dataclass(frozen=True)
class KeyInfo:
    kind: str
    expires: date | None
    machine: bytes | None
    issued: date


@dataclass(frozen=True)
class LicenseStatus:
    ok: bool
    message: str
    kind: str = ""
    expires: date | None = None
    days_left: int | None = None
    contact: dict = field(default_factory=dict)


def machine_id() -> str:
    """A stable ID for this computer, shown as XXXX-XXXX-XXXX-XXXX."""
    raw = ""
    try:
        if sys.platform == "win32":
            import winreg
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                                r"SOFTWARE\Microsoft\Cryptography") as key:
                raw = winreg.QueryValueEx(key, "MachineGuid")[0]
        else:
            raw = Path("/etc/machine-id").read_text().strip()
    except OSError:
        pass
    digest = hashlib.sha256(f"biasharadesk:{raw or uuid.getnode()}".encode()).hexdigest()
    return "-".join(digest[i:i + 4] for i in range(0, 16, 4)).upper()


def _id_bytes(text: str) -> bytes:
    return bytes.fromhex(text.replace("-", ""))


def _encode(raw: bytes) -> str:
    body = base64.b32encode(raw).decode().rstrip("=")
    return "-".join([PREFIX, *(body[i:i + 5] for i in range(0, len(body), 5))])


def _decode(text: str) -> bytes:
    cleaned = "".join(text.split()).upper().replace("-", "")
    if not cleaned.startswith(PREFIX):
        raise ValueError("not a key")
    body = cleaned[len(PREFIX):]
    raw = base64.b32decode(body + "=" * (-len(body) % 8))
    if len(raw) != struct.calcsize(LAYOUT) + SIGNATURE_SIZE:
        raise ValueError("wrong length")
    return raw


def canonical(text: str) -> str:
    """The key rewritten in its standard form. Raises ValueError if it is not a key."""
    return _encode(_decode(text))


def make_key(kind: str, expires: date | None, machine: str | None, private_key_pem: bytes) -> str:
    """Developer tool only: create a signed key. The private key never ships with the app."""
    end_day = (expires - EPOCH).days if expires else 0
    if kind != "full" and not 0 < end_day < 65536:
        raise ValueError("A trial or subscription needs an end date between 2020 and 2199.")
    payload = struct.pack(LAYOUT, 1, CODES[kind], end_day, (date.today() - EPOCH).days,
                          _id_bytes(machine) if machine else bytes(8), secrets.token_bytes(4))
    key = serialization.load_pem_private_key(private_key_pem, password=None)
    assert isinstance(key, Ed25519PrivateKey)
    return _encode(payload + key.sign(payload))


def verify_key(text: str, public_key_pem: str) -> KeyInfo:
    """Return what a genuine key says. Raises ValueError for anything else."""
    raw = _decode(text)
    payload, signature = raw[:-SIGNATURE_SIZE], raw[-SIGNATURE_SIZE:]
    try:
        serialization.load_pem_public_key(public_key_pem.encode()).verify(signature, payload)
    except InvalidSignature:
        raise ValueError("bad signature") from None
    version, kind, end_day, issued_day, machine, _ = struct.unpack(LAYOUT, payload)
    if version != 1 or kind not in KINDS:
        raise ValueError("unknown key type")
    return KeyInfo(KINDS[kind], EPOCH + timedelta(days=end_day) if end_day else None,
                   machine if any(machine) else None, EPOCH + timedelta(days=issued_day))


def _usable(keys: list[str], pem: str) -> tuple[list[tuple[str, KeyInfo]], str]:
    """Keys that are genuine and meant for this computer, plus the reason if none are."""
    usable, problem = [], "The activation key is not valid."
    for text in keys:
        try:
            info = verify_key(text, pem)
        except ValueError:
            continue
        if info.machine and info.machine != _id_bytes(machine_id()):
            problem = "This key belongs to another computer."
        else:
            usable.append((canonical(text), info))
    return usable, problem


def _rank(info: KeyInfo) -> date:
    return date.max if info.expires is None else info.expires


def best_key(keys: list[str], public_key_pem: str | None = None) -> str | None:
    """The usable key that gives the longest access."""
    pem = developer.PUBLIC_KEY_PEM if public_key_pem is None else public_key_pem
    usable, _ = _usable(keys, pem) if pem else ([], "")
    return max(usable, key=lambda pair: _rank(pair[1]))[0] if usable else None


def check_activation(keys: list[str], now: datetime, last_seen: datetime | None,
                     public_key_pem: str | None = None) -> LicenseStatus:
    """Decide whether the stored keys allow the app to run at time `now` (UTC)."""
    pem = developer.PUBLIC_KEY_PEM if public_key_pem is None else public_key_pem
    contact = dict(developer.CONTACT)
    if not pem:
        return LicenseStatus(False, "Activation is not set up in this build.", contact=contact)
    if not keys:
        return LicenseStatus(False, "This copy is not activated.", contact=contact)
    usable, problem = _usable(keys, pem)
    if not usable:
        return LicenseStatus(False, problem, contact=contact)
    info = max((i for _, i in usable), key=_rank)
    if last_seen and now < last_seen - CLOCK_TOLERANCE:
        return LicenseStatus(False, "The computer's date looks wrong. Set the correct "
                             "date and time.", info.kind, info.expires, contact=contact)
    if info.expires is None:
        return LicenseStatus(True, "Fully activated", info.kind, None, None, contact)
    ends = datetime.combine(info.expires + timedelta(days=1), time.min, KENYA)
    if now >= ends:
        return LicenseStatus(False, f"Your {info.kind} ended on {info.expires:%d %B %Y}.",
                             info.kind, info.expires, 0, contact)
    days_left = (info.expires - now.astimezone(KENYA).date()).days
    return LicenseStatus(True, "Activated", info.kind, info.expires, days_left, contact)
