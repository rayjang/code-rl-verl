import json, re, sys, statistics, collections, os
sys.path.insert(0, "/scratch/r919a03/code_verl_test/sources/rl_code_v1/reward")
IDX = "/scratch/r919a03/code_verl_test/sources/rl_code_v1/data/index"
def load(p): return [json.loads(l) for l in open(os.path.join(IDX,p), encoding="utf-8")]
R = {}
files = {}
for tag in ["t15_code_swesmith","t15_code_unittest","t15_code_unittest_ext","t15_code_r2e"]:
    full = load(f"{tag}.full.jsonl"); learn = load(f"{tag}.learnable.jsonl")
    files[tag]=(full,learn)
    ids_f=[d["instance_id"] for d in full]; ids_l=[d["instance_id"] for d in learn]
    R[f"{tag}_rows"]=(len(full),len(learn))
    R[f"{tag}_unique"]=(len(set(ids_f))==len(ids_f), len(set(ids_l))==len(ids_l))
    R[f"{tag}_same_order"]= ids_f==ids_l
    R[f"{tag}_full_keys"]=list(full[0].keys())
    R[f"{tag}_learn_keys"]=list(learn[0].keys())
tags=list(files)
ov={}
for i in range(len(tags)):
    for j in range(i+1,len(tags)):
        a={d["instance_id"] for d in files[tags[i]][0]}; b={d["instance_id"] for d in files[tags[j]][0]}
        ov[f"{tags[i]}&{tags[j]}"]=len(a&b)
R["cross_overlap"]=ov

def pct(xs,q):
    xs=sorted(xs); k=(len(xs)-1)*q; f=int(k); c=min(f+1,len(xs)-1)
    return xs[f]+(xs[c]-xs[f])*(k-f)
def dist(xs):
    xs=sorted(xs)
    return dict(min=xs[0],median=statistics.median(xs),p90=pct(xs,0.9),max=xs[-1],mean=round(sum(xs)/len(xs),2),n=len(xs))

# ---- SWE
full,learn=files["t15_code_swesmith"]
L={d["instance_id"]:d for d in learn}
R["swe_repos"]=len({d["repo"] for d in full}); R["swe_images"]=len({d["image_name"] for d in full})
R["swe_repo_image_1to1"]=len({(d["repo"],d["image_name"]) for d in full})
R["swe_per_repo"]=dict(collections.Counter(d["repo"].split("/")[-1] for d in full))
man=json.load(open(os.path.join(IDX,"images_manifest.json")))
manimgs={m["image"] for m in man["images"]}
R["swe_images_not_in_manifest"]=sorted({d["image_name"] for d in full}-manimgs)
R["manifest_verified_total"]=(man["verified"],man["total"])
f2p=[len(d["FAIL_TO_PASS"]) for d in full]; p2p=[len(d["PASS_TO_PASS"]) for d in full]
R["swe_f2p_dist"]=dist(f2p); R["swe_p2p_dist"]=dist(p2p)
R["swe_zero_f2p"]=[d["instance_id"] for d in full if len(d["FAIL_TO_PASS"])==0]
R["swe_zero_p2p"]=[d["instance_id"] for d in full if len(d["PASS_TO_PASS"])==0]
R["swe_p2p_gt30"]=sum(1 for x in p2p if x>30)
R["swe_nf2p_np2p_match"]=sum(1 for d in full if L[d["instance_id"]]["n_f2p"]==len(d["FAIL_TO_PASS"]) and L[d["instance_id"]]["n_p2p"]==len(d["PASS_TO_PASS"]))
R["swe_gold_diffgit"]=sum(1 for d in full if d["gold_patch"].startswith("diff --git"))
R["swe_gold_nonempty"]=sum(1 for d in full if d["gold_patch"].strip())
R["swe_patch_direction"]=dict(collections.Counter(d["patch_direction"] for d in full))
# touches_tests gate on gold
import t15_code_judge as CJ
hit=[]; hit_reason={}
for d in full:
    ids=list(d["FAIL_TO_PASS"])+list((d["PASS_TO_PASS"] or [])[:30])
    if CJ.touches_tests(d["gold_patch"], ids):
        hit.append(d["instance_id"])
        tp=CJ.touched_paths(d["gold_patch"]); tf={t.split("::")[0] for t in ids}
        hit_reason[d["instance_id"]]=[(p, p in tf, bool(CJ._TESTISH.search(p))) for p in tp]
