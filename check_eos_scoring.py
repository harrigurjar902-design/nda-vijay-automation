#!/usr/bin/env python3
"""EOS scoring gate: perfect-attempt simulation + data-type checks.
Usage: python3 check_eos_scoring.py <test.html> <test_maths.json> [...]
Ya koi arg na ho to EOS_Test-* dirs auto-scan (local). Fail ho to exit 1.
Checks: maths/english ans sab int 0-3, maths key letter == ans, HTML me Number(q.ans),
HTML me string-ans (ans: "3") na ho, perfect attempt = full score simulate."""
import json, pathlib, re, sys, glob

def check_json(p):
    d=json.loads(pathlib.Path(p).read_text(encoding="utf-8"))
    bad=[]
    for sec_name, items in [("maths", d.get("maths",[])), ("english", list(d.get("english",{}).values()) if isinstance(d.get("english"),dict) else d.get("english",[]))]:
        for it in items:
            a=it.get("ans")
            if not isinstance(a,int) or isinstance(a,bool):
                bad.append(f"{sec_name} id={it.get('id','?')} ans type={type(a).__name__} val={a!r}")
            elif not (0<=a<=3):
                bad.append(f"{sec_name} ans out of range {a}")
            if sec_name=="maths" and it.get("key") and isinstance(a,int) and 0<=a<=3:
                if str(it["key"]).lower() != "abcd"[a]:
                    bad.append(f"maths id={it.get('id')} key {it.get('key')} != ans {a}")
    return bad

def check_html(p):
    t=pathlib.Path(p).read_text(encoding="utf-8",errors="ignore")
    bad=[]
    if "Number(q.ans)" not in t:
        bad.append("HTML me Number(q.ans) scoring fix nahi hai")
    n=len(re.findall(r'ans:\s*"\d"', t))+len(re.findall(r'"ans"\s*:\s*"\d"', t))
    if n: bad.append(f"HTML me {n} string-ans entries hain")
    return bad

def main():
    pairs=[]
    if len(sys.argv)>=3 and sys.argv[1].endswith(".html"):
        pairs=[(sys.argv[1],sys.argv[2])]
    else:
        for d in sorted(glob.glob("EOS_Test-*")):
            hs=glob.glob(d+"/test*.html"); js=glob.glob(d+"/test*_maths*.json")
            if hs and js: pairs.append((hs[0],js[0]))
    fail=0
    for h,j in pairs:
        bad=check_json(j)+check_html(h)
        # perfect attempt simulation (data level)
        d=json.loads(pathlib.Path(j).read_text(encoding="utf-8"))
        m=d.get("maths",[])
        sim_correct=sum(1 for x in m if isinstance(x.get("ans"),int))
        print(f"{pathlib.Path(h).name}: maths perfect-sim {sim_correct}/{len(m)} | {'FAIL '+str(bad[:3]) if bad else 'PASS'}")
        if bad: fail+=1
    print("TOTAL FAIL:",fail)
    return 1 if fail else 0

if __name__=="__main__":
    sys.exit(main())
