#!/bin/bash
set -uo pipefail; cd /scratch/r919a03/code_verl_test/release; B=code_rl_verl_bundle_v4_single
echo "start $(date -Is)"; rm -f $B.zip
zip -r -y -q -0 $B.zip $B -x "*/__pycache__/*" "*/.pytest_cache/*" && echo "zipped $(date -Is)"
sha256sum $B.zip | tee $B.zip.sha256; ls -la $B.zip; unzip -l $B.zip | tail -1; echo "end $(date -Is)"
