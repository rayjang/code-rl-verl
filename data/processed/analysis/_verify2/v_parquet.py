import json, re, os, sys, collections, statistics
import pyarrow.parquet as pq
PQ="/scratch/r919a03/code_verl_test/sources/rl_code_v1/data/parquet"
IDX="/scratch/r919a03/code_verl_test/sources/rl_code_v1/data/index"
def load(p): return [json.loads(l) for l in open(os.path.join(IDX,p), encoding="utf-8")]
learn={}
for tag in ["t15_code_swesmith","t15_code_unittest","t15_code_unittest_ext","t15_code_r2e"]:
    for d in load(f"{tag}.learnable.jsonl"): learn[d["instance_id"]]=(tag,d)
fullut={}
for tag in ["t15_code_unittest","t15_code_unittest_ext"]:
    for d in load(f"{tag}.full.jsonl"): fullut[d["instance_id"]]=d
fullswe={d["instance_id"]:d for d in load("t15_code_swesmith.full.jsonl")}
def pct(xs,q):
    xs=sorted(xs); k=(len(xs)-1)*q; f=int(k); c=min(f+1,len(xs)-1); return xs[f]+(xs[c]-xs[f])*(k-f)
def dist(xs):
    xs=sorted(xs); return dict(min=xs[0],median=statistics.median(xs),p75=pct(xs,.75),p90=pct(xs,.9),p99=pct(xs,.99),max=xs[-1],n=len(xs))
