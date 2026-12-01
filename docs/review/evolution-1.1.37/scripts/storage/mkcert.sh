#!/bin/bash
# a throw-away CA and a certificate for *.test (a.test, b.test, t.test), for the study only
set -e
D=${1:-/tmp/storage-certs}; mkdir -p $D; cd $D
openssl req -x509 -newkey rsa:2048 -nodes -keyout ca.key -out ca.crt -days 3 -subj "/CN=IKE study CA" 2>/dev/null
openssl req -newkey rsa:2048 -nodes -keyout server.key -out server.csr -subj "/CN=t.test" 2>/dev/null
printf "subjectAltName=DNS:a.test,DNS:b.test,DNS:t.test,DNS:*.test,DNS:*.t.test\nbasicConstraints=CA:FALSE\nextendedKeyUsage=serverAuth\n" > ext
openssl x509 -req -in server.csr -CA ca.crt -CAkey ca.key -CAcreateserial -out server.crt -days 3 -extfile ext 2>/dev/null
echo $D
