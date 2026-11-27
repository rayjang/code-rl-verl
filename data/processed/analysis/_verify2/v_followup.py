import json, re, os, collections, statistics, sys
sys.path.insert(0, "/scratch/r919a03/code_verl_test/sources/rl_code_v1/reward")
import pyarrow.parquet as pq
PQ="/scratch/r919a03/code_verl_test/sources/rl_code_v1/data/parquet"; IDX="/scratch/r919a03/code_verl_test/sources/rl_code_v1/data/index"
def load(p): return [json.loads(l) for l in open(os.path.join(IDX,p), encoding="utf-8")]
learn={}
for tag in ["t15_code_swesmith","t15_code_unittest","t15_code_unittest_ext"]:
    for d in load(f"{tag}.learnable.jsonl"): learn[d["instance_id"]]=d
fullut={d["instance_id"]:d for t in ["t15_code_unittest","t15_code_unittest_ext"] for d in load(f"{t}.full.jsonl")}
fullswe={d["instance_id"]:d for d in load("t15_code_swesmith.full.jsonl")}
rows=[]
for f in ["t15_code_rl_core_train","t15_code_rl_core_val","t15_code_rl_extended_train"]:
    for r in pq.read_table(os.path.join(PQ,f+".parquet")).to_pylist(): rows.append((f,r))
# 3. mismatch restricted to keys in learnable
mism=collections.Counter(); checked=collections.Counter()
for f,r in rows:
    l=learn[r["extra_info"]["instance_id"]]; ei=r["extra_info"]
    for k,v in l.items():
        if k in ei:
            checked[k]+=1
            if ei[k]!=v: mism[k]+=1
print("keys compared:", dict(checked)); print("mismatches:", dict(mism))
swe=[r for f,r in rows if r["data_source"]=="t15_repo_patch"]; ut=[r for f,r in rows if r["data_source"]!="t15_repo_patch"]
ei=dict(swe[0]["extra_info"]); ei["rubrics"]="..."; print("SWE extra_info sample:", json.dumps(ei, ensure_ascii=False))
ei=dict(ut[0]["extra_info"]); ei["rubrics"]="..."; print("UT extra_info sample:", json.dumps(ei, ensure_ascii=False))
print("SWE harness values:", collections.Counter(r["extra_info"]["harness"] for r in swe), "SWE n_tests:", collections.Counter(r["extra_info"]["n_tests"] for r in swe))
print("UT context_bucket:", collections.Counter(r["extra_info"]["context_bucket"] for r in ut), "UT exec_backend:", collections.Counter(r["extra_info"]["exec_backend"] for r in ut))
# SWE lang derivation
print("SWE lang==ko iff ps_ko!=ps:", sum(1 for r in swe if (r["extra_info"]["lang"]=="ko")==(fullswe[r["extra_info"]["instance_id"]]["problem_statement_ko"]!=fullswe[r["extra_info"]["instance_id"]]["problem_statement"])), "/", len(swe))
# 2. entry_point absent: user-only substring, and word-boundary
ep_rows=[r for r in ut if fullut[r["extra_info"]["instance_id"]].get("entry_point")]
absent_user=sum(1 for r in ep_rows if fullut[r["extra_info"]["instance_id"]]["entry_point"] not in r["prompt"][1]["content"])
absent_all=sum(1 for r in ep_rows if fullut[r["extra_info"]["instance_id"]]["entry_point"] not in "".join(m["content"] for m in r["prompt"]))
absent_wb=sum(1 for r in ep_rows if not re.search(r"\b"+re.escape(fullut[r["extra_info"]["instance_id"]]["entry_point"])+r"\b", r["prompt"][1]["content"]))
print("entry rows:", len(ep_rows), "absent(user substring):", absent_user, "absent(sys+user):", absent_all, "absent(user, word-boundary):", absent_wb)
# entry_point values that occur in system prompt
sysmsg=ut[0]["prompt"][0]["content"]
print("entry_points that are substrings of system prompt:", collections.Counter(fullut[r["extra_info"]["instance_id"]]["entry_point"] for r in ep_rows if fullut[r["extra_info"]["instance_id"]]["entry_point"] in sysmsg))
# 4. example
ex=[r for f,r in rows if r["extra_info"]["instance_id"]=="kodcode-8bf4ec80aa26"]
print("kodcode-8bf4ec80aa26:", [(r["extra_info"]["variant_type"], sum(len(m["content"]) for m in r["prompt"])) for r in ex])
ex2=fullut.get("kodcode-a154fafde017"); print("a154fafde017 statement mentions min_penalty:", "min_penalty" in ex2["statement"], "| test head:", ex2["tests"][0]["assertion"][:40], "| harness", ex2["harness"])
# 7. combined SWE prompt length stats
L=sorted(sum(len(m["content"]) for m in r["prompt"]) for r in swe)
def pct(xs,q):
    k=(len(xs)-1)*q; f=int(k); c=min(f+1,len(xs)-1); return xs[f]+(xs[c]-xs[f])*(k-f)