R={}
os.listdir(PQ); R["files"]=sorted(os.listdir(PQ))
alltabs={}
for f in ["t15_code_rl_core_train","t15_code_rl_core_val","t15_code_rl_extended_train"]:
    pf=pq.ParquetFile(os.path.join(PQ,f+".parquet"))
    R[f+"_schema"]=str(pf.schema_arrow)
    R[f+"_created_by"]=str(pf.metadata.created_by); R[f+"_row_groups"]=pf.metadata.num_row_groups
    t=pf.read().to_pylist(); alltabs[f]=t
    R[f+"_rows"]=len(t)
    R[f+"_data_source"]=dict(collections.Counter(r["data_source"] for r in t))
    R[f+"_variant"]=dict(collections.Counter(r["extra_info"]["variant_type"] for r in t))
    R[f+"_split"]=dict(collections.Counter(r["extra_info"]["split"] for r in t))
    R[f+"_style"]=dict(collections.Counter(r["reward_model"]["style"] for r in t))
    R[f+"_ability"]=dict(collections.Counter(r["ability"] for r in t))
    R[f+"_task_tag"]=dict(collections.Counter((r["extra_info"]["task_tag"],r["extra_info"]["rubric_profile"]) for r in t))
    R[f+"_task_tag"]={str(k):v for k,v in R[f+"_task_tag"].items()}
    R[f+"_srcmeta"]=dict(collections.Counter(r["_source_meta"]["dataset"] for r in t))
    R[f+"_gt_eq_iid_eq_index"]=sum(1 for r in t if r["reward_model"]["ground_truth"]==r["extra_info"]["instance_id"]==r["extra_info"]["index"])
    R[f+"_nmsgs"]=dict(collections.Counter(len(r["prompt"]) for r in t))
    R[f+"_roles"]=dict(collections.Counter(tuple(m["role"] for m in r["prompt"]) for r in t)); R[f+"_roles"]={str(k):v for k,v in R[f+"_roles"].items()}
    R[f+"_empty_msgs"]=sum(1 for r in t for m in r["prompt"] if not (m["content"] or "").strip())
    R[f+"_empty_prompt"]=sum(1 for r in t if not r["prompt"])
    # joins
    miss=0; mism=collections.Counter(); joined=collections.Counter()
    for r in t:
        iid=r["extra_info"]["instance_id"]
        if iid not in learn: miss+=1; continue
        tag,l=learn[iid]; joined[tag]+=1; ei=r["extra_info"]
        for k in ["p_hat","difficulty_band","n_f2p","n_p2p","n_tests","harness","lang","image_name","repo","context_bucket","exec_backend","p_hat_source","difficulty_0_10"]:
            lv=l.get(k); ev=ei.get(k)
            if k in ("n_f2p","n_p2p","n_tests","context_bucket","difficulty_0_10"):
                if lv is None: lv=0 if k!="difficulty_0_10" else lv
            if k in ("harness","lang","image_name","repo","exec_backend"):
                if lv is None: lv=""
            if lv!=ev and not (lv is None and ev is None): mism[k]+=1
    R[f+"_join_missing"]=miss; R[f+"_joined_by_tag"]=dict(joined); R[f+"_extra_info_mismatch"]=dict(mism)
    # unittest details
    ut=[r for r in t if r["data_source"].startswith("t15_unittest")]
    R[f+"_ut_image_repo"]=dict(collections.Counter((r["extra_info"]["image_name"],r["extra_info"]["repo"],r["extra_info"]["n_f2p"],r["extra_info"]["n_p2p"]) for r in ut)); R[f+"_ut_image_repo"]={str(k):v for k,v in R[f+"_ut_image_repo"].items()}
    R[f+"_ut_user_eq_statement"]=(sum(1 for r in ut if r["prompt"][1]["content"]==fullut[r["extra_info"]["instance_id"]]["statement"]), len(ut))
    ep=[r for r in ut if fullut[r["extra_info"]["instance_id"]].get("entry_point")]
    R[f+"_ut_entry_rows"]=len(ep)
    R[f+"_ut_entry_absent_from_prompt"]=sum(1 for r in ep if fullut[r["extra_info"]["instance_id"]]["entry_point"] not in "".join(m["content"] for m in r["prompt"]))
    R[f+"_ut_sys_variants"]=dict(collections.Counter(r["prompt"][0]["content"] for r in ut))
    # rubrics
    R[f+"_rubric_n"]=dict(collections.Counter(len(r["extra_info"]["rubrics"]) for r in t))
    R[f+"_rubric_tags"]=dict(collections.Counter((x["tags"]["reward"],x["tags"]["judge"],x["tags"]["inject"]) for r in t for x in r["extra_info"]["rubrics"])); R[f+"_rubric_tags"]={str(k):v for k,v in R[f+"_rubric_tags"].items()}
    R[f+"_rubric_define_names_rows"]=sum(1 for r in t if any("Define exactly these names" in x["criterion"] for x in r["extra_info"]["rubrics"]))
    # prompt lengths
    L=[sum(len(m["content"]) for m in r["prompt"]) for r in t]
    R[f+"_len_all"]=dist(L)
    for ds in set(r["data_source"] for r in t):
        R[f+f"_len_{ds}"]=dist([sum(len(m["content"]) for m in r["prompt"]) for r in t if r["data_source"]==ds])
    R[f+"_gt30k_tok"]=sum(1 for x in L if x/3.5>30000); R[f+"_gt32768_tok"]=sum(1 for x in L if x/3.5>32768)
    R[f+"_gt30k_by_variant"]=dict(collections.Counter(r["extra_info"]["variant_type"] for r,x in zip(t,L) if x/3.5>30000))
    R[f+"_gt32768_by_variant"]=dict(collections.Counter(r["extra_info"]["variant_type"] for r,x in zip(t,L) if x/3.5>32768))
    for v in ["swe_32k","swe_64k","swe_128k"]:
        xs=[x for r,x in zip(t,L) if r["extra_info"]["variant_type"]==v]
        if xs: R[f+f"_len_{v}"]=dist(xs)
    # SWE details
    swe=[r for r in t if r["data_source"]=="t15_repo_patch"]
    if swe:
        R[f+"_swe_verdict"]=dict(collections.Counter(learn[r["extra_info"]["instance_id"]][1]["judge_verdict"] for r in swe))
        R[f+"_swe_sys_search_replace"]=sum(1 for r in swe if "SEARCH" in r["prompt"][0]["content"] and "<solution>" in r["prompt"][0]["content"])
        R[f+"_swe_user_diff_block"]=sum(1 for r in swe if "```diff" in r["prompt"][1]["content"][-800:])
        R[f+"_swe_user_tail_search_replace"]=sum(1 for r in swe if "SEARCH" in r["prompt"][1]["content"][-800:])
        R[f+"_swe_sys_variants"]=len(set(r["prompt"][0]["content"] for r in swe))
        R[f+"_swe_sys_len"]=len(swe[0]["prompt"][0]["content"])
        R[f+"_swe_sys_text"]=swe[0]["prompt"][0]["content"]
        R[f+"_swe_tail_en"]=next(r["prompt"][1]["content"][-500:] for r in swe if r["extra_info"]["lang"]=="en")
        R[f+"_swe_tail_ko"]=next(r["prompt"][1]["content"][-400:] for r in swe if r["extra_info"]["lang"]=="ko")
        R[f+"_swe_repos"]=sorted({r["extra_info"]["repo"] for r in swe})
        R[f+"_swe_rubric5"]=[x["criterion"] for x in swe[0]["extra_info"]["rubrics"]]
        # snapshot probes
        nfiles=[]; f2p_shown=0; gold_in=0; anytest=0; f2p_not=[]
        for r in swe:
            u=r["prompt"][1]["content"]; iid=r["extra_info"]["instance_id"]; fd=fullswe[iid]
            m=re.search(r"Files included \((\d+)\)", u); n=int(m.group(1)) if m else -1; nfiles.append(n)
            files=set(re.findall(r"^\[FILE\] (\S+)", u, re.M))
            f2pf={x.split("::")[0] for x in fd["FAIL_TO_PASS"]}
            if f2pf & files: f2p_shown+=1
            else: f2p_not.append(iid)
            gp=set(re.findall(r"^diff --git a/(\S+) b/", fd["gold_patch"], re.M))
            if gp<=files: gold_in+=1
            if any(re.search(r"(^|/)(tests?|testing)/|(^|/)test_[^/]*\.py$|_test\.py$", x) for x in files): anytest+=1
        R[f+"_swe_snapshot_nfiles"]=dist(nfiles); R[f+"_swe_f2p_shown"]=f2p_shown; R[f+"_swe_f2p_not_shown"]=f2p_not; R[f+"_swe_gold_in_snapshot"]=gold_in; R[f+"_swe_any_test_in_snapshot"]=anytest
        R[f+"_swe_user_issue_is_ko"]=sum(1 for r in swe if r["extra_info"]["lang"]=="ko" and fullswe[r["extra_info"]["instance_id"]]["problem_statement_ko"] in r["prompt"][1]["content"])
        R[f+"_swe_user_issue_is_en"]=sum(1 for r in swe if r["extra_info"]["lang"]=="en" and fullswe[r["extra_info"]["instance_id"]]["problem_statement"] in r["prompt"][1]["content"])
        R[f+"_swe_lang"]=dict(collections.Counter(r["extra_info"]["lang"] for r in swe))
        R[f+"_swe_shortest"]=min(((sum(len(m["content"]) for m in r["prompt"]),r["extra_info"]["instance_id"],r["extra_info"]["variant_type"]) for r in swe))
