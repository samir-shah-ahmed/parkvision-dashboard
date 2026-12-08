#!/bin/bash
set -euo pipefail
umask 077
mkdir -p pki
cd pki
ca(){ openssl req -x509 -newkey rsa:2048 -nodes -days 3650 -addext "basicConstraints=critical,CA:TRUE" -addext "keyUsage=critical,keyCertSign,cRLSign" -subj "/CN=$1" -keyout "$1.key" -out "$1.crt"; }
issue(){ local name=$1 ca=$2 usage=$3 san=${4:-}; openssl req -new -newkey rsa:2048 -nodes -subj "/CN=$name" -keyout "$name.key" -out "$name.csr"; printf 'basicConstraints=critical,CA:FALSE\nkeyUsage=critical,digitalSignature,keyEncipherment\nextendedKeyUsage=%s\n%s\n' "$usage" "$san" > "$name.ext"; openssl x509 -req -in "$name.csr" -CA "$ca.crt" -CAkey "$ca.key" -CAcreateserial -days 365 -extfile "$name.ext" -out "$name.crt"; rm "$name.csr" "$name.ext"; }
for name in camera-ca server-ca; do [[ -f $name.crt ]] || ca "$name"; done
[[ -f edge.crt ]] || issue edge camera-ca serverAuth "subjectAltName=DNS:${EDGE_HOST:-localhost}"
[[ -f backend.crt ]] || issue backend server-ca serverAuth "subjectAltName=DNS:${BACKEND_HOST:-localhost}"
[[ -f edge-client.crt ]] || issue edge-client server-ca clientAuth
for name in "$@"; do [[ $name =~ ^BEL-CAM-[0-9]{3}$ ]] || exit 1; [[ -f $name.crt ]] || issue "$name" camera-ca clientAuth; done
