import json, os, collections, difflib, itertools, re
IDX="/scratch/r919a03/code_verl_test/sources/rl_code_v1/data/index"
full=[json.loads(l) for l in open(os.path.join(IDX,"t15_code_swesmith.full.jsonl"))]
by=collections.defaultdict(list)
for d in full: by[d["repo"]].append(d)
pairs=0; q=[]; 
for repo,ds in by.items():
    for a,b in itertools.combinations(ds,2):
        pairs+=1
        sm=difflib.SequenceMatcher(None,a["problem_statement"],b["problem_statement"],autojunk=False)
        if sm.quick_ratio()>0.9: q.append((repo,a["instance_id"],b["instance_id"],sm))
print("within-repo pairs:",pairs,"quick_ratio>0.9:",len(q))
real=[(r,a,b,sm.ratio()) for r,a,b,sm in q]
hi=[x for x in real if x[3]>0.9]
print("ratio>0.9:",len(hi)); 
for x in hi: print("  ",x)
def sh(s,n=5):
    w=re.findall(r"\w+",s.lower()); return {tuple(w[i:i+n]) for i in range(len(w)-n+1)}
S={d["instance_id"]:sh(d["problem_statement"]) for d in full}
j9=0;j5=0
for repo,ds in by.items():
    for a,b in itertools.combinations(ds,2):
        A=S[a["instance_id"]];B=S[b["instance_id"]]
        jj=len(A&B)/len(A|B) if A|B else 0
        j9+=jj>0.9; j5+=jj>0.5
print("jaccard>0.9:",j9,">0.5:",j5)
