#!/bin/bash
set -uo pipefail
cd /scratch/r919a03/code_verl_test/release
B=code_rl_verl_bundle_v3
echo "start $(date -Is)"
rsync -a --info=progress2 ../environments/sif/ $B/environments/sif/ 2>&1 | tail -1
rsync -a ../environments/ut_venv/ $B/environments/ut_venv/
rsync -a ../environments/cache_v4/ $B/environments/cache_v4/
echo "copied $(date -Is)"; du -sh $B
rm -f $B.zip; zip -r -q -0 $B.zip $B -x "*/__pycache__/*" && echo "zipped $(date -Is)"
sha256sum $B.zip | tee $B.zip.sha256; ls -la $B.zip; echo "end $(date -Is)"
