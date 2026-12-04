#!/bin/bash
set -e
which zstd >/dev/null || { apt-get update -qq; apt-get install -y -qq zstd >/dev/null; }
mkdir -p /opt/arch && cd /opt/arch
if [ ! -d root.x86_64 ]; then
  [ -f bs.tar.zst ] || curl -sSL -o bs.tar.zst https://geo.mirror.pkgbuild.com/iso/latest/archlinux-bootstrap-x86_64.tar.zst
  tar --zstd -xf bs.tar.zst --numeric-owner
  rm bs.tar.zst
fi
R=/opt/arch/root.x86_64
printf 'Server = https://geo.mirror.pkgbuild.com/$repo/os/$arch\nServer = https://mirrors.kernel.org/archlinux/$repo/os/$arch\nServer = https://mirror.rackspace.com/archlinux/$repo/os/$arch\n' > $R/etc/pacman.d/mirrorlist
cp /etc/resolv.conf $R/etc/resolv.conf || true
cp /root/.ccr/ca-bundle.crt $R/etc/ca-certificates/trust-source/anchors/ccr.crt 2>/dev/null || true
for d in proc sys dev dev/pts; do mountpoint -q $R/$d || mount --bind /$d $R/$d; done
sed -i 's/^CheckSpace/#CheckSpace/; s/^#DisableSandbox/DisableSandbox/' $R/etc/pacman.conf
grep -q DisableSandbox $R/etc/pacman.conf || sed -i '/^\[options\]/a DisableSandbox' $R/etc/pacman.conf
RUN="chroot $R /usr/bin/env -i HOME=/root PATH=/usr/bin LANG=C.UTF-8 https_proxy=$https_proxy HTTPS_PROXY=$HTTPS_PROXY http_proxy=$http_proxy"
$RUN update-ca-trust || true
$RUN pacman-key --init
$RUN pacman-key --populate archlinux
$RUN pacman -Syu --noconfirm --needed --disable-download-timeout base-devel git python python-pyqt6 python-pyqt6-webengine qt6-webengine qt6-webchannel qt6-svg python-cryptography python-jeepney hicolor-icon-theme publicsuffix-list python-pyqt6-pdf rust gcc qt6-wayland kwin mesa noto-fonts noto-fonts-cjk noto-fonts-emoji ttf-liberation cantarell-fonts ttf-dejavu python-pytest python-psutil wayland-utils xorg-xwayland dbus sudo procps-ng time jq nss xorg-server-xvfb
echo DONE