print("SWE 751 len: min",L[0],"median",statistics.median(L),"p90",pct(L,.9),"max",L[-1], "| tokens/3.5:", round(L[0]/3.5), round(statistics.median(L)/3.5), round(pct(L,.9)/3.5), round(L[-1]/3.5))
print("SWE >30k tok:", sum(1 for x in L if x/3.5>30000), ">32768:", sum(1 for x in L if x/3.5>32768))
# snapshot combined
nf=[]
for r in swe:
    m=re.search(r"Files included \((\d+)\)", r["prompt"][1]["content"]); nf.append(int(m.group(1)))
print("snapshot files 751: min",min(nf),"median",statistics.median(nf),"max",max(nf))
# 5. buggy raw len >105k
raw=[len(d["buggy_files"]) for d in fullswe.values()]; tot=[sum(len(v) for v in json.loads(d["buggy_files"]).values()) for d in fullswe.values()]
print("buggy raw json len >105k:", sum(1 for x in raw if x>105000), "| decoded total >105k:", sum(1 for x in tot if x>105000), "| decoded >100k:", sum(1 for x in tot if x>100000))
# 6. R2E median
r2=[json.loads(l) for l in open(os.path.join(IDX,"t15_code_r2e.full.jsonl"))]; xs=sorted(len(d["FAIL_TO_PASS"]) for d in r2); print("R2E f2p sorted[59],[60]:", xs[59], xs[60], "median", statistics.median(xs))
# 8. restore-set overwrite check
import swe_exec_v2 as SE, t15_code_judge as CJ
ow=[]
for iid,d in fullswe.items():
    f2p=SE._clean_ids(d["FAIL_TO_PASS"]); p2p=SE._clean_ids(d["PASS_TO_PASS"])[:30]
    test_files={t.split("::")[0] for t in (f2p+p2p)}
    gp=set(CJ.touched_paths(d["gold_patch"]))
    if gp & test_files: ow.append((iid, sorted(gp&test_files)))
print("instances whose gold-touched file is in the main-restore set (swe_exec_v2.py:99-105):", len(ow), collections.Counter(i.split(".")[0] for i,_ in ow))
print("  all gold-touched files overwritten (bug fully undone)?", sum(1 for iid,fs in ow if set(fs)==set(CJ.touched_paths(fullswe[iid]["gold_patch"]))), "/", len(ow))
# F2P tests referencing doctest ids (need --doctest-modules)
dt=sum(1 for d in fullswe.values() if any(not t.split("::")[0].split("/")[-1].startswith("test") and not t.split("::")[0].endswith("_test.py") and "/tests/" not in t.split("::")[0] and not t.split("::")[0].startswith("tests/") for t in d["FAIL_TO_PASS"]))
print("instances with F2P ids in non-test modules (doctest-style):", dt)
# pytest addopts in snapshot for inflect? look for pyproject/pytest.ini/setup.cfg in inflect snapshot
infl=[r for r in swe if r["extra_info"]["repo"].endswith("jaraco__inflect.c079a96a")]
u=infl[0]["prompt"][1]["content"]; files=re.findall(r"^\[FILE\] (\S+)", u, re.M)
print("inflect snapshot config files:", [f for f in files if f.endswith((".toml",".cfg",".ini"))][:5])
m=re.search(r"\[FILE\] pytest\.ini\n```\w*\n(.*?)```", u, re.S) or re.search(r"\[FILE\] pyproject\.toml\n```\w*\n(.*?)```", u, re.S)
print("  config content head:", (m.group(1)[:400] if m else "n/a"))
