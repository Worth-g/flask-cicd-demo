# 部署策略对比：蓝绿部署 vs 金丝雀发布

## 一句话区别

**蓝绿部署**：两套完整环境，**整批切换**，流量 0% → 100% 一步到位。
**金丝雀发布**：同一套环境里新旧版本**共存**，流量**按比例渐进**（1% → 10% → 50% → 100%）。

## 对比表

| 维度 | 蓝绿部署 | 金丝雀发布 |
|---|---|---|
| 切换方式 | 整批切换（0% → 100%） | 按比例渐进（1% → 10% → …） |
| 资源开销 | 高，要养两套完整环境 | 较低，先只多跑少量新版本实例 |
| 回滚速度 | 秒级，把流量切回旧环境即可 | 把新版本流量比例调回 0 即可 |
| 出问题影响面 | 切换瞬间全部用户命中新版本 | 只有 1% 先当"小白鼠"，爆炸半径小 |
| 能否收集真实流量指标 | 难，切换后才知道好坏 | 能，先看 1% 用户的错误率/延迟再决定 |
| 数据库兼容 | 新旧版本同时存在，schema 要双向兼容 | 同样要求兼容，且新旧共存时间更长 |
| 典型场景 | 内部系统、低频发布、想快速整体回滚 | 高流量线上服务、每天多次发布的大团队 |

## 怎么选

- 用户少、发布频率低 → **蓝绿**更省心：切过去，不对劲一秒切回来。
- 用户多、想用真实流量验证 → **金丝雀**：让 1% 用户先试，看监控没异常再放量。

## 金丝雀发布配置示例

GitHub Actions 里做金丝雀，核心思路是：部署新版本后**不马上全量切流**，而是按比例更新负载均衡权重，每档停一会儿观察健康检查，有异常自动回滚。下面给一个可跑通的示例（Nginx + 两个容器 + 手动确认放量）：

```yaml
# .github/workflows/canary.yml
name: Canary Release

on:
  workflow_dispatch:
    inputs:
      step:   # 手动选择放到哪个比例，观察一档没问题再手动点下一档
        description: "新版本流量比例"
        type: choice
        options: ["10", "50", "100", "rollback"]
        default: "10"

jobs:
  canary:
    runs-on: ubuntu-latest
    steps:
      - name: SSH 到服务器调整流量比例
        uses: appleboy/ssh-action@v1.0.3
        with:
          host: ${{ secrets.SERVER_HOST }}
          username: ${{ secrets.SERVER_USER }}
          key: ${{ secrets.SERVER_SSH_KEY }}
          script: |
            NEW_RATIO="${{ github.event.inputs.step }}"

            # rollback：新版本流量归零，只留旧版本
            if [ "$NEW_RATIO" = "rollback" ]; then
              docker stop flask-canary || true && docker rm flask-canary || true
              echo "set \$v1_weight 100; set \$v2_weight 0;" > /etc/nginx/conf.d/canary.conf
              nginx -s reload
              exit 0
            fi

            # 第一次放量时把金丝雀容器拉起来（run_number 作为镜像 tag）
            if ! docker ps | grep -q flask-canary; then
              docker pull ${{ secrets.DOCKERHUB_USERNAME }}/flask-cicd-demo:${{ github.run_number }}
              docker run -d --name flask-canary -p 5001:5000 --restart unless-stopped \
                ${{ secrets.DOCKERHUB_USERNAME }}/flask-cicd-demo:${{ github.run_number }}
            fi

            # 按比例写 Nginx 权重：v1=旧版本(稳定)，v2=金丝雀(新版本)
            OLD=$((100 - NEW_RATIO))
            echo "set \$v1_weight $OLD; set \$v2_weight $NEW_RATIO;" > /etc/nginx/conf.d/canary.conf
            nginx -s reload
            echo "金丝雀已放量到 ${NEW_RATIO}%"

      # 放量后观察 5 分钟健康检查，不对劲就退出非零让流水线标红
      - name: 观察金丝雀健康
        if: github.event.inputs.step != 'rollback'
        run: |
          for i in $(seq 1 10); do
            code=$(curl -s -o /dev/null -w "%{http_code}" http://${{ secrets.SERVER_HOST }}:5001/health)
            echo "第 $i 次探测: HTTP $code"
            [ "$code" = "200" ] || exit 1
            sleep 30
          done
          echo "金丝雀健康检查通过，可以继续放量"
```

配套的 Nginx 按权重分流（服务器上一次性配好）：

```nginx
upstream flask_pool {
    # 权重由 canary.conf 动态覆盖
    include /etc/nginx/conf.d/canary.conf;
    server 127.0.0.1:5000 weight=$v1_weight;   # 旧版本
    server 127.0.0.1:5001 weight=$v2_weight;   # 金丝雀
}

server {
    listen 80;
    location / {
        proxy_pass http://flask_pool;
    }
}
```

> 实际生产里金丝雀通常由 Istio / Nginx Ingress / 网关的灰度规则来做，这里是简化版，重在演示"按比例放量 + 观察 + 回滚"的思想。
