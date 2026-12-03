"""
Out-of-band CLI utility for provisioning Platform Super Software Admin accounts safely.
Never exposed through public registration forms.

Usage:
    python -m backend.manage_admin create-super-admin --email ops@quizzup.io --name "Platform Admin" --password "<secret>"
"""

from __future__ import annotations

import argparse
from backend.database import SessionLocal, init_db
from backend.services.super_admin_service import ensure_super_admin


def main() -> None:
    parser = argparse.ArgumentParser(description="QuizzUp Platform Administration CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    cmd = sub.add_parser("create-super-admin", help="Create or promote a Super Software Admin account")
    cmd.add_argument("--email", required=True, help="Super admin email address")
    cmd.add_argument("--name", required=True, help="Display name")
    cmd.add_argument("--password", required=True, help="Password (min 6 characters)")

    args = parser.parse_args()
    if args.command == "create-super-admin":
        if len(args.password) < 6:
            raise SystemExit("Error: password must be at least 6 characters.")
        init_db()
        db = SessionLocal()
        try:
            user = ensure_super_admin(db, email=args.email, name=args.name, password=args.password)
            print(f"Super Admin ready: {user.email} (id={user.id}, platform_role={user.platform_role})")
        finally:
            db.close()


if __name__ == "__main__":
    main()