# cross-file
tr=alltabs["t15_code_rl_core_train"]; va=alltabs["t15_code_rl_core_val"]; ex=alltabs["t15_code_rl_extended_train"]
ids=lambda t:{r["extra_info"]["instance_id"] for r in t}
R["overlap_train_val"]=len(ids(tr)&ids(va)); R["overlap_train_ext"]=len(ids(tr)&ids(ex)); R["overlap_val_ext"]=len(ids(va)&ids(ex))
R["val_frac_core"]=round(len(va)/(len(tr)+len(va)),4)
R["val_frac_swe"]=round(sum(1 for r in va if r["data_source"]=="t15_repo_patch")/751,4)
R["val_frac_ut"]=round(sum(1 for r in va if r["data_source"]!="t15_repo_patch")/5927,4)
trrepos={r["extra_info"]["repo"] for r in tr if r["data_source"]=="t15_repo_patch"}; varepos={r["extra_info"]["repo"] for r in va if r["data_source"]=="t15_repo_patch"}
R["val_swe_repos"]=len(varepos); R["val_swe_repos_in_train"]=len(varepos&trrepos)
allrows=[(f,r) for f,t in alltabs.items() for r in t]
notin=set(learn)-{r["extra_info"]["instance_id"] for _,r in allrows}
R["index_not_in_parquet"]=dict(collections.Counter(learn[i][0] for i in notin))
# identical prompts
pk=collections.defaultdict(list)
for f,r in allrows: pk[json.dumps([m["content"] for m in r["prompt"]])].append((f,r["extra_info"]["instance_id"]))
groups=[v for v in pk.values() if len(v)>1]
R["identical_prompt_groups"]=len(groups)
R["identical_prompt_groups_detail"]=groups
R["identical_prompt_span_types"]=dict(collections.Counter(tuple(sorted({f for f,_ in g})) for g in groups)); R["identical_prompt_span_types"]={str(k):v for k,v in R["identical_prompt_span_types"].items()}
vau={r["prompt"][1]["content"]:r["extra_info"]["instance_id"] for r in va}
tru=collections.defaultdict(list)
for r in tr: tru[r["prompt"][1]["content"]].append(r["extra_info"]["instance_id"])
R["val_user_in_train"]=[(vau[u],tru[u]) for u in vau if u in tru]
# do the identical-prompt pairs share tests?
sh=[]
for g in groups:
    ts={json.dumps(fullut[i]["tests"],sort_keys=True) for _,i in g if i in fullut}
    sh.append((len(g),len(ts)))
R["identical_prompt_groups_distinct_tests"]=sh
json.dump(R, open("/scratch/r919a03/code_verl_test/data/processed/analysis/_verify2/v_parquet.json","w"), indent=1, ensure_ascii=False, default=str)
for k,v in R.items():
    if k.endswith("_schema") or k.endswith("_sys_text"): continue
    print(k, "=>", json.dumps(v, ensure_ascii=False, default=str)[:1500])
