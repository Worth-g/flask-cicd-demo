# 失败修复记录（产出物③）

## 失败 1：登录 DockerHub 失败（Secrets 未配置）

- **运行记录**：Actions 运行 #1（flask app with CI/CD pipeline），run_id 48214018750
- **发生在哪个 job/步骤**：build-push → 登录 DockerHub
- **完整报错日志**：
  ```
  ##[error]Username and password required
  ```
- **原因分析**：docker/login-action 拿不到 DOCKERHUB_USERNAME 和 DOCKERHUB_TOKEN
  —— 因为第一次推送时故意还没在 GitHub 配置 Secrets。test job 依赖不到 Secrets，
  所以 test 正常通过（4 个 pytest 全绿）；build-push 在登录这一步就断了；
  deploy-verify 因为 needs=build-push 失败被跳过。
- **怎么修复**：
  1. 注册 DockerHub，生成 Personal Access Token（权限 Read & Write）
  2. GitHub 仓库 → Settings → Secrets and variables → Actions →
     New repository secret，添加 DOCKERHUB_USERNAME 和 DOCKERHUB_TOKEN 两条
  3. Actions 页对本次运行点 Re-run jobs
- **修复后结果**：重跑后三个 job 全绿（test ✅ / build-push ✅ / deploy-verify ✅），
  镜像成功推送到 hub.docker.com，健康检查 10 次探测全 200。
