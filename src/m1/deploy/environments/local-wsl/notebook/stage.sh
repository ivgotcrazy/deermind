#!/usr/bin/env bash
# 仅在 DeerMind-M1 中运行。默认只读。快照和恢复状态保存在 WSL 私有目录。
set -euo pipefail
umask 077
cd "$(dirname "$0")"
export KUBECONFIG=/etc/rancher/k3s/k3s.yaml
[[ ${WSL_DISTRO_NAME:-} == DeerMind-M1 && $(kubectl config current-context) == default ]]
source_db=deermind_task_text
stage_db=deermind_nb_01
batch=36b85bc6-2750-4715-ae93-57cd057cf993
work="/root/.local/state/deermind-notebook/$batch"
mkdir -p "$work"
exec 8>"$work/lock"
flock -n 8
pg() {
  kubectl --namespace deermind-m1 exec -i deermind-postgres-0 -- "$@"
}
sql() {
  local db=$1
  shift
  pg psql -X -q -At -U postgres -d "$db" -v ON_ERROR_STOP=1 "$@"
}
inventory() {
  sql "$1" <inventory.sql >"$work/$1.inventory"
  sha256sum "$work/$1.inventory" | cut -d ' ' -f1
}
manifest=$(inventory "$source_db")
head -n 1 "$work/$source_db.inventory"
echo "source=$source_db batch=$batch target=$stage_db manifest=$manifest"
if [[ $# == 0 ]]; then exit 0; fi
if [[ $# != 3 || $1 != stage || $2 != "$stage_db" || $3 != "$manifest" ]]; then
  echo "Expected stage TARGET CURRENT_MANIFEST" >&2
  exit 2
fi
if [[ -s "$work/manifest" ]]; then
  [[ $(cat "$work/manifest") == "$manifest" ]]
else
  [[ -z $(sql postgres -c "SELECT datname FROM pg_database WHERE datname='$stage_db'") ]]
  echo "$manifest" >"$work/manifest"
fi
if [[ ! -e "$work/source.dump" ]]; then
  pg pg_dump -U postgres -Fc -d "$source_db" >"$work/source.partial"
  # --list 只读文件头，kubectl 会因剩余输入未被消费而超时。用完整恢复和逐表核对验证。
  [[ -s "$work/source.partial" ]]
  mv "$work/source.partial" "$work/source.dump"
fi
if [[ -z $(sql postgres -c "SELECT datname FROM pg_database WHERE datname='$stage_db'") ]]; then
  pg createdb -U postgres -T template0 -O deermind_migrator "$stage_db"
  sql postgres -c "REVOKE CONNECT ON DATABASE $stage_db FROM PUBLIC; GRANT CONNECT ON DATABASE $stage_db TO deermind_app"
fi
if [[ -z $(sql "$stage_db" -c "SELECT to_regclass('public.alembic_version')") ]]; then
  pg pg_restore --exit-on-error -1 -U postgres -d "$stage_db" <"$work/source.dump"
fi
if [[ -z $(sql "$stage_db" -c "SELECT to_regclass('notebook_rebuild.run')") ]]; then
  restored=$(inventory "$stage_db")
  if [[ $restored != "$manifest" ]]; then
    echo "Snapshot differs from source. Stopping." >&2
    diff -u "$work/$source_db.inventory" "$work/$stage_db.inventory" || true
    exit 1
  fi
  sql "$stage_db" -v manifest="$manifest" -v batch="$batch" -v app=deermind_app <freeze.sql
fi
state=$(sql "$stage_db" -c "SELECT phase FROM notebook_rebuild.run WHERE batch_id='$batch' AND manifest='$manifest'")
[[ -n $state ]]
echo "stage=$state"