R["swe_gold_gate_hits"]=len(hit)
R["swe_gold_gate_hits_by_repo"]=dict(collections.Counter(i.split(".")[0] for i in hit))
R["swe_gold_gate_reasons_sample"]={k:hit_reason[k] for k in list(hit_reason)[:3]}
# reason breakdown: in tf vs testish
by_reason=collections.Counter()
for k,v in hit_reason.items():
    by_reason["in_test_ids" if any(a for _,a,_ in v) else "testish_only"]+=1
R["swe_gold_gate_reason_breakdown"]=dict(by_reason)
# inflect check: F2P ids for one inflect
infl=[d for d in full if d["instance_id"].startswith("jaraco__inflect")]
R["inflect_n"]=len(infl)
R["inflect_f2p_sample"]=infl[0]["FAIL_TO_PASS"][:5]
R["inflect_f2p_inflect_init_count_first"]=sum(1 for t in infl[0]["FAIL_TO_PASS"] if t.split("::")[0]=="inflect/__init__.py")
R["inflect_p2p_first30_files"]=dict(collections.Counter(t.split("::")[0] for t in infl[0]["PASS_TO_PASS"][:30]))
R["inflect_all_f2p_has_init"]=sum(1 for d in infl if any(t.split("::")[0]=="inflect/__init__.py" for t in d["FAIL_TO_PASS"]))
R["inflect_gold_touches_init"]=sum(1 for d in infl if "inflect/__init__.py" in CJ.touched_paths(d["gold_patch"]))
# would gold pass if only F2P was used? (in tf without p2p)
R["inflect_gate_hit_f2p_only"]=sum(1 for d in infl if CJ.touches_tests(d["gold_patch"], d["FAIL_TO_PASS"]))
pss=[d for d in full if d["instance_id"].startswith("luozhouyang__python-string-similarity")]
R["pss_n"]=len(pss); R["pss_gate_hits"]=[ (d["instance_id"], CJ.touched_paths(d["gold_patch"])) for d in pss if CJ.touches_tests(d["gold_patch"], list(d["FAIL_TO_PASS"])+list(d["PASS_TO_PASS"][:30]))]
# base commit fields
keys=set(full[0].keys())|set(learn[0].keys())
R["swe_basecommit_like"]=[k for k in keys if re.search("commit|branch|sha|test_patch",k,re.I)]
# instance id parse
pat=re.compile(r"^(?P<owner>[^_]+(?:_[^_]+)*)__(?P<repo>.+)\.(?P<commit>[0-9a-f]{8})\.(?P<kind>[a-z_]+?)__(?P<h>[0-9a-z]+)$")
ok=0; bad=[]; kinds=collections.Counter()
for d in full:
    m=pat.match(d["instance_id"])
    if m and m.group("commit")==d["repo"].split(".")[-1] and d["image_name"].endswith("."+m.group("commit")):
        ok+=1; kinds[m.group("kind")]+=1
    else: bad.append(d["instance_id"])
R["swe_iid_parse_ok"]=ok; R["swe_iid_parse_bad"]=bad; R["swe_bug_kinds"]=dict(kinds.most_common())
# p_hat mapping
R["swe_phat_vals"]=dict(collections.Counter(d["p_hat"] for d in learn))
R["swe_phat_source"]=dict(collections.Counter(d["p_hat_source"] for d in learn))
R["swe_band"]=dict(collections.Counter(d["difficulty_band"] for d in learn))
R["swe_judge_x_phat"]=dict(collections.Counter((d["judge_difficulty"],d["p_hat"],d["difficulty_0_10"]) for d in learn))
R["swe_judge_x_phat"]={str(k):v for k,v in R["swe_judge_x_phat"].items()}
R["swe_verdict"]=dict(collections.Counter(d["judge_verdict"] for d in learn))
R["swe_quality_keys"]=sorted({k for d in learn for k in d["quality"]})
for qk in R["swe_quality_keys"]:
    R[f"swe_q_{qk}"]={str(k):v for k,v in collections.Counter(d["quality"].get(qk) for d in learn).items()}
