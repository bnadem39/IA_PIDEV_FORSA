"""
run.py — Lanceur unifié du système AI d'analyse crédit
=======================================================

Lance en une seule commande :
  1. Service assurance médicale  → http://localhost:8001  (insurance_ai/app.py)
  2. API principale unifiée      → http://localhost:8000  (unified_app.py)

Usage:
    python run.py

Arrêt propre : Ctrl+C
"""

import os
import signal
import socket
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).parent

# Python interpreter inside the project venv
PYTHON = sys.executable

INSURANCE_HOST = os.getenv("INSURANCE_HOST", "0.0.0.0")
UNIFIED_HOST = os.getenv("UNIFIED_HOST", "0.0.0.0")
INSURANCE_PORT = int(os.getenv("INSURANCE_PORT", "8001"))
UNIFIED_PORT = int(os.getenv("UNIFIED_PORT", "8000"))


SERVICES = [
    {
        "name": "Insurance AI (port 8001)",
        "cmd": [PYTHON, "-m", "uvicorn", "app:app",
        "--host", INSURANCE_HOST, "--port", str(INSURANCE_PORT), "--log-level", "info"],
        "cwd": str(ROOT / "insurance_ai"),
        "startup_delay": 3,       # seconds to wait before starting next service
    "health_url": f"http://localhost:{INSURANCE_PORT}/health",
    "port": INSURANCE_PORT,
    },
    {
        "name": "Unified API (port 8000)",
        "cmd": [PYTHON, "-m", "uvicorn", "unified_app:app",
        "--host", UNIFIED_HOST, "--port", str(UNIFIED_PORT), "--log-level", "info"],
        "cwd": str(ROOT),
        "startup_delay": 0,
    "health_url": f"http://localhost:{UNIFIED_PORT}/health",
    "port": UNIFIED_PORT,
    },
]

_procs: list[subprocess.Popen] = []


def _is_port_free(host: str, port: int) -> bool:
    """Return True if we can bind the port locally.

    This detects 'address already in use' before spawning uvicorn.
    """
    # On Windows, SO_REUSEADDR can allow false positives (bind succeeds even if
    # another process is listening). We avoid setting it and use a connect+bind check.
    bind_host = host if host not in ("0.0.0.0", "::") else "127.0.0.1"

    # 1) Quick connect probe
    try:
        with socket.create_connection((bind_host, port), timeout=0.2):
            return False
    except OSError:
        pass

    # 2) Bind probe
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        sock.bind((bind_host, port))
        return True
    except OSError:
        return False
    finally:
        try:
            sock.close()
        except Exception:
            pass


def _port_conflict_details(port: int) -> str:
    """Return a short diagnostic string (best-effort), especially on Windows."""
    if sys.platform.startswith("win"):
        try:
            out = subprocess.check_output(["netstat", "-ano"], text=True, errors="ignore")
            lines = [ln.strip() for ln in out.splitlines() if f":{port} " in ln or f":{port}\r" in ln]
            # Keep only LISTENING lines if present.
            listening = [ln for ln in lines if "LISTENING" in ln.upper()]
            chosen = listening or lines
            if chosen:
                return " | netstat: " + " ; ".join(chosen[:3])
        except Exception:
            pass
    return ""


def _shutdown(signum=None, frame=None):
    """Arrêt propre de tous les sous-processus."""
    print("\n[run.py] Arrêt des services...", flush=True)
    for proc in reversed(_procs):
        try:
            if proc.poll() is None:
                proc.terminate()
                proc.wait(timeout=5)
        except Exception:
            try:
                proc.kill()
            except Exception:
                pass
    print("[run.py] Tous les services arrêtés.", flush=True)
    sys.exit(0)


signal.signal(signal.SIGINT, _shutdown)
signal.signal(signal.SIGTERM, _shutdown)


def _start_service(svc: dict) -> subprocess.Popen:
    """Démarre un service dans un sous-processus."""
    port = int(svc.get("port", 0) or 0)
    if port:
        # If port is already taken, do not spawn uvicorn repeatedly.
        if not _is_port_free("127.0.0.1", port):
            raise RuntimeError(
                f"Port {port} is already in use. "
                f"Stop the other process using it, then restart run.py."
                f"{_port_conflict_details(port)}"
            )

    env = os.environ.copy()
    # Priorité chemin insurance_ai et src pour les imports Python
    existing_path = env.get("PYTHONPATH", "")
    extra = str(ROOT / "insurance_ai") + os.pathsep + str(ROOT / "src")
    env["PYTHONPATH"] = extra + (os.pathsep + existing_path if existing_path else "")

    proc = subprocess.Popen(
        svc["cmd"],
        cwd=svc["cwd"],
        env=env,
        stdout=sys.stdout,
        stderr=sys.stderr,
    )
    _procs.append(proc)
    print(f"[run.py] ✓ {svc['name']} démarré (PID {proc.pid})", flush=True)
    return proc


