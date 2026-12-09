# 产出物清单 & 失败修复记录模板

## 产出物对照表

| 作业要求 | 对应文件 | 怎么变成"可提交" |
|---|---|---|
| ① AI 生成的流水线 YAML | `.github/workflows/ci-cd.yml` | 已经写好，原样提交 |
| ② 流水线成功运行截图 | （推送后自己截） | 见下方截图清单 |
| ③ 失败修复记录 | `FAILURE_LOG.md` | 第一次推送故意不配 Secrets，拿到报错后按模板填 |
| ④ 部署策略对比说明 | `DEPLOY_STRATEGIES.md` | 已经写好 |

## 截图清单（按顺序截，对应流水线各阶段）

1. **Secrets 配置页**：Settings → Secrets and variables → Actions，5 条 secret 都在列表里（值会打码，放心截）
2. **Actions 页总览**：CI/CD Pipeline 一次运行，三个 job（test / build-push / deploy）都打了绿勾
3. **test job 展开图**：能看见 `pytest -v` 那一步的输出（几条 passed）
4. **build-push job 展开图**：能看见 `docker/build-push-action` 那步输出"已推送 …:latest"
5. **deploy job 展开图**：SSH 步骤的输出（pull / stop / rm / run）
6. **验证部署**：浏览器开 `http://<服务器IP>:5000/health` 返回 `{"healthy": true}`
7. **DockerHub 镜像页**：你的仓库下有 `flask-cicd-demo`，tags 里有 latest 和 build 号

## 失败修复记录模板（FAILURE_LOG.md）

把第一次真实失败照抄下来就是产出物③，格式：

```markdown
## 失败 1：登录 DockerHub 401 unauthorized

- **发生在哪个 job/步骤**：build-push → 登录 DockerHub
- **完整报错日志**（粘贴关键几十行）：
  Error response from daemon: Get "https://registry-1.docker.io/v2/": unauthorized
- **原因分析**：DOCKERHUB_TOKEN 没配置 / 配的是登录密码而不是 Access Token
- **怎么修复**：DockerHub → Account Settings → Security → New Access Token（Read/Write），
  重新生成并更新到 GitHub Secrets 的 DOCKERHUB_TOKEN
- **修复后结果**：重跑 workflow，该步骤变绿
```

常见踩坑对照（拿去排查）：

| 报错关键词 | 大概率原因 |
|---|---|
| unauthorized / denied | DockerHub token 错或没配 |
| Load key "invalid format" | SSH 私钥复制时丢了首尾行或换行 |
| Permission denied (publickey) | 公钥没加到服务器 authorized_keys |
| Connection timed out | 服务器安全组没开 22 端口（或 5000 端口） |
| manifest unknown | 镜像 tag 推错了，deploy 拉不到 |
