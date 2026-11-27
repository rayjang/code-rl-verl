# Full bundle (28 GB, includes the 20 container images and the base-tree cache)

The repository itself holds the light bundle (data, code, configs, sandbox venv, manifests; images are re-pullable with
`scripts/pull_images.sh`). The complete zip is attached to the GitHub Release `v4-single` as 1.9 GB parts:

```bash
# download all parts of the release, then:
cat code_rl_verl_bundle_v4_single.zip.part-* > code_rl_verl_bundle_v4_single.zip
sha256sum -c full.sha256          # 27ca7b6fe9babdc9dd2b42d9fec30700f26acddc44c1db61b1c3e6c31a16a172
unzip code_rl_verl_bundle_v4_single.zip
```
Each part has its own checksum in `parts.sha256`.