def _wait_for_health(url: str, retries: int = 20, delay: float = 1.0) -> bool:
    """Attente que le service réponde sur /health."""
    try:
        import urllib.request
        for _ in range(retries):
            try:
                with urllib.request.urlopen(url, timeout=2) as resp:
                    if resp.status == 200:
                        return True
            except Exception:
                pass
            time.sleep(delay)
    except Exception:
        pass
    return False


def main():
    print("=" * 60, flush=True)
    print(" Système AI d'Analyse Crédit — Démarrage unifié", flush=True)
    print("=" * 60, flush=True)
    print(f" Python     : {PYTHON}", flush=True)
    print(f" Répertoire : {ROOT}", flush=True)
    print("=" * 60, flush=True)

    # Preflight: fail fast if any port is already in use.
    for svc in SERVICES:
        port = int(svc.get("port", 0) or 0)
        if port and not _is_port_free("127.0.0.1", port):
            print(f"[run.py] ❌ Port {port} occupé avant démarrage: {svc['name']}{_port_conflict_details(port)}", flush=True)
            print("[run.py] Libérez le port (netstat/taskkill) ou changez UNIFIED_PORT/INSURANCE_PORT.", flush=True)
            sys.exit(1)

    for i, svc in enumerate(SERVICES):
        try:
            proc = _start_service(svc)
        except Exception as exc:
            print(f"[run.py] ❌ Impossible de démarrer {svc['name']}: {exc}", flush=True)
            print("[run.py] Astuce: libérez le port (netstat/taskkill) ou changez INSURANCE_PORT/UNIFIED_PORT.", flush=True)
            _shutdown()

        # Wait for health before next service (except for the last one)
        if i < len(SERVICES) - 1 and svc["startup_delay"] > 0:
            print(f"[run.py] Attente démarrage {svc['name']}...", flush=True)
            ready = _wait_for_health(svc["health_url"])
            if ready:
                print(f"[run.py] ✓ {svc['name']} prêt.", flush=True)
            else:
                print(f"[run.py] ⚠  {svc['name']} n'a pas répondu (on continue quand même).", flush=True)

    print("\n" + "=" * 60, flush=True)
    print(" Services disponibles :", flush=True)
    print("   Assurance médicale : http://localhost:8001/docs", flush=True)
    print("   API principale     : http://localhost:8000/docs", flush=True)
    print("   Analyse complète   : POST http://localhost:8000/credit-full-analysis", flush=True)
    print("=" * 60, flush=True)
    print(" Appuyez sur Ctrl+C pour arrêter tous les services.", flush=True)
    print("=" * 60 + "\n", flush=True)

    # ── Surveille les processus et redémarre si crash ────────────────
    try:
        while True:
            for svc, proc in zip(SERVICES, _procs):
                code = proc.poll()
                if code is not None:
                    print(f"[run.py] ⚠  {svc['name']} s'est arrêté (code={code}).", flush=True)

                    # Backoff + port check to avoid restart loops on address-in-use.
                    backoff = float(os.getenv("RUNPY_RESTART_BACKOFF", "2"))
                    max_backoff = float(os.getenv("RUNPY_RESTART_MAX_BACKOFF", "20"))
                    port = int(svc.get("port", 0) or 0)

                    if port and not _is_port_free("127.0.0.1", port):
                        print(
                            f"[run.py] ❌ Port {port} occupé. "
                            "Je n'essaie pas de redémarrer en boucle. "
                            "Libérez le port puis relancez run.py.",
                            flush=True,
                        )
                        _shutdown()

                    print(f"[run.py] Redémarrage dans {backoff:.0f}s…", flush=True)
                    time.sleep(backoff)
                    os.environ["RUNPY_RESTART_BACKOFF"] = str(min(max_backoff, backoff * 2))

                    try:
                        new_proc = _start_service(svc)
                        _procs[_procs.index(proc)] = new_proc
                    except Exception as exc:
                        print(f"[run.py] ❌ Redémarrage impossible: {exc}", flush=True)
                        _shutdown()
            time.sleep(5)
    except KeyboardInterrupt:
        _shutdown()


if __name__ == "__main__":
    main()
