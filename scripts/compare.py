# SPDX-License-Identifier: Apache-2.0
"""Compares the verdicts recorded by run_cases.py on each platform against
the Linux reference. Fails on any missing verdict or difference.

Usage: compare.py <reference.json> <other.json> [<other.json> ...]
"""

import json
import sys
from pathlib import Path


def main() -> int:
    reference_path, others = Path(sys.argv[1]), [Path(p) for p in sys.argv[2:]]
    reference = json.loads(reference_path.read_text())
    failures = 0
    for other_path in others:
        other = json.loads(other_path.read_text())
        print(f"== {other_path.name} vs {reference_path.name}")
        for case, ref in sorted(reference.items()):
            got = other.get(case)
            if got is None or ref["result_code"] is None or got["result_code"] is None:
                print(f"  {case:<20} MISSING VERDICT")
                failures += 1
            elif got["result_code"] != ref["result_code"]:
                print(f"  {case:<20} DIFFERENT result_code: {got['result_code']} != {ref['result_code']}")
                failures += 1
            elif got["normalized"] != ref["normalized"]:
                print(f"  {case:<20} same result_code {got['result_code']}, DIFFERENT claims")
                failures += 1
            else:
                print(f"  {case:<20} identical (result_code {got['result_code']})")
    print("RESULT:", "identical verdicts and claims" if failures == 0 else f"{failures} difference(s)")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
