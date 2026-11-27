"""이미지 목록을 Docker Hub 레지스트리에 직접 조회해 검증한다 (docker 불필요).

목록에 오타가 하나라도 있으면 그 저장소의 인스턴스 전부가 실행 단계에서
`err="sif 없음"` 으로 떨어지고, 그건 인프라 실패로 분류돼 **학습이 조용히 멈춘다**.
pull 하기 전에 여기서 걸러낸다.

압축 크기(레이어 합)도 같이 재서 디스크 예산을 잡을 수 있게 한다.
.sif 는 압축이 풀린 상태라 보통 이 값의 1.5~2.5배가 된다.

    python build/verify_images.py
    LIST=... OUT=... python build/verify_images.py
"""
import concurrent.futures as cf
import json, os, sys, urllib.request, urllib.error

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

LIST = os.environ.get("LIST", "rl_v1/data/index/images_t15_code_swesmith.txt")
OUT = os.environ.get("OUT", "rl_v1/data/index/images_manifest.json")
ACCEPT = ("application/vnd.docker.distribution.manifest.v2+json, "
          "application/vnd.oci.image.manifest.v1+json, "
          "application/vnd.docker.distribution.manifest.list.v2+json, "
          "application/vnd.oci.image.index.v1+json")


def probe(img, tag="latest", timeout=30):
    repo = img.split(":")[0]
    if ":" in img:
        tag = img.split(":", 1)[1]
    try:
        u = (f"https://auth.docker.io/token?service=registry.docker.io"
             f"&scope=repository:{repo}:pull")
        tok = json.load(urllib.request.urlopen(u, timeout=timeout))["token"]
        req = urllib.request.Request(
            f"https://registry-1.docker.io/v2/{repo}/manifests/{tag}",
            headers={"Authorization": f"Bearer {tok}", "Accept": ACCEPT})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            m = json.load(r)
            digest = r.headers.get("Docker-Content-Digest", "")
        if "manifests" in m:                      # multi-arch index
            amd = [x for x in m["manifests"]
                   if (x.get("platform") or {}).get("architecture") == "amd64"]
            if not amd:
                return img, "no_amd64", 0, 0, digest
            req2 = urllib.request.Request(
                f"https://registry-1.docker.io/v2/{repo}/manifests/{amd[0]['digest']}",
                headers={"Authorization": f"Bearer {tok}", "Accept": ACCEPT})
            m = json.load(urllib.request.urlopen(req2, timeout=timeout))
        layers = m.get("layers", [])
        return img, "ok", len(layers), sum(x.get("size", 0) for x in layers), digest
    except urllib.error.HTTPError as e:
        return img, f"http_{e.code}", 0, 0, ""
    except Exception as e:
        return img, f"err_{type(e).__name__}", 0, 0, ""


def main():
    imgs = [l.strip() for l in open(LIST, encoding="utf-8") if l.strip()]
    print(f"{len(imgs)}종 조회 중...", flush=True)
    res = []
    with cf.ThreadPoolExecutor(max_workers=8) as ex:
        for r in ex.map(probe, imgs):
            res.append(r)
            mark = "OK " if r[1] == "ok" else "FAIL"
            print(f"  [{mark}] {r[0][:72]:72s} {r[3]/2**30:6.2f} GiB  {r[1]}", flush=True)

    ok = [r for r in res if r[1] == "ok"]
    tot = sum(r[3] for r in ok)
    print()
    print(f"확인 {len(ok)}/{len(imgs)}종   압축 합계 {tot/2**30:.1f} GiB")
    print(f"  .sif 예상 {tot/2**30*1.5:.0f}~{tot/2**30*2.5:.0f} GiB (압축 해제 배율 1.5~2.5)")
    bad = [r for r in res if r[1] != "ok"]
    if bad:
        print(f"\n조회 실패 {len(bad)}종 — pull 전에 반드시 해결할 것:")
        for r in bad:
            print(f"  {r[0]}  {r[1]}")

    json.dump({"images": [{"image": r[0], "status": r[1], "layers": r[2],
                           "compressed_bytes": r[3], "digest": r[4]} for r in res],
               "verified": len(ok), "total": len(imgs),
               "compressed_total_bytes": tot},
              open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(f"\n-> {OUT}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
