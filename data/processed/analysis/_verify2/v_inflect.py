import json, os, collections
IDX="/scratch/r919a03/code_verl_test/sources/rl_code_v1/data/index"
full=[json.loads(l) for l in open(os.path.join(IDX,"t15_code_swesmith.full.jsonl"))]
infl=[d for d in full if d["instance_id"].startswith("jaraco__inflect")]
c=collections.Counter()
for d in infl:
    f2pf={t.split("::")[0] for t in d["FAIL_TO_PASS"]}
    p30f={t.split("::")[0] for t in d["PASS_TO_PASS"][:30]}
    pallf={t.split("::")[0] for t in d["PASS_TO_PASS"]}
    c["init_in_f2p"]+= "inflect/__init__.py" in f2pf
    c["init_in_p2p30"]+= "inflect/__init__.py" in p30f
    c["init_in_p2p_all"]+= "inflect/__init__.py" in pallf
    c["init_in_f2p_or_p2p30"]+= ("inflect/__init__.py" in f2pf) or ("inflect/__init__.py" in p30f)
    c["p2p_sorted"]+= d["PASS_TO_PASS"]==sorted(d["PASS_TO_PASS"])
    c["f2p_sorted"]+= d["FAIL_TO_PASS"]==sorted(d["FAIL_TO_PASS"])
    c["p2p30_all_init"]+= p30f=={"inflect/__init__.py"}
print(dict(c), "n=",len(infl))
print("sample doctest ids:", [t for t in infl[0]["PASS_TO_PASS"] if t.startswith("inflect/")][:5])
print("p2p first 5:", infl[0]["PASS_TO_PASS"][:5])
# sorted across all SWE?
print("all swe p2p sorted:", sum(1 for d in full if d["PASS_TO_PASS"]==sorted(d["PASS_TO_PASS"])), "f2p sorted:", sum(1 for d in full if d["FAIL_TO_PASS"]==sorted(d["FAIL_TO_PASS"])))
# other repos with F2P/P2P ids in non-test files
c2=collections.Counter()
for d in full:
    for t in d["FAIL_TO_PASS"]+d["PASS_TO_PASS"][:30]:
        f=t.split("::")[0]
        if not (f.startswith("tests/") or f.startswith("test/") or "/tests/" in f or f.split("/")[-1].startswith("test_") or f.endswith("_test.py")):
            c2[(d["repo"].split("/")[-1], f)]+=1
print("non-test files in F2P/P2P30 by repo/file:", dict(c2))
# buggy >105k
bl=[]
for d in full:
    bf=json.loads(d["buggy_files"]); bl.append(sum(len(v) for v in bf.values()))
print(">105000:", sum(1 for x in bl if x>105000), ">=100000:", sum(1 for x in bl if x>=100000), ">103319:", sum(1 for x in bl if x>103319))
print("F2P ids without ::", sum(1 for d in full for t in d["FAIL_TO_PASS"] if "::" not in t), "P2P ids without ::", sum(1 for d in full for t in d["PASS_TO_PASS"] if "::" not in t))
print("F2P truncated param ids", sum(1 for d in full for t in d["FAIL_TO_PASS"] if "[" in t and not t.endswith("]")))
print("instances where F2P∩P2P nonempty", sum(1 for d in full if set(d["FAIL_TO_PASS"])&set(d["PASS_TO_PASS"])))
