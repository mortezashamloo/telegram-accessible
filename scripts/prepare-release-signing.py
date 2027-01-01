#!/usr/bin/env python3
"""Prepare unique package id + own signing key so Play Protect is less aggressive.

- Changes APP_PACKAGE away from official org.telegram.messenger
- Generates (or restores from env) a private release keystore
- Points gradle signing at that keystore
- Disables R8 minify on release AND resource shrinking (they must match)
- Strrips debug applicationIdSuffix .beta
- Patches google-services.json so process*GoogleServices matches new package

Env (optional GitHub Secrets):
  A11Y_KEYSTORE_BASE64  - base64 of .jks/.keystore (preferred for stable updates)
  A11Y_STORE_PASSWORD
  A11Y_KEY_ALIAS
  A11Y_KEY_PASSWORD
  A11Y_APP_PACKAGE      - default org.telegram.messenger.accessible
"""
from pathlib import Path
import base64
import copy
import json
import os
import re
import subprocess
import sys

ROOT = Path("telegram")
GP = ROOT / "gradle.properties"
KS_DIR = ROOT / "TMessagesProj" / "config"
KS_PATH = KS_DIR / "a11y-release.keystore"

DEFAULT_PACKAGE = "org.telegram.messenger.accessible"
DEFAULT_ALIAS = "a11ykey"
DEFAULT_PASS = "telegram-a11y-local"


def run_a11y_fixups() -> None:
    """Repair the fork-patch hunks that Telegram 13.5.0's reworks made `patch -F3` place
    blind, before anything else touches the patched tree. The workflow runs this script
    after apply-a11y.py, and the GitHub integration behind this repo may not write
    .github/workflows/* (403 on the workflow file), so the call rides along here until
    the workflow gets a step of its own. scripts/fixes-1350.py does the work and no-ops
    when there is nothing to fix (an older Telegram, or an apply-a11y.py that places
    the hunks itself)."""
    if not ROOT.exists():
        print("NOTE: no telegram/ tree; skipping the 13.5.0 fixups")
        return
    fixes = Path(__file__).resolve().parent / "fixes-1350.py"
    if not fixes.exists():
        print("NOTE: scripts/fixes-1350.py not found; skipping the 13.5.0 fixups")
        return
    r = subprocess.run([sys.executable, str(fixes)])
    if r.returncode != 0:
        raise SystemExit(r.returncode)


def set_prop(text: str, key: str, value: str) -> str:
    if re.search(rf"(?m)^{re.escape(key)}=", text):
        return re.sub(rf"(?m)^{re.escape(key)}=.*$", f"{key}={value}", text, count=1)
    return text.rstrip() + f"\n{key}={value}\n"


def patch_google_services(package: str) -> None:
    """Google Services plugin requires a client entry matching applicationId."""
    files = list(ROOT.rglob("google-services.json"))
    if not files:
        print("WARN: no google-services.json found")
        return
    for path in files:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except Exception as e:
            print(f"WARN: skip {path}: {e}")
            continue
        clients = data.get("client") or []
        names = []
        for c in clients:
            try:
                names.append(c["client_info"]["android_client_info"]["package_name"])
            except Exception:
                pass
        if package in names:
            print(f"google-services already has {package}: {path}")
            continue
        if not clients:
            print(f"WARN: empty client list in {path}")
            continue
        # Clone first client and set our package (enough for build; FCM may be limited)
        new_c = copy.deepcopy(clients[0])
        try:
            new_c["client_info"]["android_client_info"]["package_name"] = package
        except Exception:
            print(f"WARN: cannot set package_name in {path}")
            continue
        clients.append(new_c)
        data["client"] = clients
        path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        print(f"google-services.json + client {package}: {path}")


