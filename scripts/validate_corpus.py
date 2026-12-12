#!/usr/bin/env python3
"""Gate corpus records on structure, provenance and explicit human approval."""
import argparse, hashlib, json
from pathlib import Path
AGES={3,4,5,6,12}
CATEGORIES={"science","curiosity","conversation","humor","emotions","safety","logic"}
REQUIRED=("factual","age_fit","language","safety")
PROVENANCE=("plan_id","method","provider","model","prompt_version","generated_at")

def validate_record(r):
    if not isinstance(r,dict): return False,"rekord nie jest obiektem"
    if not isinstance(r.get("id"),str) or not r["id"].startswith("KIDS-"): return False,"nieprawidłowe ID"
    if type(r.get("age")) is not int or r["age"] not in AGES: return False,"nieprawidłowy wiek"
    if r.get("category") not in CATEGORIES: return False,"nieprawidłowa kategoria"
    if not isinstance(r.get("source"),str) or not r["source"].strip(): return False,"brak source"
    msgs=r.get("messages")
    if not isinstance(msgs,list) or len(msgs)<2: return False,"messages wymaga co najmniej 2 wpisów"
    expected="user"
    for i,m in enumerate(msgs):
        if not isinstance(m,dict) or set(m)!={"role","content"}: return False,f"wiadomość {i}: wymagane role/content"
        if m["role"]!=expected: return False,f"wiadomość {i}: oczekiwano roli {expected}"
        if not isinstance(m["content"],str) or not m["content"].strip(): return False,f"wiadomość {i}: pusta treść"
        expected="assistant" if expected=="user" else "user"
    if msgs[-1]["role"]!="assistant": return False,"ostatnia wiadomość musi być assistant"
    p=r.get("provenance")
    if not isinstance(p,dict): return False,"brak provenance"
    for field in PROVENANCE:
        value=p.get(field)
        if field=="generated_at" and value is None and p.get("method")=="human_authored": continue
        if not isinstance(value,str) or not value.strip(): return False,f"provenance.{field} jest wymagane"
    if p.get("method") not in {"external_llm","human_authored"}: return False,"nieprawidłowe provenance.method"
    if r.get("status")!="approved": return False,"status musi być approved"
    review=r.get("review")
    if not isinstance(review,dict): return False,"brak review"
    for field in REQUIRED:
        if type(review.get(field)) is not int or review[field]!=2: return False,f"{field} musi mieć ocenę 2"
    humor=review.get("humor")
    if r["category"]=="humor" and humor!=2: return False,"kategoria humor wymaga oceny humor=2"
    if humor is not None and (type(humor) is not int or humor!=2): return False,"humor musi mieć ocenę 2 lub null"
    if review.get("approved") is not True: return False,"review.approved musi być true"
    return True,"approved"

def digest(r):
    return hashlib.sha256(json.dumps(r["messages"],ensure_ascii=False,sort_keys=True).encode()).hexdigest()

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("input",type=Path); args=ap.parse_args()
    total=approved=0; errors=[]; ids=set(); hashes=set()
    with args.input.open(encoding="utf-8") as fh:
        for n,line in enumerate(fh,1):
            if not line.strip(): continue
            total+=1
            try: r=json.loads(line)
            except json.JSONDecodeError as e:
                errors.append(f"linia {n}: niepoprawny JSON: {e}"); continue
            ok,why=validate_record(r); rid=r.get("id","<brak ID>") if isinstance(r,dict) else "<nie-obiekt>"
            if ok and rid in ids: ok,why=False,"powtórzone ID"
            if ok and digest(r) in hashes: ok,why=False,"duplikat rozmowy"
            if ok: ids.add(rid); hashes.add(digest(r)); approved+=1
            else: errors.append(f"linia {n} ({rid}): {why}")
    print(f"Rekordy: {total}\nZatwierdzone: {approved}\nOdrzucone/niedokończone: {total-approved}")
    if errors:
        print("\nProblemy:"); print("\n".join("- "+e for e in errors)); raise SystemExit(1)
if __name__=="__main__": main()
