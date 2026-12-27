# SPDX-License-Identifier: Apache-2.0
"""Runs nvattest on NVIDIA's public sample GPU evidence and records each
verdict, so that builds for different platforms can be compared.

Each case verifies a serialized evidence file locally ("--verifier local"):
the reference measurements (RIM) and certificate status (OCSP) are fetched
from NVIDIA's public services.

Usage: run_cases.py <nvattest-binary> <nvidia-source-dir> <output.json>
"""

import base64
import json
import os
import subprocess
import sys
from pathlib import Path

RIM_URL = "https://rim.attestation.nvidia.com"
OCSP_URL = "https://ocsp.ndis.nvidia.com"
EVIDENCE_DIR = "common-test-data/serialized_test_evidence"

# Nonces NVIDIA's own tests use with each sample evidence file
# (nv-attestation-cli/tests and nv-attestation-sdk-cpp/unit-tests/include/test_utils.h).
SAMPLE_NONCE = "0xe97b23a1718095a0e9e35edca810768c70a6a5a389b705e753b197912bc11576"
CERT_HOLD_NONCE = "0x931d8dd0add203ac3d8b4fbde75e115278eefcdceac5b87671a748f32364dfcb"
WRONG_NONCE = "0x" + "00" * 31 + "01"

CASES = {
    "hopper": ("hopper_evidence.json", SAMPLE_NONCE),
    "hopper_cert_hold": ("hopper_evidence_cert_hold.json", CERT_HOLD_NONCE),
    "multi_gpu_hopper": ("multi_gpu_hopper.json", SAMPLE_NONCE),
    "hopper_wrong_nonce": ("hopper_evidence.json", WRONG_NONCE),
}

# Fields that change on every run (timestamps, unique identifiers).
VOLATILE_KEYS = {"iat", "exp", "nbf", "jti", "x-nvidia-ver-time", "secboot_time", "timestamp"}


def decode_jwt(value: str):
    parts = value.split(".")
    if len(parts) < 2:
        return value
    try:
        decoded = [json.loads(base64.urlsafe_b64decode(p + "=" * (-len(p) % 4))) for p in parts[:2]]
        return {"jwt_header": decoded[0], "jwt_payload": decoded[1]}
    except (ValueError, json.JSONDecodeError):
        return value


def strip_volatile(value):
    if isinstance(value, str) and value.startswith("eyJ"):
        value = decode_jwt(value)
    if isinstance(value, dict):
        return {k: strip_volatile(v) for k, v in sorted(value.items()) if k not in VOLATILE_KEYS}
    if isinstance(value, list):
        # ["DIGEST", ["SHA256", "<hex>"]]: digest of a token that contains
        # timestamps, hence different on every run.
        if len(value) == 2 and value[0] == "DIGEST":
            return ["DIGEST", "<digest>"]
        return [strip_volatile(v) for v in value]
    return value


def run_case(binary: str, evidence: Path, nonce: str) -> dict:
    argv = [
        binary, "attest", "--device", "gpu",
        "--gpu-evidence-source", "file", "--gpu-evidence-file", str(evidence),
        "--verifier", "local",
        "--rim-store", "remote", "--rim-url", RIM_URL,
        "--ocsp-url", OCSP_URL,
        "--nonce", nonce,
        "--log-level", "info", "--format", "json",
    ]
    env = {"PATH": "/usr/bin:/bin", "HOME": os.environ.get("HOME", "/tmp"), "NVAT_LOG_LEVEL": "info"}
    proc = subprocess.run(argv, capture_output=True, text=True, env=env, timeout=300)
    try:
        output = json.loads(proc.stdout)
    except json.JSONDecodeError:
        output = None
    return {
        "exit_code": proc.returncode,
        "result_code": output.get("result_code") if isinstance(output, dict) else None,
        "normalized": strip_volatile(output) if output is not None else None,
        "stderr_tail": proc.stderr[-2000:],
        "stdout_if_not_json": proc.stdout[:2000] if output is None else None,
    }


def main() -> int:
    binary, source, out = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])
    results = {}
    for name, (filename, nonce) in CASES.items():
        results[name] = run_case(binary, source / EVIDENCE_DIR / filename, nonce)
        print(f"{name:<20} result_code={results[name]['result_code']} exit={results[name]['exit_code']}")
        if results[name]["result_code"] is None:
            print(results[name]["stdout_if_not_json"] or results[name]["stderr_tail"])
    out.write_text(json.dumps(results, indent=1, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
