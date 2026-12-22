#!/usr/bin/env python3
"""Validate census JSONL files against schema.md. Exit 1 on any violation."""
import json, sys, re
FIELDS={"census","agent_id","name","description","endpoint","endpoint_kind",
"payment_identity","chain","offerings","source_url","endpoint_check","crawled_at"}
def validate(fn, min_rows=100):
    rows=[json.loads(l) for l in open(fn) if l.strip()]
    errs=[]
    if len(rows)<min_rows: errs.append(f"only {len(rows)} rows (<{min_rows})")
    seen=set()
    for i,r in enumerate(rows):
        if set(r)!=FIELDS: errs.append(f"row {i}: fields {sorted(set(r)^FIELDS)}")
        if r["agent_id"] in seen: errs.append(f"row {i}: duplicate agent_id")
        seen.add(r["agent_id"])
        if not r["endpoint"].startswith("http"): errs.append(f"row {i}: endpoint not http")
        if not r["payment_identity"]: errs.append(f"row {i}: empty payment_identity")
        ec=r["endpoint_check"]
        if not isinstance(ec.get("status"),int): errs.append(f"row {i}: endpoint_check.status not int")
        if not ec.get("checked_at"): errs.append(f"row {i}: no checked_at")
        if len(r["description"])>280: errs.append(f"row {i}: description >280")
    print(fn, len(rows), "rows,", "OK" if not errs else f"{len(errs)} ERRORS")
    for e in errs[:10]: print(" ", e)
    return not errs
if __name__=="__main__":
    sys.exit(0 if all(validate(f) for f in sys.argv[1:]) else 1)