R["swe_verdict_x_leak"]={str(k):v for k,v in collections.Counter((d["quality"].get("artifact_leak"),d["judge_verdict"]) for d in learn).items()}
R["swe_verdict_x_scope"]={str(k):v for k,v in collections.Counter((d["quality"].get("scope_match"),d["judge_verdict"]) for d in learn).items()}
R["swe_ko_null_iff_same"]=sum(1 for d,l in zip(full,learn) if (l["quality"].get("ko_translation") is None)==(d["problem_statement_ko"]==d["problem_statement"]))
R["swe_ko_same"]=sum(1 for d in full if d["problem_statement_ko"]==d["problem_statement"])
R["swe_ko_hangul"]=sum(1 for d in full if re.search(r"[가-힣]", d["problem_statement_ko"]))
R["swe_ps_len"]=dist([len(d["problem_statement"]) for d in full])
R["swe_ps_dup_groups"]=sum(1 for k,v in collections.Counter(d["problem_statement"] for d in full).items() if v>1)
R["swe_gold_dup"]=sum(1 for k,v in collections.Counter(d["gold_patch"] for d in full).items() if v>1)
fs=collections.Counter(tuple(sorted(d["FAIL_TO_PASS"])) for d in full)
R["swe_f2p_identical_groups"]=(sum(1 for v in fs.values() if v>1), sum(v for v in fs.values() if v>1))
R["swe_context_bucket"]=dict(collections.Counter(d["context_bucket"] for d in learn))
R["swe_consts"]={k:dict(collections.Counter(str(d[k]) for d in learn)) for k in ["track","data_source","ability","context_mode","subset","exec_backend","difficulty_model"]}
R["swe_sif_sample"]=learn[0]["sif"]
R["swe_sif_basename_match"]=sum(1 for d in learn if d["sif"].split("/")[-1]==d["image_name"].split("/")[-1]+".sif")
# gold touched files vs num_patched_files, buggy_files
npf=0; sub=0; bl=[]
for d in full:
    tp=CJ.touched_paths(d["gold_patch"]); bf=json.loads(d["buggy_files"]) if isinstance(d["buggy_files"],str) else d["buggy_files"]
    if len(tp)==L[d["instance_id"]]["num_patched_files"]: npf+=1
    if set(tp)<=set(bf): sub+=1
    bl.append(sum(len(v) for v in bf.values()))
R["swe_npf_match"]=npf; R["swe_gold_paths_subset_buggy"]=sub; R["swe_buggy_chars"]=dist(bl); R["swe_buggy_gt105k"]=sum(1 for x in bl if x>105000)
R["swe_gold_len"]=dist([len(d["gold_patch"]) for d in full])
R["swe_gold_nfiles"]=dict(collections.Counter(len(CJ.touched_paths(d["gold_patch"])) for d in full))
R["swe_gold_has_index_line"]=sum(1 for d in full if re.search(r"^index [0-9a-f]+\.\.", d["gold_patch"], re.M))

# ---- R2E
full,learn=files["t15_code_r2e"]
R["r2e_test_patch_key"]=any("test_patch" in d for d in full) or any("test_patch" in d for d in learn)
allf2p=[t for d in full for t in d["FAIL_TO_PASS"]]
R["r2e_f2p_total"]=len(allf2p); R["r2e_f2p_with_dcolon"]=sum(1 for t in allf2p if "::" in t)
R["r2e_p2p_empty"]=sum(1 for d in full if not d["PASS_TO_PASS"])
R["r2e_backend"]=dict(collections.Counter(d["exec_backend"] for d in full))
R["r2e_images"]=len({d["image_name"] for d in full}); R["r2e_repos"]=sorted({d["repo"] for d in full})
R["r2e_images_in_manifest"]=len({d["image_name"] for d in full}&manimgs)
r2eimgs=set(open(os.path.join(IDX,"images_t15_code_r2e.txt")).read().split())
R["r2e_images_in_txt"]=len({d["image_name"] for d in full}&r2eimgs)
R["r2e_gold_diffgit"]=sum(1 for d in full if d["gold_patch"].startswith("diff --git"))
R["r2e_f2p_dist"]=dist([len(d["FAIL_TO_PASS"]) for d in full])
R["r2e_verdict"]=dict(collections.Counter(d["judge_verdict"] for d in learn))
R["r2e_phat"]={str(k):v for k,v in collections.Counter((d["judge_difficulty"],d["p_hat"]) for d in learn).items()}
R["r2e_patch_direction"]=dict(collections.Counter(d["patch_direction"] for d in full))
R["r2e_f2p_sample"]=full[0]["FAIL_TO_PASS"][:3]
R["r2e_sif_sample"]=learn[0]["sif"]

