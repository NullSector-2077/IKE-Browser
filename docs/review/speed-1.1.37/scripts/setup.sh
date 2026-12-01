#!/bin/bash
# The whole measuring environment of the speed study of 1.1.37, from a fresh Ubuntu cloud
# container (as root, from the repository's root): the Arch Linux chroot with Arch's Qt WebEngine,
# 1.1.36 (2acc6a5), 1.1.37 (0ac8c19) and this checkout, the AdBlock engine, the headless KWin
# session, the local pages, Speedometer 3.1, JetStream 2.2 and MotionMark 1.3, the profile
# template with the filter lists. About 15 minutes.
set -e
REPO=$(pwd)
S=$REPO/docs/review/speed-1.1.37/scripts
A1=$REPO/docs/review/performance-audit-1.1.35/scripts
E=$REPO/docs/review/evolution-1.1.37/scripts
R=/opt/arch/root.x86_64

which zstd >/dev/null || { apt-get update -qq; apt-get install -y -qq zstd >/dev/null; }
bash $S/mkarch.sh > /tmp/mkarch.log 2>&1 || { tail -20 /tmp/mkarch.log; exit 1; }
cp $E/env/archrun $E/env/archtest /usr/local/bin/; chmod +x /usr/local/bin/arch*

# the two released versions next to this checkout
git cat-file -e 2acc6a5^{commit} 2>/dev/null && git cat-file -e 0ac8c19^{commit} 2>/dev/null \
  || git fetch -q --unshallow origin 2>/dev/null || git fetch -q --depth=3000 origin main
mkdir -p /opt/ikev
[ -d /opt/ikev/ike-136 ] || git worktree add -f --detach /opt/ikev/ike-136 2acc6a5 >/dev/null
[ -d /opt/ikev/ike-137 ] || git worktree add -f --detach /opt/ikev/ike-137 0ac8c19 >/dev/null

# the benchmarks and the local pages
mkdir -p /opt/www/pages
[ -d /opt/www/speedometer3.1 ] || git clone -q --depth 1 -b release/3.1 https://github.com/WebKit/Speedometer.git /opt/www/speedometer3.1
[ -d /opt/www/jetstream2.2 ] || git clone -q --depth 1 -b JetStream2.2 https://github.com/WebKit/JetStream.git /opt/www/jetstream2.2
[ -d /opt/www/motionmark ] || git clone -q --depth 1 https://github.com/WebKit/MotionMark.git /opt/www/motionmark
ln -sfn speedometer3.1 /opt/www/speedometer
cp $E/bench/reporter.js /opt/www/speedometer3.1/ike-reporter.js
grep -q ike-reporter /opt/www/speedometer3.1/index.html || sed -i 's#</head>#<script src="ike-reporter.js"></script></head>#' /opt/www/speedometer3.1/index.html
cp $S/bench-reporter.js /opt/www/
for f in /opt/www/jetstream2.2/index.html /opt/www/motionmark/MotionMark/index.html; do
  grep -q bench-reporter $f || sed -i 's#</head>#<script src="/bench-reporter.js"></script></head>#' $f
done
(cd /opt/www/pages && python3 $A1/make_pages.py && python3 $S/make_heavy_ads.py)

# mounts and the test user
for p in "$REPO:$R/work/ike" "/opt/ikev/ike-136:$R/work/ike-136" "/opt/ikev/ike-137:$R/work/ike-137" "/opt/www:$R/opt/www"; do
  s=${p%%:*}; d=${p#*:}; mkdir -p $d; mountpoint -q $d || mount --bind $s $d
done
mountpoint -q $R/dev/shm || mount -t tmpfs -o size=4g tmpfs $R/dev/shm
archrun bash -c 'id tester >/dev/null 2>&1 || useradd -m -u 1500 tester; mkdir -p /run/user/1500; chown tester /run/user/1500'

# the AdBlock engine, the same for the three versions
if [ ! -f vendor/adblock/ike_adblock.abi3.so ]; then
  archrun bash -c 'cd /work/ike && cargo build -q --release --locked --manifest-path ike-adblock/Cargo.toml --target-dir /root/target && cp /root/target/release/libike_adblock.so vendor/adblock/ike_adblock.abi3.so'
fi
cp vendor/adblock/ike_adblock.abi3.so /opt/ikev/ike-136/vendor/adblock/
cp vendor/adblock/ike_adblock.abi3.so /opt/ikev/ike-137/vendor/adblock/

# the harness
C=$R/opt/audit; mkdir -p $C/bin $C/hooks $C/results $C/profiles
cp $A1/*.py $C/bin/; cp $A1/hooks/*.py $C/hooks/; cp $A1/env.sh $A1/session.sh $C/; chmod +x $C/session.sh
cp $E/bench/summarize.py $E/bench/mkbase.sh $C/bin/; cp $E/bench/server.py $C/bin/bserver.py
cp $E/bench/speedo2.py $E/bench/getlists.py $C/hooks/
cp $S/bench.py $S/minimal_load.py $S/runload.sh $S/runbench.sh $S/sumload.py $S/campaign.sh $C/bin/; chmod +x $C/bin/*.sh
cp $S/pageload.py $C/hooks/; cp $S/urls-main.txt $C/
cp $REPO/tests/harness.py $R/usr/share/doc/ike-audit-harness.py
cp $S/audit-up /usr/local/bin/audit-up; chmod +x /usr/local/bin/audit-up

# the container proxy's CA for the pages of real sites
archrun bash -c 'mkdir -p /home/tester/.pki/nssdb; [ -f /home/tester/.pki/nssdb/cert9.db ] || { certutil -N -d sql:/home/tester/.pki/nssdb --empty-password && certutil -A -d sql:/home/tester/.pki/nssdb -n ccr -t C,, -i /etc/ca-certificates/trust-source/anchors/ccr.crt; }; chown -R tester /home/tester/.pki /opt/audit'

# the headless KWin session and the local server (port 8000; the benchmarks use 8001)
archrun pgrep -x kwin_wayland >/dev/null || { audit-up; sleep 8; }

# the profile template with the 12 filter lists downloaded by I.K.E. itself
[ -d $C/profiles/ike-base/.local/share/ike-browser/lists ] || \
  archrun su tester -s /bin/bash -c "https_proxy=$https_proxy HTTPS_PROXY=$HTTPS_PROXY bash /opt/audit/bin/mkbase.sh" >/dev/null 2>&1
cat $R/tmp/getlists.json; echo
chmod -R 777 $C/results
echo SETUP-OK
