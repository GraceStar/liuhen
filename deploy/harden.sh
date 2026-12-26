#!/bin/bash
# 留痕 · 服务器安全加固脚本（Ubuntu 22.04）
# 用法（在服务器上以 root 执行）：bash /opt/liuhen/deploy/harden.sh
# 可重复执行。改动内容：UFW 防火墙、fail2ban、SSH 密钥登录、自动安全更新、每日数据库备份
set -euo pipefail

if [ "$(id -u)" -ne 0 ]; then
  echo "请用 root 执行：sudo bash $0"
  exit 1
fi

echo "== 1/7 安装 fail2ban / ufw / 自动更新 =="
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y -qq ufw fail2ban unattended-upgrades python3 >/dev/null

echo "== 2/7 防火墙 UFW：默认拒绝入站，只放行 22 / 80 / 443 =="
ufw default deny incoming >/dev/null
ufw default allow outgoing >/dev/null
ufw allow 22/tcp comment 'SSH' >/dev/null
ufw allow 80/tcp comment 'HTTP' >/dev/null
ufw allow 443/tcp comment 'HTTPS' >/dev/null
ufw --force enable >/dev/null
ufw status | sed -n '1,12p'

echo "== 3/7 SSH 加固：关闭密码登录，只允许密钥 =="
# 只有确认 root 已配置公钥，才关闭密码登录，避免把自己锁在门外
if [ -s /root/.ssh/authorized_keys ]; then
  mkdir -p /etc/ssh/sshd_config.d
  cat > /etc/ssh/sshd_config.d/99-liuhen-hardening.conf <<'EOF'
# 留痕安全加固：禁止密码登录，只允许密钥
PasswordAuthentication no
KbdInteractiveAuthentication no
PubkeyAuthentication yes
PermitRootLogin prohibit-password
MaxAuthTries 3
LoginGraceTime 20
EOF
  if sshd -t; then
    systemctl reload ssh 2>/dev/null || systemctl reload sshd 2>/dev/null || true
    echo "SSH：已关闭密码登录（仅密钥）"
  else
    rm -f /etc/ssh/sshd_config.d/99-liuhen-hardening.conf
    echo "!! sshd 配置校验失败，已回滚，SSH 设置保持不变"
  fi
else
  echo "!! /root/.ssh/authorized_keys 为空或不存在，跳过关闭密码登录"
  echo "   请先配置 SSH 公钥登录（ssh-copy-id 或手动写入公钥），再重新运行本脚本"
fi

echo "== 4/7 fail2ban：SSH 暴力破解自动封禁 =="
cat > /etc/fail2ban/jail.d/liuhen.local <<'EOF'
[sshd]
enabled = true
port = ssh
maxretry = 5
findtime = 10m
bantime = 1h
EOF
systemctl enable --now fail2ban >/dev/null 2>&1 || true
systemctl restart fail2ban

echo "== 5/7 自动安全更新 =="
cat > /etc/apt/apt.conf.d/20auto-upgrades <<'EOF'
APT::Periodic::Update-Package-Lists "1";
APT::Periodic::Unattended-Upgrade "1";
EOF
systemctl enable --now unattended-upgrades >/dev/null 2>&1 || true

echo "== 6/7 敏感文件权限 =="
[ -f /opt/liuhen/backend/.env ] && chmod 600 /opt/liuhen/backend/.env
[ -f /opt/liuhen/backend/liuhen.db ] && chmod 600 /opt/liuhen/backend/liuhen.db

echo "== 7/7 每日数据库备份（保留 14 天，目录 /opt/backups/liuhen） =="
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

echo ""
echo "== 加固完成 =="
echo "UFW: $(ufw status | head -1)"
echo "fail2ban: $(systemctl is-active fail2ban)"
echo "备份文件："
ls -lh /opt/backups/liuhen | tail -3
echo ""
echo "当前监听端口（对外应只有 22 / 80 / 443；8000 只能是 127.0.0.1）："
ss -tulpn | grep LISTEN || true
echo ""
echo "⚠️ 请保留当前 SSH 窗口不要关闭，另开一个新终端测试密钥登录成功后，再关旧窗口。"