# ---- unittest
for tag in ["t15_code_unittest","t15_code_unittest_ext"]:
    full,learn=files[tag]; p=tag.replace("t15_code_","")
    R[f"{p}_harness"]=dict(collections.Counter(d["harness"] for d in full))
    R[f"{p}_upstream_x_harness"]={str(k):v for k,v in collections.Counter((d["upstream"],d["harness"]) for d in learn).items()}
    R[f"{p}_lang"]=dict(collections.Counter(d["lang"] for d in learn))
    R[f"{p}_ref_nonempty"]=sum(1 for d in full if (d.get("reference_solution") or "").strip())
    R[f"{p}_has_reference"]=sum(1 for d in learn if d["has_reference"])
    R[f"{p}_ref_nonempty_by_harness"]=dict(collections.Counter(d["harness"] for d in full if (d.get("reference_solution") or "").strip()))
    R[f"{p}_phat_source"]=dict(collections.Counter(str(d["p_hat_source"]) for d in learn))
    R[f"{p}_phat_vals"]={str(k):v for k,v in collections.Counter(d["p_hat"] for d in learn).items()}
    R[f"{p}_band"]=dict(collections.Counter(d["difficulty_band"] for d in learn))
    R[f"{p}_src_x_phat"]={str(k):v for k,v in collections.Counter((d["p_hat_source"],d["p_hat"]) for d in learn).items()}
    R[f"{p}_instruction_nonempty"]=sum(1 for d in full if (d.get("instruction") or "").strip())
    R[f"{p}_entry_nonnull"]=sum(1 for d in full if d.get("entry_point"))
    R[f"{p}_entry_by_harness"]=dict(collections.Counter(d["harness"] for d in full if d.get("entry_point")))
    R[f"{p}_empty_tests"]=sum(1 for d in full if not d["tests"])
    R[f"{p}_empty_statement"]=sum(1 for d in full if not (d["statement"] or "").strip())
    # n_tests semantics
    Ld={d["instance_id"]:d for d in learn}
    pyt_len1=0; pyt_n=0; pyt_ntests_eq_def=0; other_eq=0; other_n=0; ntest_pyt=[]
    for d in full:
        n=Ld[d["instance_id"]]["n_tests"]
        if d["harness"]=="pytest":
            pyt_n+=1
            if len(d["tests"])==1: pyt_len1+=1
            cnt=sum(len(re.findall(r"^\s*def\s+test\w*\s*\(", t.get("assertion") or "", re.M)) for t in d["tests"])
            if cnt==n: pyt_ntests_eq_def+=1
            ntest_pyt.append(n)
        else:
            other_n+=1
            if n==len(d["tests"]): other_eq+=1
    R[f"{p}_pytest_len1"]=(pyt_len1,pyt_n); R[f"{p}_pytest_ntests_eq_deftest"]=(pyt_ntests_eq_def,pyt_n); R[f"{p}_other_ntests_eq_len"]=(other_eq,other_n)
    if ntest_pyt: R[f"{p}_pytest_ntests_dist"]=dist(ntest_pyt)
    for h in ["function","stdio"]:
        xs=[Ld[d["instance_id"]]["n_tests"] for d in full if d["harness"]==h]
        if xs: R[f"{p}_{h}_ntests_dist"]=dist(xs)
    R[f"{p}_time_limit"]={str(k):v for k,v in collections.Counter((d["harness"],d["time_limit_s"],d["memory_mb"]) for d in full).items()}
    R[f"{p}_test_keys"]={str(k):v for k,v in collections.Counter((d["harness"],tuple(sorted(d["tests"][0].keys()))) for d in full if d["tests"]).items()}
    R[f"{p}_learn_keys"]=list(learn[0].keys()); R[f"{p}_full_keys"]=list(full[0].keys())
    R[f"{p}_difficulty_model"]=dict(collections.Counter(str(d.get("difficulty_model")) for d in learn))
    # dup groups (whitespace normalised)
    def norm(s): return re.sub(r"\s+"," ",(s or "")).strip()
    for fld,fn in [("statement",lambda d:norm(d["statement"])),("reference",lambda d:norm(d.get("reference_solution") or "")),("tests",lambda d:json.dumps(d["tests"],sort_keys=True))]:
        c=collections.Counter(fn(d) for d in full if fn(d))
        R[f"{p}_dup_{fld}"]=(sum(1 for v in c.values() if v>1), sum(v for v in c.values() if v>1))
# cross core/ext
cf=files["t15_code_unittest"][0]; ef=files["t15_code_unittest_ext"][0]
def norm(s): return re.sub(r"\s+"," ",(s or "")).strip()
cs={norm(d["statement"]) for d in cf}; cr={norm(d["reference_solution"]) for d in cf if d["reference_solution"]}; ct={json.dumps(d["tests"],sort_keys=True) for d in cf}
R["ext_stmt_in_core"]=sum(1 for d in ef if norm(d["statement"]) in cs)
R["ext_ref_in_core"]=sum(1 for d in ef if norm(d["reference_solution"]) in cr)
R["ext_tests_in_core"]=sum(1 for d in ef if json.dumps(d["tests"],sort_keys=True) in ct)
json.dump(R, open("/scratch/r919a03/code_verl_test/data/processed/analysis/_verify2/v_index.json","w"), indent=1, ensure_ascii=False, default=str)
print(json.dumps(R, indent=1, ensure_ascii=False, default=str))
