# 作业11：用AI辅助为容器化应用搭建 GitHub Actions CI/CD 流水线

仓库：https://github.com/Worth-g/flask-cicd-demo
镜像：https://hub.docker.com/r/00081000/flask-cicd-demo

## 产出物对照

| 作业要求 | 位置 |
|---|---|
| ① AI 生成的流水线 YAML | .github/workflows/ci-cd.yml |
| ② 流水线成功运行截图 | 截图清单见 screenshots/ 目录说明（Actions 页 5 张） |
| ③ 失败修复记录 | FAILURE_LOG.md |
| ④ 部署策略对比说明 | DEPLOY_STRATEGIES.md |

## 流水线结构

push 到 main 后自动执行，三个 job 串联（needs 依赖）：

1. test —— 装 Python 3.11 → pip 装依赖 → pytest 跑 4 个单元测试
2. build-push —— 测试通过后：登录 DockerHub → 构建镜像 → 推送（latest + run_number 双 tag）
3. deploy-verify —— 镜像推送后：runner 上 pull 最新镜像 → 起容器 → /health 健康检查探测，HTTP 200 即部署验证通过

注：本机无云服务器，deploy 阶段在 GitHub runner（临时 Ubuntu 服务器）上完成部署验证；
日后有服务器时，yml 底部注释里备有 SSH 部署 job 可直接替换。

## 实际运行记录（2026-12-09）

- 运行 #1（commit a51e782）：❌ test 通过，build-push 失败 —— Secrets 未配置，
  报错 `Username and password required`。日志已记录于 FAILURE_LOG.md
- 运行 #2（commit 779f8a8）：✅ 三个 job 全绿（test 12s / build-push 23s / deploy-verify 11s），
  镜像 `00081000/flask-cicd-demo:latest` 与 `:2` 成功推送 DockerHub，
  健康检查第 2 次探测 HTTP 200，`部署验证通过`

## 本地运行

```bash
pip install -r requirements.txt
pytest -v            # 4 passed
docker build -t flask-cicd-demo:local .
docker run -d -p 5000:5000 flask-cicd-demo:local
curl http://localhost:5000/health    # {"healthy": true}
```

## Secrets 配置（仓库 Settings → Secrets and variables → Actions）

| Name | 说明 |
|---|---|
| DOCKERHUB_USERNAME | DockerHub 用户名 |
| DOCKERHUB_TOKEN | DockerHub Personal Access Token（Read & Write 权限） |
