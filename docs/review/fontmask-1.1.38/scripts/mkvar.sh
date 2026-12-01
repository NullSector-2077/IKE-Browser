#!/bin/bash
# the measuring copies: v137 (as installed) and v137nomask (maskFonts returns at once; never shipped)
set -e
cd /opt/audit/apps
rm -rf v137 v137nomask
cp -a /usr/lib/ike-browser v137
cp -a /usr/lib/ike-browser v137nomask
F=v137nomask/ike/resources/fingerprint.js
grep -q "  function maskFonts(w) {$" $F
sed -i 's/^  function maskFonts(w) {$/  function maskFonts(w) { return;/' $F
grep -c "function maskFonts(w) { return;" $F
chown -R 1500:1500 /opt/audit/apps
