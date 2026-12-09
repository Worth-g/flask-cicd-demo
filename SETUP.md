# 详细配置步骤（无云服务器版，每步点哪里都写清楚了）

前置：只需要两个账号——GitHub + DockerHub，都是免费注册。
没有云服务器不影响：流水线的"部署"阶段在 GitHub 自己提供的临时服务器（runner）上
拉起容器做健康检查，照样是完整的"构建→推送→部署→验证"链路。

---

## 第 1 步：注册 DockerHub + 生成 Access Token（5 分钟）

1. 打开 https://hub.docker.com → 右上角 **Sign Up** 注册（用邮箱即可）
2. 注册完登录，点右上角**头像** → **Account settings**
3. 左侧菜单点 **Personal access tokens**
4. 点 **Generate new token**（或 Generate access token）
5. 弹窗里：
   - Description：填 `github-actions`
   - Access permissions / Permissions：选 **Read & Write**（必须带 Write，要推镜像）
6. 点 **Generate**
7. **立刻复制**弹出来的 token（`dckr_pat_` 开头那串）——只显示这一次，关掉就看不到了
   - 这串 = 待会儿 Secret 的 `DOCKERHUB_TOKEN`
   - 你的用户名 = Secret 的 `DOCKERHUB_USERNAME`

> 坑：别把网站登录密码当 token 填，流水线会报 401 unauthorized。

---

## 第 2 步：在 GitHub 建仓库（2 分钟）

1. 打开 https://github.com 登录（没账号先注册）
2. 右上角 **+** 号 → **New repository**
3. Repository name 填 `flask-cicd-demo`，选 **Public**（Private 也行，Public 免费用 Actions 不限时）
4. **不要**勾 "Add a README"，直接点绿色 **Create repository**
5. 建好后的空仓库页面先放着，第 4 步用

---

## 第 3 步：本地装好 Git（如果还没装）

1. powershell 里敲 `git --version`
2. 有版本号 → 跳过这步
3. 报"不是内部或外部命令" → 去 https://git-scm.com/download/win 下载安装，一路 Next 装完，重开 powershell 再验证

---

## 第 4 步：把项目推上 GitHub（第一次推送，故意先不配 Secrets）

目的：第一次让它红一次，拿到失败日志当产出物③（失败修复记录）。

在 powershell 里逐行执行：

```powershell
cd D:\HermesSpace\hw11-cicd
git init
git add .
git commit -m "first commit"
git branch -M main
git remote add origin https://github.com/你的用户名/flask-cicd-demo.git
git push -u origin main
```

- 第一次 push 会弹 GitHub 登录窗口 → 选 "Sign in with your browser" → 授权
- 推完去仓库 → **Actions** 标签页 → 点进 `CI/CD Pipeline` 这次运行
- `test` job 会绿；`build-push` job 的"登录 DockerHub"那步会红，报
  `Error response from daemon: unauthorized` 之类
- 把这段报错（点开红步骤，复制日志最后几十行）存到 FAILURE_LOG.md 的模板里
  → **产出物③ 到手**

---

## 第 5 步：配置 GitHub Secrets（只配 2 条，核心）

1. 打开你的仓库 → 顶部 **Settings**（齿轮）
2. 左侧栏往下拉 → **Secrets and variables** → **Actions**
3. 点绿色 **New repository secret**，逐条加（加完一条再点 New 加下一条）：

| Name 框填（一字不差，全大写） | Secret 框填 |
|---|---|
| `DOCKERHUB_USERNAME` | 你的 DockerHub 用户名 |
| `DOCKERHUB_TOKEN` | 第 1 步复制的 `dckr_pat_...` |

4. 加完列表里正好 2 行。名字必须和 ci-cd.yml 里引用的完全一致
5. 填错了点每行右边的铅笔图标可改

---

## 第 6 步：重新跑流水线 + 截图（产出物②）

1. 打开仓库 → **Actions** → 点刚才那次失败的运行 → 右上角 **Re-run jobs** → **Re-run all jobs**
   （或者随便改个文件再 push 一次，效果一样）
2. 这次三个 job 应该依次变绿：
   - `test` —— pytest 4 个测试通过
   - `build-push` —— 镜像构建并推到 DockerHub
   - `deploy-verify` —— runner 上拉起容器，健康检查 10 次探测全 200
3. 全绿后逐个点进 job 截图（下面截图清单）

**截图清单（产出物②，按顺序存）：**

1. Actions 页总览：`CI/CD Pipeline` 一次运行，三个 job 全绿
2. `test` job 展开图：能看到 `pytest -v` 输出 `4 passed`
3. `build-push` job 展开图：能看到"构建并推送镜像"步骤输出"已推送 …:latest"
4. `deploy-verify` job 展开图：能看到健康检查"部署验证通过"
5. DockerHub 镜像页：hub.docker.com → 头像 → My Profile，能看到 `flask-cicd-demo` 仓库和 `latest` tag

---

## 第 7 步：本地再验证一遍（可选加分项）

你本机已装 Docker Desktop（刚启动起来那下）。想加一张"本地部署验证"截图：

1. 开始菜单启动 **Docker Desktop**，等右下角鲸鱼图标变绿
2. powershell 执行：
   ```powershell
   cd D:\HermesSpace\hw11-cicd
   docker build -t flask-cicd-demo:local .
   docker run -d --name test-app -p 5000:5000 flask-cicd-demo:local
   curl http://localhost:5000/health
   ```
   看到 `{"healthy": true}` → 截图
3. 用完清理：
   ```powershell
   docker stop test-app; docker rm test-app
   ```

> 如果 `docker build` 拉不动 `python:3.11-slim`（网络问题），给 Docker Desktop 配代理：
> Settings → Resources → Proxies → 打开 Manual proxy configuration →
> Web Server 和 Secure Server 都填 `http://127.0.0.1:7890` → Apply & restart，再重试 build。

---

## 以后有了云服务器怎么升级

ci-cd.yml 文件最底下注释里留着完整的 SSH 部署 job，到时候：
1. 买/领一台服务器，装 Docker
2. Secrets 再加 3 条：`SERVER_HOST`、`SERVER_USER`、`SERVER_SSH_KEY`
3. 把 `deploy-verify` job 换成注释里的 `deploy` job
4. 推送 → 流水线直接部署到你的服务器
