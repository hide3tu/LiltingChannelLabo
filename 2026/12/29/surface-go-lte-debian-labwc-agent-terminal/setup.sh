#!/bin/bash
# Surface Go 管理端末セットアップ（Debian 13 + labwc）
#   ./setup.sh          構築。何度実行してもよい
#   ./setup.sh --check  変更せずに状態だけ確認
# 設定はこのファイルが正。既存ファイルは初回だけ <名前>.orig に退避して上書きする。
set -euo pipefail

START_URL="https://claude.ai/code"
SCALE="1.5"
OUTPUT="eDP-1"
IDLE_LOCK=300 IDLE_OFF=360 IDLE_SUSPEND=900

PACKAGES=(
  labwc waybar fuzzel foot chromium chromium-sandbox wvkbd wlr-randr wlopm
  swaylock swayidle mako-notifier libnotify-bin brightnessctl
  network-manager polkitd dbus-user-session upower
  pipewire-audio wireplumber intel-media-va-driver
  fonts-noto-cjk fcitx5 fcitx5-mozc fcitx5-frontend-gtk3
  openssh-client tmux curl ca-certificates zram-tools
)

say()  { printf '\n== %s\n' "$*"; }
ok()   { printf '  OK   %s\n' "$*"; }
ng()   { printf '  NG   %s\n' "$*"; FAILED=1; }
has_systemd() { [ -d /run/systemd/system ]; }

