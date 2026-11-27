#!/bin/bash
set -uo pipefail; cd /scratch/r919a03/code_verl_test/release
echo "start $(date -Is)"
zip -y -u -0 code_rl_verl_bundle_v3.zip $(cat _symlinks.txt) 2>&1 | tail -3
echo "zip rc=$? $(date -Is)"
unzip -l code_rl_verl_bundle_v3.zip | grep -c "ut_venv/bin/python"
sha256sum code_rl_verl_bundle_v3.zip | tee code_rl_verl_bundle_v3.zip.sha256; ls -la code_rl_verl_bundle_v3.zip
echo "end $(date -Is)"
