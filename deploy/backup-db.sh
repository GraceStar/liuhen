#!/bin/bash
# 留痕 · 每日数据库备份脚本（只做备份，不改 SSH / 防火墙 / 系统配置）
# 用法（在服务器上以 root 执行）：bash /opt/liuhen/deploy/backup-db.sh
# 效果：每天 04:30 把 /opt/liuhen/backend/liuhen.db 热备份到 /opt/backups/liuhen/，保留 14 天
set -euo pipefail

if [ "$(id -u)" -ne 0 ]; then
  echo "请用 root 执行：sudo bash $0"
  exit 1
fi

# 没装 cron 的话补装（Ubuntu 22.04 默认一般已自带）
if ! systemctl is-active --quiet cron 2>/dev/null; then
  export DEBIAN_FRONTEND=noninteractive
  apt-get update -qq && apt-get install -y -qq cron >/dev/null
  systemctl enable --now cron >/dev/null 2>&1 || true
fi

mkdir -p /opt/backups/liuhen

cat > /usr/local/bin/liuhen-backup.sh <<'EOF'
#!/bin/bash
# 用 SQLite 在线备份 API，热备份不锁库（WAL 模式下也安全）
set -e
SRC=/opt/liuhen/backend/liuhen.db
DST=/opt/backups/liuhen/liuhen-$(date +%F).db
[ -f "$SRC" ] || exit 0
python3 - "$SRC" "$DST" <<'PY'
import sqlite3, sys
src, dst = sys.argv[1], sys.argv[2]
s = sqlite3.connect(src)
d = sqlite3.connect(dst)
s.backup(d)
d.close()
s.close()
PY
find /opt/backups/liuhen -name 'liuhen-*.db' -mtime +14 -delete
EOF
chmod +x /usr/local/bin/liuhen-backup.sh

cat > /etc/cron.d/liuhen-backup <<'EOF'
# 每天 04:30 备份留痕数据库
30 4 * * * root /usr/local/bin/liuhen-backup.sh >/dev/null 2>&1
EOF

/usr/local/bin/liuhen-backup.sh || true

echo "✅ 数据库备份已配置"
echo "备份目录：/opt/backups/liuhen"
ls -lh /opt/backups/liuhen | tail -3
