# The measuring environment

The same as the 1.1.35 performance audit (`../../../performance-audit-1.1.35/`):
an Ubuntu container with 4 vCPU and 16 GB, no graphics card, and an Arch Linux
chroot with Arch's own Qt WebEngine.

1. `apt-get install -y zstd` (the bootstrap archive is zstd), then
   `./mkarch.sh` (as root): downloads Arch's bootstrap, installs I.K.E.'s
   dependencies, KWin, Chromium, Firefox, Falkon, gdb and the test tools.
2. Copy `archrun` and `archtest` to `/usr/local/bin`; bind-mount the
   repository at `/opt/arch/root.x86_64/work/ike` and `/dev/shm` as tmpfs;
   create the user `tester` (uid 1500).
3. The AdBlock engine:
   `archrun bash -c 'cd /work/ike && cargo build --release --locked --manifest-path ike-adblock/Cargo.toml --target-dir /root/target && cp /root/target/release/libike_adblock.so vendor/adblock/ike_adblock.abi3.so'`
4. For real sites through the container's proxy: the proxy's CA in tester's
   NSS database (`certutil -A -t C,, ...` into `~/.pki/nssdb`), and
   `https_proxy` passed to the command.
5. Tests: `archtest 'python -m pytest -q -p no:cacheprovider tests/test_tab_memory.py'`.
