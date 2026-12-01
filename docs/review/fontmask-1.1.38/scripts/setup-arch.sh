#!/bin/bash
# Rebuilds the audit's Arch chroot from nothing (run as root on the host, from the
# repository's root), as done for this study on 2026-11-30 in an Ubuntu container
# behind an HTTPS proxy. The audit's own scripts: docs/review/performance-audit-1.1.35/scripts.
set -e
S=docs/review/performance-audit-1.1.35/scripts F=docs/review/fontmask-1.1.38/scripts
R=/opt/arch/root.x86_64
mkdir -p /opt/arch && cd /opt/arch
curl -sSo bootstrap.tar.zst https://geo.mirror.pkgbuild.com/iso/latest/archlinux-bootstrap-x86_64.tar.zst
tar --zstd -xf bootstrap.tar.zst
cd - >/dev/null
echo 'Server = https://geo.mirror.pkgbuild.com/$repo/os/$arch' > $R/etc/pacman.d/mirrorlist
# pacman's download sandbox does not work in this chroot
sed -i 's/^DownloadUser = alpm/#DownloadUser = alpm\nDisableSandbox/; s/^CheckSpace/#CheckSpace/' $R/etc/pacman.conf
for d in proc sys dev dev/pts; do mount --bind /$d $R/$d; done
mount -t tmpfs tmpfs $R/dev/shm
cp /etc/resolv.conf $R/etc/
# the proxy's certificate authority (only where the network needs one)
[ -f "$PROXY_CA" ] && cp "$PROXY_CA" $R/etc/ca-certificates/trust-source/anchors/proxy.crt
install -m755 $S/archrun $S/audit-up /usr/local/bin/
archrun trust extract-compat
archrun pacman-key --init
archrun pacman-key --populate archlinux
archrun pacman -Syu --noconfirm
archrun pacman -S --noconfirm --needed python python-pyqt6 python-pyqt6-webengine qt6-webengine qt6-webchannel \
  qt6-svg python-cryptography python-jeepney hicolor-icon-theme publicsuffix-list python-pyqt6-pdf rust gcc base-devel \
  kwin plasma-integration breeze wayland-utils xorg-xwayland ttf-dejavu ttf-liberation noto-fonts noto-fonts-cjk \
  noto-fonts-emoji nss python-pytest mesa dbus
# the user of the runs, the package built from this checkout, the harness, the NSS store
archrun sh -c 'id tester 2>/dev/null || useradd -m -u 1500 -U tester'
rm -rf $R/home/tester/src && mkdir -p $R/home/tester/src && git archive HEAD | tar -x -C $R/home/tester/src
archrun chown -R tester:tester /home/tester/src
archrun su tester -c 'cd /home/tester/src && makepkg -f --noconfirm --nodeps'
archrun sh -c 'pacman -U --noconfirm /home/tester/src/ike-browser-*-x86_64.pkg.tar.zst
  cp /home/tester/src/tests/harness.py /usr/share/doc/ike-audit-harness.py
  mkdir -p /home/tester/.pki/nssdb /run/user/1500 && chown tester /run/user/1500
  certutil -N -d sql:/home/tester/.pki/nssdb --empty-password
  [ -f /etc/ca-certificates/trust-source/anchors/proxy.crt ] && certutil -A -d sql:/home/tester/.pki/nssdb -n proxy -t "C,," -i /etc/ca-certificates/trust-source/anchors/proxy.crt
  chown -R tester:tester /home/tester/.pki'
# /opt/audit: the audit's scripts, hooks and pages, and this study's
A=$R/opt/audit; mkdir -p $A/bin $A/hooks $A/www $A/apps $A/profiles $A/results
cp $S/*.py $A/bin/; cp $S/hooks/*.py $F/hooks/*.py $A/hooks/; cp $S/env.sh $S/session.sh $F/*.sh $A/; cp $S/pages/* $A/www/
(cd $A/www && python3 $OLDPWD/$S/make_pages.py && python3 $OLDPWD/$F/make_facemem.py $OLDPWD/ike/resources/fingerprint.js)
archrun chown -R tester /opt/audit
audit-up                       # KWin (virtual 2560x1440) and the pages' server, detached
sleep 8
# the base profile: a first start that downloads the lists and runs the font check, then
# the welcome marked as done (otherwise every run stops at the welcome dialog)
chroot $R /usr/bin/env -i HOME=/home/tester PATH=/usr/bin LANG=C.UTF-8 https_proxy=$https_proxy \
  HTTPS_PROXY=$HTTPS_PROXY no_proxy=$no_proxy su tester -c '/opt/audit/mkbase.sh 150'
python3 - $A/profiles/ike-base/.config/ike-browser/settings.json <<'PY'
import json, sys
d = json.load(open(sys.argv[1])); d["welcome_done"] = True; json.dump(d, open(sys.argv[1], "w"))
PY
archrun /opt/audit/mkvar.sh    # the measuring copies v137 and v137nomask
