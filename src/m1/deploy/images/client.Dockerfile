FROM nginx:1.30.6-alpine@sha256:901e593c95dc85f5a729f5765516321366ef4ac401821431d408897e95287d0a

COPY --chown=101:101 dist/ /usr/share/nginx/html/
USER 101:101
EXPOSE 8080
# Chart 提供非 root 的 Nginx 配置，并将同源 API 请求转发给后端。
ENTRYPOINT ["nginx", "-g", "daemon off;"]
