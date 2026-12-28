"""Operator commands: create-user NAME ROLE | backup | purge | make-qr SHELF_CODE | gen-cert [IP]"""
from __future__ import annotations
import getpass, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from app import config, db, maintenance, security  # noqa: E402


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__); return 1
    cmd, args = argv[0], argv[1:]
    if cmd == "create-user":
        if len(args) != 2 or args[1] not in ("admin", "librarian"):
            print("usage: create-user NAME admin|librarian"); return 1
        db.init_db()
        pw = getpass.getpass("Password (10+ characters): ")
        if len(pw) < 10 or pw != getpass.getpass("Again: "):
            print("Too short or not identical."); return 1
        with db.SessionLocal() as s:
            u = s.query(db.User).filter_by(username=args[0]).first() or db.User(username=args[0])
            u.password_hash, u.role, u.active = security.hash_password(pw), args[1], True
            s.add(u); s.commit()
        security.audit("cli", "user.upsert", f"{args[0]}:{args[1]}")
        print("OK")
    elif cmd == "backup":
        db.init_db(); print(maintenance.backup())
    elif cmd == "purge":
        db.init_db(); print(maintenance.purge())
    elif cmd == "make-qr" and args:
        import cv2
        img = cv2.QRCodeEncoder.create().encode(f"SHELF:{args[0]}")
        img = cv2.copyMakeBorder(cv2.resize(img, None, fx=10, fy=10, interpolation=cv2.INTER_NEAREST), 40, 40, 40, 40, cv2.BORDER_CONSTANT, value=255)
        out = config.data_dir() / f"qr-{args[0]}.png"
        cv2.imencode(".png", img)[1].tofile(str(out)); print(out)
    elif cmd == "gen-cert":
        d = config.data_dir() / "tls"; d.mkdir(exist_ok=True)
        ip = args[0] if args else "127.0.0.1"
        subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "365", "-subj", "/CN=slr1",
                        "-addext", f"subjectAltName=IP:{ip},DNS:localhost", "-keyout", str(d / "key.pem"), "-out", str(d / "cert.pem")], check=True)
        print(f"uvicorn main:app --ssl-keyfile {d/'key.pem'} --ssl-certfile {d/'cert.pem'}")
    else:
        print(__doc__); return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
