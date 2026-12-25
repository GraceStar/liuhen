#!/bin/bash
# ──────────────────────────────────────────────
# 留痕 · 仅更新后端脚本
# ──────────────────────────────────────────────
# 适用场景：你只改了后端代码（Python），没动前端页面。
# 做的事：拉代码 → 安装/更新 Python 依赖 → 重启后端服务 → 健康检查
#
# 用法（在服务器上执行）：
#   bash /opt/liuhen/deploy/update-backend.sh
#
# 说明：
#   - 前端页面不用重新构建（省时间），Nginx 不用动
#   - 如果改了前端代码，请改用：bash /opt/liuhen/deploy/update.sh
# ──────────────────────────────────────────────

set -e   # 任何一步失败就立刻停止，避免“看起来更新了其实没成功”

PROJECT_DIR="/opt/liuhen"
BACKEND_DIR="$PROJECT_DIR/backend"
VENV_PIP="$BACKEND_DIR/venv/bin/pip"

echo "==================================="
echo "  留痕 · 后端更新"
echo "==================================="

# ── 1. 拉取最新代码 ──
echo "[1/3] 拉取 GitHub 最新代码..."
cd "$PROJECT_DIR"
git pull

# ── 2. 安装/更新 Python 依赖 ──
# requirements.txt 没变化时 pip 很快会跳过，不必担心每次都装很久
echo "[2/3] 检查 Python 依赖..."
"$VENV_PIP" install -q -r "$BACKEND_DIR/requirements.txt"

# ── 3. 重启后端服务 ──
echo "[3/3] 重启后端服务..."
systemctl restart liuhen

# 等 2 秒让服务起来，再做健康检查
sleep 2
STATUS=$(systemctl is-active liuhen)
echo "服务状态: $STATUS"
echo -n "健康检查: "
# -f 表示 HTTP 非 2xx 也算失败；-w 输出状态码
HTTP_CODE=$(curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:8000/ || true)
echo "HTTP $HTTP_CODE"

if [ "$STATUS" != "active" ] || [ "$HTTP_CODE" != "200" ]; then
    echo ""
    echo "❌ 后端没有正常启动，最近 20 行错误日志："
    tail -n 20 /var/log/liuhen/backend-error.log
    exit 1
fi

echo ""
echo "✅ 后端更新完成"
echo "最近日志："
tail -n 5 /var/log/liuhen/backend.log
