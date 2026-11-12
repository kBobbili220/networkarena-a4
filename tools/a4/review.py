#!/usr/bin/env python3
"""Summarize kit-format statements; no website access or writes."""
import argparse
import json
from pathlib import Path


def read(path,seat):
    value = json.loads(Path(path).read_text())
    if isinstance(value,dict) and "statement" in value:
        value = value["statement"]
    if isinstance(value,list):
        value = next((s for s in value if s["as_id"] == seat),None)
    if not isinstance(value,dict) or value.get("as_id") != seat:
        raise ValueError(f"AS {seat} statement not found in {path}")
    return value


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("statement")
    p.add_argument("--seat",type=int,required=True)
    p.add_argument("--before",help="Comparison statement; live rounds differ in traffic, so deltas are descriptive")
    a = p.parse_args(); s = read(a.statement,a.seat)
    print(f"AS {a.seat}: utility ${s['utility']:.2f}; value ${s['value']:.2f}; Tier-1 ${s['tier1_fee']:.2f}")
    print(f"Settlements received ${sum(s['paid_by'].values()):.2f}; paid ${sum(s['paid_to'].values()):.2f}")
    for cls,offered in s['offered_mb'].items():
        rate = s['on_time_mb'].get(cls,0)/offered if offered else 0
        print(f"Homes {cls}: {rate:.1%} on time; ${s['homes'].get(cls,0):.2f}")
    for company,revenue in s['companies'].items():
        print(f"Company {company}: q={s['q'].get(company,0):.1%}; ${revenue:.2f}")
    if s.get('failed') or s.get('policy_failed') or s.get('routes_unsettled'):
        print("CHECK: settlement/policy failure or unsettled routes",s.get('failed'),s.get('policy_failed'))
    if a.before:
        old = read(a.before,a.seat)
        print("Descriptive changes (not a causal comparison across different live rounds):")
        for key in ['utility','value','tier1_fee']:
            print(f"  {key}: {s[key]-old[key]:+.2f}")
        for key in ['homes','companies','paid_by','paid_to']:
            for name in sorted(s[key].keys() | old[key].keys()):
                print(f"  {key}/{name}: {s[key].get(name,0)-old[key].get(name,0):+.2f}")


if __name__ == '__main__':
    main()
