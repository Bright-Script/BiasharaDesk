"""Developer-only key tool. Keep the private key safe and never commit it.

  python scripts/license_tool.py init --name "Your Name" --phone "+254..." --email "you@example.com"
  python scripts/license_tool.py issue --shop "Mama Shop" --kind trial --days 14 --machine XXXX-XXXX-XXXX-XXXX
  python scripts/license_tool.py issue --shop "Mama Shop" --kind subscription --months 3 --machine ...
  python scripts/license_tool.py issue --shop "Mama Shop" --kind full --machine ...
  python scripts/license_tool.py show BD1-XXXXX-...

The Computer ID is shown on the app's first screen and in Settings. Time is counted from today,
or from --from-date (a client's current end date) when you are adding time before it runs out.
"""
import argparse
import calendar
import csv
import json
import os
import re
import sys
from datetime import date, datetime, timedelta, timezone
from importlib import reload
from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app.core import developer, license as licensing  # noqa: E402

KEY_FOLDER = Path(os.environ.get("BIASHARADESK_LICENSE_DIR", Path.home() / ".biasharadesk-license"))
DEVELOPER_FILE = ROOT / "app" / "core" / "developer.py"
ID_PATTERN = re.compile(r"[0-9A-F]{4}(-[0-9A-F]{4}){3}")


def today_in_kenya() -> date:
    return datetime.now(timezone(timedelta(hours=3))).date()


def add_months(start: date, months: int) -> date:
    index = start.year * 12 + start.month - 1 + months
    year, month = divmod(index, 12)
    return date(year, month + 1, min(start.day, calendar.monthrange(year, month + 1)[1]))


def init(args) -> None:
    private = KEY_FOLDER / "private.pem"
    if private.exists():
        sys.exit(f"A private key already exists at {private}. Not overwriting it.")
    key = Ed25519PrivateKey.generate()
    KEY_FOLDER.mkdir(parents=True, exist_ok=True)
    private.write_bytes(key.private_bytes(
        serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption()))
    private.chmod(0o600)
    public = key.public_key().public_bytes(
        serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo).decode()
    contact = {"name": args.name, "phone": args.phone, "email": args.email}
    DEVELOPER_FILE.write_text(
        '"""Developer identity. Written by `python scripts/license_tool.py init`.\n\n'
        'Only the PUBLIC key is stored here, so this file is safe to commit.\n"""\n'
        f'PUBLIC_KEY_PEM = """{public}"""\nCONTACT = {json.dumps(contact, indent=4)}\n',
        encoding="utf-8")
    print(f"Private key saved to {private}\nBACK IT UP somewhere safe and private. If it is "
          "lost you cannot create keys for builds that contain this public key.\n"
          f"Updated {DEVELOPER_FILE}. Commit that file, then rebuild the installers.")


def issue(args) -> None:
    reload(developer)
    private = KEY_FOLDER / "private.pem"
    if not private.exists() or not developer.PUBLIC_KEY_PEM:
        sys.exit("Run `init` first.")
    machine = args.machine.strip().upper() if args.machine else None
    if machine and not ID_PATTERN.fullmatch(machine):
        sys.exit("The Computer ID must look like 1A2B-3C4D-5E6F-7A8B.")
    if not machine and not args.any_computer:
        sys.exit("Give --machine with the client's Computer ID, or --any-computer "
                 "(such a key works on every computer, so keep it private).")
    expires = None
    if args.kind != "full":
        if args.until:
            expires = date.fromisoformat(args.until)
        elif args.days or args.months:
            expires = add_months(max(today_in_kenya(), date.fromisoformat(args.from_date)
                                     if args.from_date else today_in_kenya()), args.months or 0)
            expires += timedelta(days=args.days or 0)
        else:
            sys.exit("Give --days, --months or --until.")
    key = licensing.make_key(args.kind, expires, machine, private.read_bytes())
    new = not (KEY_FOLDER / "issued-keys.csv").exists()
    with open(KEY_FOLDER / "issued-keys.csv", "a", newline="", encoding="utf-8") as log:
        writer = csv.writer(log)
        if new:
            writer.writerow(["created", "shop", "kind", "ends", "computer", "key"])
        writer.writerow([today_in_kenya(), args.shop, args.kind,
                         expires or "never", machine or "any", key])
    ends = f"valid until {expires:%d %B %Y}" if expires else "with no end date"
    print(f"{args.kind.capitalize()} key for {args.shop}, {ends}, "
          f"{'for ' + machine if machine else 'for ANY computer'}:\n\n{key}\n")


def show(args) -> None:
    reload(developer)
    try:
        info = licensing.verify_key(args.key, developer.PUBLIC_KEY_PEM)
    except ValueError:
        sys.exit("Not a genuine key for this build.")
    print(f"kind={info.kind} ends={info.expires or 'never'} issued={info.issued} "
          f"computer={info.machine.hex().upper() if info.machine else 'any'}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("init")
    for name in ("name", "phone", "email"):
        p.add_argument(f"--{name}", required=True)
    p.set_defaults(run=init)
    p = sub.add_parser("issue")
    p.add_argument("--shop", required=True)
    p.add_argument("--kind", choices=("trial", "subscription", "full"), required=True)
    p.add_argument("--days", type=int)
    p.add_argument("--months", type=int)
    p.add_argument("--until", help="end date, YYYY-MM-DD")
    p.add_argument("--from-date", help="count from this date (the client's current end date)")
    p.add_argument("--machine")
    p.add_argument("--any-computer", action="store_true")
    p.set_defaults(run=issue)
    p = sub.add_parser("show")
    p.add_argument("key")
    p.set_defaults(run=show)
    args = parser.parse_args()
    args.run(args)


if __name__ == "__main__":
    main()
