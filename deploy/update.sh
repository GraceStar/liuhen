#!/bin/bash
# 留痕 · 更新脚本 - 拉取最新代码并重新部署（前端 + 后端）
# 用法（在服务器上）：bash /opt/liuhen/deploy/update.sh
# 只改了后端？用更快的 deploy/update-backend.sh

set -e

echo "==================================="
echo "  留痕 (Liuhen) 更新"
echo "==================================="

cd /opt/liuhen
git pull

# 重新构建前端
echo "[1/3] 构建前端..."
cd frontend
npm install
npm run build

# 安装/更新后端依赖（新增 Python 包时也能生效）
echo "[2/3] 检查后端依赖..."
/opt/liuhen/backend/venv/bin/pip install -q -r /opt/liuhen/backend/requirements.txt

# 重启后端
echo "[3/3] 重启服务..."
cd ..
systemctl restart liuhen
systemctl reload nginx

sleep 2
echo ""
echo "✅ 更新完成"
echo "后端状态：$(systemctl is-active liuhen)"
echo -n "健康检查：HTTP "
curl -s -o /dev/null -w "%{http_code}\n" http://127.0.0.1:8000/ || true
