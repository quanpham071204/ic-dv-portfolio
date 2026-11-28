#!/usr/bin/env bash
set -eu
exec 9>/home/quanpham071204/.openlane.lock
flock -n 9
for variant in s1 s2; do
    tag="dry-T047-$variant"
    test ! -e "/home/quanpham071204/soc-teleport/SoC/openlane/soc/runs/$tag"
    test -z "$(docker ps -q)"
    set +e
    docker run --rm --network=none --pull=never --memory=8g --user "$(id -u):$(id -g)" -e PYTHONDONTWRITEBYTECODE=1 --label "t047.screen=$tag" -v /home/quanpham071204/soc-teleport/SoC:/work:ro -v /home/quanpham071204/m6-pdk:/pdk:ro -v /home/quanpham071204/soc-teleport/SoC/openlane/soc/runs:/work/openlane/soc/runs:rw -w /work ghcr.io/efabless/openlane2:2.3.10@sha256:37c3bd4ea0534a276cb2deb88d601044857bad2807b9bc5b36efe9d02c62624e python3 /work/openlane/soc/flow_t040.py --pdk-root /pdk --pdk sky130A --scl sky130_fd_sc_hd --jobs 4 --run-tag "$tag" --to Yosys.JsonHeader "/work/openlane/soc/config-T047-$variant.json" > "/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T047/$tag.log" 2>&1
    status=$?
    set -e
    echo "$status" > "/home/quanpham071204/soc-teleport/SoC/reports/m6-l2/soc-T047/$tag.exit.txt"
    test "$status" = 0 || exit "$status"
done