def main() -> int:
    run_a11y_fixups()

    if not GP.exists():
        print("ERROR: gradle.properties missing", file=sys.stderr)
        return 1

    package = os.environ.get("A11Y_APP_PACKAGE", DEFAULT_PACKAGE).strip() or DEFAULT_PACKAGE
    store_pass = os.environ.get("A11Y_STORE_PASSWORD", DEFAULT_PASS).strip() or DEFAULT_PASS
    key_pass = os.environ.get("A11Y_KEY_PASSWORD", store_pass).strip() or store_pass
    alias = os.environ.get("A11Y_KEY_ALIAS", DEFAULT_ALIAS).strip() or DEFAULT_ALIAS
    b64 = os.environ.get("A11Y_KEYSTORE_BASE64", "").strip()

    KS_DIR.mkdir(parents=True, exist_ok=True)

    if b64:
        KS_PATH.write_bytes(base64.b64decode(b64))
        print(f"Restored keystore from A11Y_KEYSTORE_BASE64 ({KS_PATH.stat().st_size} bytes)")
    elif not KS_PATH.exists():
        cmd = [
            "keytool", "-genkeypair", "-v",
            "-keystore", str(KS_PATH),
            "-alias", alias,
            "-keyalg", "RSA",
            "-keysize", "2048",
            "-validity", "10000",
            "-storepass", store_pass,
            "-keypass", key_pass,
            "-dname", "CN=Telegram Accessible, OU=A11y, O=TelegramA11y, L=Internet, ST=NA, C=IR",
        ]
        subprocess.check_call(cmd)
        print(f"Generated new keystore at {KS_PATH}")
        print("IMPORTANT: download keystore artifact and save as secret A11Y_KEYSTORE_BASE64 for updates.")
    else:
        print(f"Using existing keystore {KS_PATH}")

    # --- gradle.properties: unique package, signing, and DISABLE resource shrinking ---
    gp = GP.read_text(encoding="utf-8")
    gp = set_prop(gp, "APP_PACKAGE", package)
    gp = set_prop(gp, "RELEASE_STORE_PASSWORD", store_pass)
    gp = set_prop(gp, "RELEASE_KEY_PASSWORD", key_pass)
    gp = set_prop(gp, "RELEASE_KEY_ALIAS", alias)
    # a11y-fork: must match minifyEnabled=false in App build.gradle
    gp = set_prop(gp, "android.r8.optimizedResourceShrinking", "false")
    GP.write_text(gp, encoding="utf-8")
    print(f"APP_PACKAGE={package}")
    print("android.r8.optimizedResourceShrinking=false OK")

    patch_google_services(package)

    app_gradle = ROOT / "TMessagesProj_App" / "build.gradle"
    if app_gradle.exists():
        t = app_gradle.read_text(encoding="utf-8")
        old = 'storeFile file("../TMessagesProj/config/release.keystore")'
        new = 'storeFile file("../TMessagesProj/config/a11y-release.keystore") // a11y-fork unique signing'
        if old in t:
            t = t.replace(old, new)
            print("Signing path -> a11y-release.keystore OK")
        else:
            print("WARN: release.keystore path not found in App build.gradle")

        if 'applicationIdSuffix ".beta"' in t:
            t = t.replace(
                'applicationIdSuffix ".beta"',
                '// a11y-fork: no beta suffix\n            // applicationIdSuffix ".beta"',
                1,
            )
            print("Removed .beta applicationIdSuffix OK")

        # a11y-fork: disable minify AND shrinkResources together in release block
        if "a11y-fork: release no minify" not in t:
            t2, n = re.subn(
                r"(release\s*\{[\s\S]*?)minifyEnabled\s+true",
                r"\1// a11y-fork: release no minify\n            minifyEnabled false\n            shrinkResources false",
                t,
                count=1,
            )
            if n:
                t = t2
                print("release minifyEnabled -> false OK")
            else:
                print("WARN: could not disable release minifyEnabled")

        # a11y-fork: catch any other shrinkResources true (e.g. inside a different block)
        if "a11y-fork: shrinkResources off" not in t:
            t2, n = re.subn(
                r"(shrinkResources\s+)true",
                r"\1false // a11y-fork: shrinkResources off",
                t,
            )
            if n:
                t = t2
                print(f"shrinkResources -> false OK ({n} occurrences)")
            else:
                print("no extra shrinkResources true found (OK)")

        app_gradle.write_text(t, encoding="utf-8")
    else:
        print("WARN: TMessagesProj_App/build.gradle missing")

    print("prepare-release-signing done")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
