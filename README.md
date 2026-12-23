# Mini datacenter sous Oracle VirtualBox

Projet d'évaluation TP, module Virtualisation et Cloud Computing, ISIMG (Université de Gabès), 2026/2027.
MERGBI Roua, groupe C, N = 37.

Trois machines virtuelles Ubuntu Server 24.04 forment deux réseaux internes reliés par un routeur, avec accès à
Internet et un service web dans un conteneur.

```
+------------+   neta   +-------------+   netb   +------------+
|   client   |----------|   router    |----------|   server   |
| 10.37.1.11 |          |  10.37.1.1  |          | 10.37.2.22 |
+------------+          |  10.37.2.1  |          +------------+
                        +------+------+
                               | NAT
                       machine hôte -- Internet
```

## Contenu

- **Machines** : création par VBoxManage, configuration initiale par cloud-init
- **Réseau** : adressage netplan, routage `ip_forward`, NAT avec nftables, le tout conservé au redémarrage
- **Comparaison** : NAT, Host-only, réseau interne et pont, testés un par un
- **Snapshots** : panne volontaire du routage, puis restauration
- **Clones** : clone intégral et clone lié (taille du disque, adresse MAC)
- **Service web** : Nginx dans un conteneur Docker, joint depuis le client à travers le routeur

## Fichiers

| Fichier | Rôle |
|---|---|
| `MERGBI_Roua_GroupeC_ProjetVBox.pdf` | Rapport complet, avec 51 captures |
| `creer-vms.ps1` | Création des trois VM et de leur configuration cloud-init |
| `installer-docker.sh` | Installation de Docker et lancement de Nginx sur le serveur |
| `mode.sh`, `tester-modes.ps1` | Tests des quatre modes réseau |
| `outils.ps1` | Fonctions communes et prise des captures |
| `rapport.py` | Génération du rapport à partir des captures |

Les scripts contiennent des chemins propres à la machine d'origine : il faut les adapter avant de les relancer.

## Outils

Oracle VirtualBox 7.2, Ubuntu Server 24.04, PowerShell, Bash, Python, Docker, Nginx.

Projet réalisé avec l'aide d'un assistant IA (Claude) pour la configuration, les scripts et la rédaction.
