#!/usr/bin/env bash
# 在指定的 DeerMind-M1 WSL 集群安装本机浏览器入口；可重复执行。
set -euo pipefail

directory=$(cd "$(dirname "$0")" && pwd)
kubeconfig=/root/.kube/deermind-m1.yaml
target=(--kubeconfig="$kubeconfig" --context=deermind-m1)

if [[ $(id -u) != 0 || ${WSL_DISTRO_NAME:-} != DeerMind-M1 ]]; then
  echo 'Run as root inside DeerMind-M1.' >&2
  exit 1
fi
bash "$directory/../../../../scripts/check-target.sh" \
  --kubeconfig "$kubeconfig" --context deermind-m1 --namespace deermind-m1

# HelmChartConfig 的 valuesContent 是一个整体，不能覆盖其他维护者的配置。
owner=$(kubectl "${target[@]}" -n kube-system get helmchartconfig traefik --ignore-not-found \
  -o 'go-template={{.metadata.name}}:{{index .metadata.labels "app.kubernetes.io/managed-by"}}')
if [[ -n "$owner" && "$owner" != traefik:deermind-local-ingress ]]; then
  echo 'Existing Traefik overrides need merging before installation.' >&2
  exit 1
fi
if ! systemctl is-active --quiet deermind-ingress.socket && [[ -n $(ss -H -lnt 'sport = :5184') ]]; then
  echo 'Port 5184 is in use. Check the existing listener before installation.' >&2
  exit 1
fi

kubectl "${target[@]}" apply --server-side --field-manager=deermind-local-ingress \
  -f "$directory/traefik.yaml"

unit_directory=/etc/systemd/system
if ! cmp -s "$directory/deermind-ingress.socket" "$unit_directory/deermind-ingress.socket" ||
  ! cmp -s "$directory/deermind-ingress.service" "$unit_directory/deermind-ingress.service"; then
  if systemctl is-active --quiet deermind-ingress.socket; then
    systemctl stop deermind-ingress.socket deermind-ingress.service
  fi
  install -m 0644 "$directory/deermind-ingress."{socket,service} "$unit_directory/"
fi
systemctl daemon-reload
systemctl enable --now deermind-ingress.socket

# Helm 控制器异步更新 Traefik；等穿过路由的实际请求成功才算就绪。
curl --noproxy '*' --fail --silent --show-error --output /dev/null \
  --retry 60 --retry-all-errors --retry-delay 2 --retry-max-time 120 --max-time 4 \
  http://127.0.0.1:5184/admin/
echo 'Ready: http://127.0.0.1:5184/admin/  http://127.0.0.1:5184/student/'
