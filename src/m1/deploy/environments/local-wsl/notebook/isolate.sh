#!/usr/bin/env bash
# 只建立初始隔离副本。原文件卷只读挂载，目标与源的凭据引用一致。
set -euo pipefail
umask 077
here=$(cd "$(dirname "$0")" && pwd)
envdir=$(dirname "$here")
chart="$envdir/../../helm/application"
nats="$envdir/../../../../../.tmp/e01-02/charts/nats-2.15.2.tgz"
work=/root/.local/state/deermind-notebook/36b85bc6-2750-4715-ae93-57cd057cf993
export KUBECONFIG=/etc/rancher/k3s/k3s.yaml
[[ ${WSL_DISTRO_NAME:-} == DeerMind-M1 && $(kubectl config current-context) == default ]]
[[ $# == 2 && $1 == deermind_nb_01 && $2 == "$(cat "$work/manifest")" ]]
cd "$work"
exec 8>lock
flock -n 8
ns=deermind-m1
k() { kubectl -n "$ns" "$@"; }
[[ $(k exec deermind-postgres-0 -- psql -U postgres -d deermind_nb_01 -Atc "SELECT phase FROM notebook_rebuild.run WHERE manifest='$2'") == staged ]]
[[ -s $nats && ! -e launched ]]
helm upgrade --install dm-nb-nats "$nats" -n "$ns" -f "$envdir/nats.values.yaml" \
  --set fullnameOverride=dm-nb-nats --wait --timeout 8m
sed 's/name: deermind-files/name: dm-nb-files/' "$envdir/files-pvc.yaml" | k apply -f -
if [[ -z $(k get pod dm-nb-copy --ignore-not-found -o name) ]]; then
  k create -f "$here/copy.yaml"
fi
k wait pod/dm-nb-copy --for=jsonpath='{.status.phase}'=Succeeded --timeout=900s || {
  k logs dm-nb-copy
  exit 1
}
k logs dm-nb-copy
helm get values deermind-app -n "$ns" -o json >original.json
python3 - <<'PY'
import json
from pathlib import Path
v=json.loads(Path("original.json").read_text())
assert v["database"]["name"]=="deermind_task_text"
assert v["filesClaim"]=="deermind-files"
assert v["messaging"]["address"]=="nats://deermind-nats:4222"
assert v["temporal"]["namespace"]=="dm-local-wsl"
assert v["modelProvider"]=="deepseek"
v["database"]["name"]="deermind_nb_01"
v["filesClaim"]="dm-nb-files"
v["messaging"]["address"]="nats://dm-nb-nats:4222"
v["temporal"].update(namespace="dm-nb-01",taskQueue="dm.nb01.application")
Path("isolated.json").write_text(json.dumps(v))
PY
helm upgrade --install dm-nb-init "$chart" -f isolated.json -n "$ns" \
  --set initializeNamespace=true --wait --wait-for-jobs --timeout 5m
helm upgrade --install dm-nb "$chart" -f isolated.json -n "$ns" --wait --timeout 12m
touch launched
k get deployment -l app.kubernetes.io/instance=dm-nb