# put <パス> <モード> : 標準入力の内容を配置する。同じ内容なら何もしない。
# $HOME の外は sudo を使う。
put() {
  local dst=$1 mode=$2 tmp run=()
  tmp=$(mktemp); cat >"$tmp"
  [[ $dst == "$HOME"/* ]] || run=(sudo)
  if "${run[@]}" cmp -s "$tmp" "$dst" 2>/dev/null; then
    rm -f "$tmp"; echo "  変更なし $dst"; return
  fi
  if "${run[@]}" test -e "$dst" && ! "${run[@]}" test -e "$dst.orig"; then
    "${run[@]}" cp -p "$dst" "$dst.orig"
  fi
  "${run[@]}" install -D -m "$mode" "$tmp" "$dst"
  rm -f "$tmp"; echo "  配置     $dst"
}

check() {
  FAILED=0
  say "確認"
  local p t
  for p in "${PACKAGES[@]}" tailscale; do
    dpkg-query -W -f='${Status}' "$p" 2>/dev/null | grep -q 'ok installed' || ng "パッケージなし: $p"
  done
  for t in labwc waybar fuzzel foot chromium wvkbd-mobintl swaylock swayidle mako fcitx5 wlopm wlr-randr systemd-ac-power tailscale; do
    command -v "$t" >/dev/null || ng "コマンドなし: $t"
  done
  [ "$FAILED" = 1 ] || ok "パッケージとコマンド"
  if has_systemd; then
    for t in NetworkManager tailscaled zramswap; do
      systemctl is-active -q "$t" && ok "サービス $t" || ng "サービス $t"
    done
    tailscale status >/dev/null 2>&1 && ok "Tailscale接続" || ng "Tailscale未接続（sudo tailscale up）"
    grep -qs . /sys/class/power_supply/BAT*/capacity && ok "バッテリー残量 $(cat /sys/class/power_supply/BAT*/capacity)%" || ng "バッテリー残量を取得できない"
    systemd-ac-power && ok "電源: AC" || ok "電源: バッテリー"
    grep -qi 'lid' /proc/bus/input/devices && ok "カバー開閉スイッチあり" || ng "カバー開閉スイッチが見えない"
  else
    echo "  --   systemdが動いていないため、サービスとハードの確認は省略"
  fi
  return "$FAILED"
}

if [ "${1:-}" = --check ]; then check; exit; fi
[ -z "${1:-}" ] || { echo "使い方: $0 [--check]" >&2; exit 2; }

[ "$(id -u)" -ne 0 ] || { echo "rootではなく普段のユーザーで実行してください（sudoは中で使います）" >&2; exit 1; }
. /etc/os-release
[ "${ID:-}/${VERSION_ID:-}" = debian/13 ] || { echo "Debian 13専用です（検出: ${PRETTY_NAME:-不明}）" >&2; exit 1; }
sudo -v

say "Tailscaleのリポジトリ"
if [ ! -s /usr/share/keyrings/tailscale-archive-keyring.gpg ] || ! command -v curl >/dev/null; then
  sudo apt-get update -q
  sudo apt-get install -yq curl ca-certificates
  curl -fsSL https://pkgs.tailscale.com/stable/debian/trixie.noarmor.gpg |
    put /usr/share/keyrings/tailscale-archive-keyring.gpg 644
fi
put /etc/apt/sources.list.d/tailscale.list 644 <<'EOF'
deb [signed-by=/usr/share/keyrings/tailscale-archive-keyring.gpg] https://pkgs.tailscale.com/stable/debian trixie main
EOF

say "パッケージ"
sudo apt-get update -q
sudo DEBIAN_FRONTEND=noninteractive apt-get install -yq "${PACKAGES[@]}" tailscale

say "ネットワークをNetworkManagerに一本化（反映は再起動後）"
# インストーラーのWi-Fi設定が /etc/network/interfaces に残ると、
# NetworkManagerがそのWi-Fiを管理しない。接続情報を移してから外す。
IFACES=/etc/network/interfaces
if sudo test -f "$IFACES" && sudo grep -Eq '^[[:space:]]*iface[[:space:]]+[^[:space:]]+' "$IFACES" &&
   sudo grep -E '^[[:space:]]*iface[[:space:]]' "$IFACES" | grep -Evq 'iface[[:space:]]+lo[[:space:]]'; then
  ssid=$(sudo sed -nE 's/^[[:space:]]*wpa-ssid[[:space:]]+(.*[^[:space:]])[[:space:]]*$/\1/p' "$IFACES" | head -1)
  psk=$(sudo sed -nE 's/^[[:space:]]*wpa-psk[[:space:]]+(.*[^[:space:]])[[:space:]]*$/\1/p' "$IFACES" | head -1)
  if [ -n "$ssid" ] && [ -n "$psk" ]; then
    nmcli --offline connection add type wifi con-name installer-wifi ssid "$ssid" \
      wifi-sec.key-mgmt wpa-psk wifi-sec.psk "$psk" |
      put /etc/NetworkManager/system-connections/installer-wifi.nmconnection 600
  fi
  put "$IFACES" 600 <<'EOF'
# lo以外はNetworkManagerが管理する（元の内容は interfaces.orig）
source /etc/network/interfaces.d/*

auto lo
iface lo inet loopback
EOF
else
  echo "  変更なし $IFACES"
fi

say "システム設定"
put /etc/default/zramswap 644 <<'EOF'
ALGO=zstd
PERCENT=50
PRIORITY=100
EOF
put /etc/chromium.d/surface-terminal 644 <<'EOF'
export CHROMIUM_FLAGS="$CHROMIUM_FLAGS --ozone-platform=wayland --enable-wayland-ime --wayland-text-input-version=3"
EOF
# スリープ前後の残量を記録し、スリープ中の消費を実測できるようにする
put /usr/lib/systemd/system-sleep/battery-log 755 <<'EOF'
#!/bin/sh
for b in /sys/class/power_supply/BAT*; do
  [ -r "$b/capacity" ] || continue
  e=$(cat "$b/energy_now" 2>/dev/null || cat "$b/charge_now" 2>/dev/null)
  echo "$(date '+%F %T') $1 $(cat "$b/capacity")% now=$e $(cat "$b/status")" >>/var/log/sleep-battery.log
done
EOF
if has_systemd; then
  sudo systemctl enable -q --now tailscaled NetworkManager
  sudo systemctl restart zramswap
fi

say "デスクトップ設定"
C="$HOME/.config"
layout=$(. /etc/default/keyboard 2>/dev/null; echo "${XKBLAYOUT:-jp}")
put "$C/labwc/environment" 644 <<EOF
XKB_DEFAULT_LAYOUT=$layout
XMODIFIERS=@im=fcitx
XCURSOR_SIZE=24
EOF
put "$C/labwc/rc.xml" 644 <<EOF
<?xml version="1.0"?>
<labwc_config>
  <touch mapToOutput="$OUTPUT" mouseEmulation="no"/>
  <tablet mapToOutput="$OUTPUT"/>
  <keyboard>
    <default/>
    <keybind key="W-d"><action name="Execute" command="fuzzel"/></keybind>
    <keybind key="W-Return"><action name="Execute" command="foot"/></keybind>
    <keybind key="W-l"><action name="Execute" command="swaylock -f -c 000000"/></keybind>
    <keybind key="W-k"><action name="Execute" command="pkill -RTMIN -x wvkbd-mobintl"/></keybind>
    <keybind key="XF86MonBrightnessUp"><action name="Execute" command="brightnessctl set +10%"/></keybind>
    <keybind key="XF86MonBrightnessDown"><action name="Execute" command="brightnessctl set 10%-"/></keybind>
    <keybind key="XF86AudioRaiseVolume"><action name="Execute" command="wpctl set-volume @DEFAULT_AUDIO_SINK@ 5%+"/></keybind>
    <keybind key="XF86AudioLowerVolume"><action name="Execute" command="wpctl set-volume @DEFAULT_AUDIO_SINK@ 5%-"/></keybind>
    <keybind key="XF86AudioMute"><action name="Execute" command="wpctl set-mute @DEFAULT_AUDIO_SINK@ toggle"/></keybind>
  </keyboard>
</labwc_config>
EOF
put "$C/labwc/autostart" 755 <<EOF
wlr-randr --output $OUTPUT --scale $SCALE
mako &
waybar &
fcitx5 -d &
wvkbd-mobintl --hidden -L 280 &
swayidle -w \\
  timeout $IDLE_LOCK 'swaylock -f -c 000000' \\
  timeout $IDLE_OFF 'wlopm --off \\*' resume 'wlopm --on \\*' \\
  timeout $IDLE_SUSPEND 'systemctl --user start idle-suspend' resume 'systemctl --user stop idle-suspend' \\
  before-sleep 'swaylock -f -c 000000' \\
  after-resume 'wlopm --on \\*' &
foot &
chromium --app=$START_URL &
EOF
# AC接続中は待ち続け、ACが外れたら1分以内にスリープする。操作するとswayidleが止める。
put "$C/systemd/user/idle-suspend.service" 644 <<'EOF'
[Unit]
Description=Suspend when idle on battery

[Service]
ExecStart=/bin/sh -c 'while systemd-ac-power; do sleep 60; done; exec systemctl suspend'
EOF
put "$HOME/.local/bin/ts-status" 755 <<'EOF'
#!/bin/sh
if tailscale status --peers=false >/dev/null 2>&1; then echo "TS ON"; else echo "TS OFF"; fi
EOF
put "$C/waybar/config.jsonc" 644 <<EOF
{
  "layer": "top",
  "height": 40,
  "modules-left": ["custom/menu", "custom/kbd", "wlr/taskbar"],
  "modules-right": ["custom/tailscale", "network", "backlight", "battery", "clock", "custom/lock"],
  "custom/menu": { "format": "メニュー", "on-click": "fuzzel", "tooltip": false },
  "custom/kbd": { "format": "キーボード", "on-click": "pkill -RTMIN -x wvkbd-mobintl", "tooltip": false },
  "custom/lock": { "format": "ロック", "on-click": "swaylock -f -c 000000", "tooltip": false },
  "custom/tailscale": { "exec": "$HOME/.local/bin/ts-status", "interval": 15, "tooltip": false },
  "wlr/taskbar": { "format": "{title:.16}", "on-click": "activate" },
  "network": { "format-wifi": "{essid} {signalStrength}%", "format-ethernet": "有線", "format-disconnected": "圏外", "on-click": "foot nmtui" },
  "backlight": { "format": "明るさ {percent}%", "on-scroll-up": "brightnessctl set +5%", "on-scroll-down": "brightnessctl set 5%-" },
  "battery": { "format": "電池 {capacity}%", "format-charging": "充電中 {capacity}%", "states": { "warning": 25, "critical": 10 } },
  "clock": { "format": "{:%m/%d %H:%M}" }
}
EOF
put "$C/waybar/style.css" 644 <<'EOF'
* { font-family: "Noto Sans CJK JP"; font-size: 14px; border-radius: 0; }
window#waybar { background: #1d2021; color: #ebdbb2; }
#custom-menu, #custom-kbd, #custom-lock, #custom-tailscale, #network, #backlight, #battery, #clock { padding: 0 12px; }
#custom-menu, #custom-kbd, #custom-lock { background: #3c3836; margin: 4px 2px; }
#taskbar button { padding: 0 10px; color: #ebdbb2; }
#taskbar button.active { background: #504945; }
#battery.warning { color: #fabd2f; }
#battery.critical { color: #fb4934; }
EOF
put "$C/foot/foot.ini" 644 <<'EOF'
[main]
font=Noto Sans Mono CJK JP:size=11
EOF
# fcitx5は終了時にprofileを書き直すため、Mozcが未登録のときだけ配置する
if ! grep -qs 'Name=mozc' "$C/fcitx5/profile"; then
  put "$C/fcitx5/profile" 644 <<EOF
[Groups/0]
Name=Default
Default Layout=$layout
DefaultIM=mozc

[Groups/0/Items/0]
Name=keyboard-$layout
Layout=

[Groups/0/Items/1]
Name=mozc
Layout=

[GroupOrder]
0=Default
EOF
fi
# .bash_profile があると .profile は読まれないので、ここから読む
put "$HOME/.bash_profile" 644 <<'EOF'
[ -f ~/.profile ] && . ~/.profile
if [ "$(tty)" = /dev/tty1 ] && [ -z "${WAYLAND_DISPLAY:-}" ]; then
  exec labwc
fi
EOF
if has_systemd; then systemctl --user daemon-reload || true; fi

check || true
cat <<'EOF'

== 残りの手順
  1. sudo tailscale up     表示されたURLでログイン
  2. sudo reboot           tty1でログインするとデスクトップが起動
  3. ./setup.sh --check    再起動後の確認
EOF
