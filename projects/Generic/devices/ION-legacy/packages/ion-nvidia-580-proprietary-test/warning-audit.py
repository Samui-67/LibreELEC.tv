#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""U436: accept only the two previously audited warnings in the closed RM object."""
import re
import sys

allowed = re.compile(
    r"^nvidia\.o: warning: objtool: .+: "
    r"('naked' return found in MITIGATION_RETHUNK build|call without frame pointer save/setup)$"
)
counts = [0, 0]
bad = 0
with open(sys.argv[1], encoding="utf-8", errors="replace") as log:
    for raw in log:
        line = re.sub(r"\x1b\[[0-9;]*m", "", raw).strip()
        match = allowed.fullmatch(line)
        if match:
            counts[0 if match[1].startswith("'naked'") else 1] += 1
        elif (re.search(r"(?i)(warning:|error:|fatal:)", line)
              and re.search(r"(?i)\b(objtool|modpost)\b", line)) or re.search(
                  r"(?i)\bskipp(?:ing|ed)\b.*\bobjtool\b|\bobjtool\b.*\bskipp(?:ing|ed)\b", line
              ):
            print("UNAPPROVED:", line, file=sys.stderr)
            bad += 1
print(f"KNOWN_RM_RETHUNK_WARNINGS={counts[0]}")
print(f"KNOWN_RM_FRAME_WARNINGS={counts[1]}")
print(f"UNAPPROVED_OBJTOOL_MODPOST={bad}")
sys.exit(bool(bad))
