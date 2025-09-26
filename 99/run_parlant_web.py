#!/usr/bin/env python3
import os
import sys
import argparse
import subprocess
from pathlib import Path
from dotenv import load_dotenv

# --- load env
load_dotenv(".env")

def ensure(var: str, msg: str):
    val = os.getenv(var)
    if not val:
        print(f"[fatal] {msg} (env {var})")
        sys.exit(1)
    return val

def parse_args():
    parser = argparse.ArgumentParser(
        description="Run Parlant Web UI server (local or public mode)."
    )
    parser.add_argument("--local", action="store_true",
                        help="Bind to 127.0.0.1 (only local access).")
    parser.add_argument("--public", action="store_true",
                        help="Bind to 0.0.0.0 (access from the Internet).")
    parser.add_argument("--host", type=str, default=None,
                        help="Override bind host (takes precedence over --local/--public).")
    parser.add_argument("--port", type=int, default=None,
                        help="Override port (default 8800 or env PARLANT_WEB_PORT).")
    parser.add_argument("--env", type=str, default=None,
                        help="PARLANT_ENV value (default 'development').")
    parser.add_argument("--data-dir", type=str, default=None,
                        help="Parlant data dir (default ./parlant-data).")
    return parser.parse_args()

def main():
    # Required secret
    openai_key = ensure("OPENAI_API_KEY", "OPENAI_API_KEY not set in .env")

    # Defaults (can be overridden by args or env)
    # Priority: CLI --host/--port > env vars > mode switches > hard defaults
    args = parse_args()

    # Decide bind host
    host_from_env = os.getenv("PARLANT_WEB_HOST")
    public_flag_env = (os.getenv("PARLANT_WEB_PUBLIC") or "").strip().lower() in ("1", "true", "yes")

    if args.host:
        host = args.host
    elif args.public or public_flag_env:
        host = "0.0.0.0"
    elif args.local:
        host = "127.0.0.1"
    elif host_from_env:
        host = host_from_env
    else:
        # Safe default for laptops: local only
        host = "127.0.0.1"

    # Decide port
    port = (
        args.port
        or int(os.getenv("PARLANT_WEB_PORT") or 8800)
    )

    # Data dir
    data_dir = args.data_dir or os.getenv("PARLANT_DATA_DIR") or "./parlant-data"
    Path(data_dir).mkdir(parents=True, exist_ok=True)

    # Parlant ENV
    parlant_env = args.env or os.getenv("PARLANT_ENV") or "development"
    os.environ["PARLANT_ENV"] = parlant_env

    # Show masked key tail
    masked_tail = "*" * 8 + openai_key[-4:]
    print("[init] OPENAI_API_KEY:", masked_tail)
    print(f"[init] PARLANT_ENV   : {parlant_env}")
    print(f"[init] DATA DIR      : {Path(data_dir).resolve()}")

    # Build command
    cmd = [
        sys.executable, "-m", "parlant.bin.server",
        "run",
        "--openai",
        "--host", host,
        "--port", str(port),
        "--home", str(Path(data_dir).resolve()),
    ]

    print("\n[run] Starting Parlant Web UI…")
    if host == "0.0.0.0":
        # Server mode (e.g. on 37.140.192.74)
        print(f"[ok] Listening on 0.0.0.0:{port}")
        print(f"[hint] Local (on server):   http://127.0.0.1:{port}")
        print(f"[hint] From your network:   http://{host}:{port}")
        print(f"[hint] Public DNS (if set): http://assistant.smit34.ru:{port}")
    else:
        # Local dev
        print(f"[ok] Listening on http://127.0.0.1:{port}")
        print("[hint] Use --public to expose to Internet (bind 0.0.0.0)")

    # Execute
    try:
        # Pass through stdout/stderr to current console
        result = subprocess.run(cmd, check=True)
        sys.exit(result.returncode)
    except subprocess.CalledProcessError as e:
        print(f"[fatal] Parlant exited with code {e.returncode}")
        sys.exit(e.returncode)
    except KeyboardInterrupt:
        print("\n[exit] Stopped by user (Ctrl+C)")
        sys.exit(0)

if __name__ == "__main__":
    main()
