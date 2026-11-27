#!/bin/bash
# waits until the user has authorized the 'gdrive' rclone remote, then uploads the full bundle (+ light zip, sha256 files)
R=~/.local/bin/rclone; cd /scratch/r919a03/code_verl_test/release
until $R lsd gdrive: >/dev/null 2>&1; do sleep 30; done
echo "authorized $(date -Is)"
$R mkdir gdrive:code_rl_bundle
$R copy code_rl_verl_bundle_v4_single.zip gdrive:code_rl_bundle/ --drive-chunk-size 256M --transfers 1 --stats 60s --stats-one-line 2>&1 | tail -5
$R copy code_rl_verl_bundle_v4_single.zip.sha256 gdrive:code_rl_bundle/
$R copy code_rl_verl_bundle_v4_single_light.zip gdrive:code_rl_bundle/ --stats-one-line 2>&1 | tail -2
$R copy code_rl_verl_bundle_v4_single_light.zip.sha256 gdrive:code_rl_bundle/
echo "--- remote listing"; $R ls gdrive:code_rl_bundle/; $R sha256sum gdrive:code_rl_bundle/code_rl_verl_bundle_v4_single.zip 2>&1 | tail -1
echo "done $(date -Is)"
