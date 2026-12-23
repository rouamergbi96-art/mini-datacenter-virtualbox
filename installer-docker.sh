#!/bin/bash
# Partie D : installation de Docker sur MergbiRoua-server.
# Les gros paquets sont telecharges en 8 morceaux paralleles (connexion lente),
# puis apt verifie leur empreinte avant de les installer.
cd /var/cache/apt/archives || exit 1
apt-get install --print-uris -y docker.io | grep '^.http' | while read -r uri name size _; do
  uri=${uri//\'/}; n=8
  [ "$size" -lt 1000000 ] && continue
  step=$(( (size + n - 1) / n ))
  for i in $(seq 0 $((n-1))); do
    (
      s=$((i*step)); e=$((s+step-1)); [ $e -ge "$size" ] && e=$((size-1))
      want=$((e-s+1)); f="/var/tmp/$name.$i"; touch "$f"
      while :; do
        got=$(stat -c %s "$f"); [ "$got" -ge "$want" ] && break
        curl -sf --speed-limit 500 --speed-time 25 -r $((s+got))-$e "$uri" >> "$f" || sleep 2
      done
    ) &
  done
  wait
  for i in $(seq 0 $((n-1))); do cat "/var/tmp/$name.$i"; done > "$name"
  rm -f /var/tmp/"$name".*
  echo "$name $(stat -c %s "$name")/$size"
done
DEBIAN_FRONTEND=noninteractive apt-get -y -o Acquire::Retries=10 install docker.io
systemctl enable --now docker
usermod -aG docker roua
for i in $(seq 1 60); do docker pull nginx && break; sleep 5; done
docker images
echo TERMINE
