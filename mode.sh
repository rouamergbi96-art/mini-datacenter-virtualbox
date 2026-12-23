#!/bin/bash
# Test des modes reseau (B.4) : change l'adressage d'enp0s3 sans toucher a netplan.
#   mode dhcp            adresse donnee par le reseau (NAT, pont)
#   mode 10.37.3.11/24   adresse fixe sans passerelle (host-only, reseau interne)
# Le fichier est dans /run : la configuration normale revient au redemarrage.
f=/run/systemd/network/05-test.network
mkdir -p /run/systemd/network
if [ "$1" = dhcp ]; then n='DHCP=ipv4'; else n="Address=$1"; fi
printf '[Match]\nName=enp0s3\n[Network]\n%s\nLinkLocalAddressing=no\nIPv6AcceptRA=no\n' "$n" > $f
ip link set enp0s3 down; ip addr flush dev enp0s3
networkctl reload; ip link set enp0s3 up; networkctl reconfigure enp0s3
for i in $(seq 1 30); do ip -4 addr show enp0s3 | grep -q inet && break; sleep 1; done
sleep 1
