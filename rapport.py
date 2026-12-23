# Construit rapport.html a partir des captures ; l'impression en PDF se fait avec Edge
import html, pathlib, sys

ICI = pathlib.Path(__file__).resolve().parent
out = []
add = out.append


def titre(t, partie=False):
    add(f'<h1{" class=saut" if partie else ""}>{t}</h1>')


def sous(t):
    add(f"<h2>{t}</h2>")


def texte(t):
    add(f"<p>{t}</p>")


def code(t):
    add(f"<pre>{html.escape(t.strip())}</pre>")


def cap(label, fichier, legende):
    f = next(iter(sorted((ICI / "captures").glob(fichier + ".*"))), None)
    if f is None:
        sys.exit(f"capture absente : {fichier}")
    add(f'<figure><img src="captures/{f.name}" alt="{label}">'
        f"<figcaption><b>[{label}]</b> {legende}</figcaption></figure>")


# ---------------------------------------------------------------- page de garde
add("""
<section class="garde">
  <div class="entete"><span>Université de Gabès<br>ISIMG</span>
  <span>Module : Virtualisation et Cloud Computing<br>Année universitaire 2026/2027</span></div>
  <img class="logo" src="logo-isimg.png" alt="Logo ISIMG">
  <div class="grand">Mini datacenter sous Oracle VirtualBox</div>
  <div class="petit">Rapport du projet d'évaluation TP</div>
  <table class="id">
    <tr><th>Nom</th><td>MERGBI</td></tr>
    <tr><th>Prénom</th><td>Roua</td></tr>
    <tr><th>Groupe</th><td>C</td></tr>
    <tr><th>Numéro N</th><td>37</td></tr>
    <tr><th>Date</th><td>23 décembre 2026</td></tr>
  </table>
</section>""")

# ---------------------------------------------------------------- architecture
titre("Architecture et adressage (N = 37)")
code("""
+------------+   neta   +-------------+   netb   +------------+
|   client   |----------|   router    |----------|   server   |
| 10.37.1.11 |          |  10.37.1.1  |          | 10.37.2.22 |
+------------+          |  10.37.2.1  |          +------------+
                        +------+------+
                               | NAT (carte 1)
                       machine hôte -- Internet
""")
add("""<table>
<tr><th>VM</th><th>Système</th><th>RAM</th><th>CPU</th><th>Disque</th><th>Cartes réseau et adresses</th></tr>
<tr><td>MergbiRoua-router</td><td>Ubuntu Server 24.04</td><td>2 Go</td><td>1</td><td>20 Go</td>
<td>enp0s3 : NAT (DHCP)<br>enp0s8 : neta, 10.37.1.1/24<br>enp0s9 : netb, 10.37.2.1/24</td></tr>
<tr><td>MergbiRoua-server</td><td>Ubuntu Server 24.04</td><td>2 Go</td><td>1</td><td>20 Go</td>
<td>enp0s3 : netb, 10.37.2.22/24</td></tr>
<tr><td>MergbiRoua-client</td><td>Ubuntu Server 24.04</td><td>1 Go</td><td>1</td><td>15 Go</td>
<td>enp0s3 : neta, 10.37.1.11/24</td></tr>
</table>""")
texte("Hôte : Dell Latitude 5590, Windows 11, Oracle VirtualBox 7.2.24. Les VM sont créées à partir de "
      "l'image officielle Ubuntu Server 24.04, dont l'empreinte SHA-256 a été vérifiée.")

# ---------------------------------------------------------------- partie A
titre("Partie A – Création des machines virtuelles", True)
texte("Commandes utilisées (exemple du routeur ; mêmes commandes pour les deux autres VM, avec leurs propres valeurs) :")
code("""
VBoxManage createvm --name MergbiRoua-router --ostype Ubuntu_64 --register
VBoxManage modifyvm MergbiRoua-router --memory 2048 --cpus 1 --nic1 nat --nic2 intnet --intnet2 neta --nic3 intnet --intnet3 netb
VBoxManage clonemedium disk ubuntu-24.04.vmdk MergbiRoua-router.vdi --format VDI
VBoxManage modifymedium disk MergbiRoua-router.vdi --resize 20480
""")
texte("Le nom d'hôte de chaque VM est défini au premier démarrage par cloud-init ; il est identique au nom de la VM.")
cap("A1", "A1", "Les trois VM existent dans le gestionnaire et portent des noms au format NOMPrenom-role.")
for r, ram, d in (("router", "2048 Mo", "20 Go"), ("server", "2048 Mo", "20 Go"), ("client", "1024 Mo", "15 Go")):
    cap(f"A2 – {r}, RAM", f"A2-{r}-ram", f"Configuration &gt; Système : MergbiRoua-{r} dispose de {ram} de mémoire vive.")
    cap(f"A2 – {r}, CPU", f"A2-{r}-cpu", f"Configuration &gt; Système : MergbiRoua-{r} dispose d'un seul processeur.")
    cap(f"A2 – {r}, disque", f"A2-{r}-disque", f"Configuration &gt; Stockage : le disque virtuel de MergbiRoua-{r} fait {d}.")
code("echo $USER; hostname; date")
for r in ("router", "server", "client"):
    cap(f"A3 – {r}", f"A3-{r}", f"L'utilisateur est <i>roua</i> et le nom d'hôte est égal au nom de la VM, MergbiRoua-{r}.")

# ---------------------------------------------------------------- partie B
titre("Partie B – Configuration réseau et routage", True)
sous("B.1 – Adressage")
texte("L'adressage est écrit dans netplan (<code>/etc/netplan/</code>), donc conservé au redémarrage :")
code("""
# router                               # server                        # client
network:                               network:                        network:
  version: 2                             version: 2                      version: 2
  ethernets:                             ethernets:                      ethernets:
    enp0s3:                                enp0s3:                         enp0s3:
      dhcp4: true                            addresses: [10.37.2.22/24]      addresses: [10.37.1.11/24]
    enp0s8:                                  routes:                         routes:
      addresses: [10.37.1.1/24]                - to: default                   - to: default
    enp0s9:                                      via: 10.37.2.1                  via: 10.37.1.1
      addresses: [10.37.2.1/24]              nameservers:                    nameservers:
                                               addresses: [8.8.8.8, 1.1.1.1]   addresses: [8.8.8.8, 1.1.1.1]
""")
cap("B1 – router", "B1-router", "<code>ip a</code> : le routeur a une patte dans chaque réseau, 10.37.1.1 (neta) et 10.37.2.1 (netb), plus la carte NAT.")
cap("B1 – server", "B1-server", "<code>ip a</code> : le serveur a l'adresse 10.37.2.22/24 dans netb.")
cap("B1 – client", "B1-client", "<code>ip a</code> : le client a l'adresse 10.37.1.11/24 dans neta.")
sous("B.2 – Routage")
code("""
# sur le routeur : routage activé de façon persistante
echo net.ipv4.ip_forward=1 | sudo tee /etc/sysctl.d/99-routage.conf
sudo sysctl --system
# vérifications
ip route
ping -c 4 10.37.2.22          # depuis le client
ping -c 4 10.37.1.11          # depuis le serveur
traceroute -n 10.37.2.22      # depuis le client
""")
cap("B2 – router", "B2-router", "<code>ip route</code> : le routeur connaît directement neta et netb, et sort vers Internet par la carte NAT.")
cap("B2 – server", "B2-server", "<code>ip route</code> : la route par défaut du serveur passe par le routeur, 10.37.2.1.")
cap("B2 – client", "B2-client", "<code>ip route</code> : la route par défaut du client passe par le routeur, 10.37.1.1.")
cap("B3 – client vers serveur", "B3-client-vers-serveur", "Le client joint le serveur, situé dans l'autre réseau (ttl = 63 : un routeur a été traversé).")
cap("B3 – serveur vers client", "B3-serveur-vers-client", "Le serveur joint le client : le routage fonctionne dans les deux sens.")
cap("B4", "B4", "<code>traceroute</code> : le premier saut est 10.37.1.1 (le routeur), le second est le serveur 10.37.2.22.")
cap("B5 – router", "B5-router", "Après <code>sudo reboot</code> à 21:05, <code>ip_forward</code>, la règle nftables et les adresses sont revenus sans intervention.")
cap("B5 – client", "B5-client", "Après ce redémarrage du routeur, le ping client vers serveur réussit : la configuration est persistante.")
sous("B.3 – Accès Internet par le routeur")
code("""
# /etc/nftables.conf sur le routeur
table ip nat {
  chain postrouting {
    type nat hook postrouting priority srcnat; policy accept;
    ip saddr 10.37.0.0/16 oifname "enp0s3" masquerade
  }
}
sudo systemctl enable --now nftables      # chargée à chaque démarrage
sudo nft list ruleset
""")
cap("B6 – router", "B6-router", "La règle <code>masquerade</code> est active : le trafic de 10.37.0.0/16 sort avec l'adresse de la carte NAT.")
cap("B6 – client", "B6-client", "Le client atteint 8.8.8.8 et google.com via 10.37.1.1 (un paquet sur huit perdu, la connexion Internet étant lente ce soir-là).")
add('<h2 style="break-before:page">B.4 – Comparaison des modes d\'accès réseau</h2>')
texte("Essais faits sur la VM client en changeant le mode de sa carte 1. Une VM de test temporaire, "
      "<i>MergbiRoua-test</i>, a servi de seconde VM, puis d'« autre machine du réseau » : placée en pont, elle avait sa propre "
      "adresse sur le réseau Wi-Fi (192.168.1.191).")
add("""<table class="modes">
<tr><th>Type de connexion</th><th>NAT</th><th>Host-only</th><th>Réseau interne</th><th>Bridge</th></tr>
<tr><td>VM vers hôte</td><td class=o>OK</td><td class=o>OK (1)</td><td class=n>NON</td><td class=o>OK (1)</td></tr>
<tr><td>VM vers LAN</td><td class=o>OK</td><td class=n>NON</td><td class=n>NON</td><td class=o>OK</td></tr>
<tr><td>VM vers Internet</td><td class=o>OK</td><td class=n>NON</td><td class=n>NON</td><td class=o>OK</td></tr>
<tr><td>VM vers autre VM (même hôte)</td><td class=n>NON</td><td class=o>OK</td><td class=o>OK</td><td class=o>OK</td></tr>
<tr><td>Autre machine du réseau vers VM</td><td class=n>NON (2)</td><td class=n>NON</td><td class=n>NON</td><td class=o>OK</td></tr>
</table>""")
texte("<b>(1)</b> L'hôte est joignable, mais il ne répond pas au <code>ping</code> : le pare-feu de Windows bloque les requêtes d'écho "
      "entrantes. La liaison est prouvée par <code>ip neigh</code> (hôte <code>REACHABLE</code>) et par le ping inverse, de l'hôte vers la VM, "
      "qui a réussi sans perte. "
      "<b>(2)</b> Sans redirection de port.")
code("""
VBoxManage controlvm MergbiRoua-client nic1 nat
VBoxManage controlvm MergbiRoua-client nic1 hostonly "VirtualBox Host-Only Ethernet Adapter"
VBoxManage controlvm MergbiRoua-client nic1 intnet nettest
VBoxManage controlvm MergbiRoua-client nic1 bridged "Intel(R) Dual Band Wireless-AC 8265"
""")
cap("B7 – NAT", "B7-NAT", "NAT (10.0.2.15) : hôte (10.0.2.2), LAN et Internet répondent ; l'autre VM, isolée derrière son propre NAT, ne répond pas.")
cap("B7 – Host-only", "B7-HostOnly", "Host-only (192.168.56.11) : l'autre VM répond et l'hôte est REACHABLE ; ni LAN ni Internet, faute de route.")
cap("B7 – Réseau interne", "B7-Interne", "Réseau interne (10.37.3.11) : seule l'autre VM du même réseau répond ; hôte, LAN et Internet sont injoignables.")
cap("B7 – Bridge", "B7-Pont", "Pont (192.168.1.190, adresse donnée par la box) : LAN, Internet et autre VM répondent ; l'hôte est REACHABLE.")
cap("B7 – accès entrant", "B7-Entrant", "Depuis une autre adresse du LAN (192.168.1.191), la VM client n'est joignable que lorsqu'elle est en pont.")

# ---------------------------------------------------------------- partie C
titre("Partie C – Snapshots et clones", True)
sous("C.1 – Snapshots")
code("""
VBoxManage snapshot MergbiRoua-router take "Reseau-OK-MergbiRoua"       # idem pour server et client
# panne volontaire sur le routeur
echo net.ipv4.ip_forward=0 | sudo tee /etc/sysctl.d/99-routage.conf
sudo sysctl -w net.ipv4.ip_forward=0
# restauration, routeur éteint
VBoxManage snapshot MergbiRoua-router restore "Reseau-OK-MergbiRoua"
""")
for r in ("router", "server", "client"):
    cap(f"C1 – {r}", f"C1-{r}", f"Arborescence des instantanés : le snapshot Reseau-OK-MergbiRoua existe pour MergbiRoua-{r}.")
for r, t in (("router", "50 Mo"), ("server", "58 Mo"), ("client", "70 Mo")):
    cap(f"C2 – {r}", f"C2-{r}", f"Dossier Snapshots de MergbiRoua-{r} : le disque différentiel ({t}) ne contient que les modifications faites depuis le snapshot.")
cap("C3 – panne, router", "C3-panne-routeur", "La panne est provoquée et enregistrée sur le disque : <code>ip_forward</code> vaut 0.")
cap("C3 – panne, client", "C3-panne-client", "Le routeur répond encore (10.37.1.1), mais le serveur est injoignable : 100 % de perte, le routage est coupé.")
cap("C3 – restauration, router", "C3-restaure-routeur", "Après restauration du snapshot, <code>ip_forward</code> vaut de nouveau 1, dans le fichier et en mémoire.")
cap("C3 – restauration, client", "C3-restaure-client", "Le ping vers le serveur réussit de nouveau (0 % de perte) et la page web répond.")
sous("C.2 – Clones")
texte("Assistant : <i>Machine &gt; Cloner</i> (mode expert de VirtualBox 7.2), à partir de MergbiRoua-server éteinte.")
add("""<table>
<tr><th></th><th>VM d'origine</th><th>Clone intégral</th><th>Clone lié</th></tr>
<tr><td>Nom</td><td>MergbiRoua-server</td><td>MergbiRoua-server-integral</td><td>MergbiRoua-server-lie</td></tr>
<tr><td>Taille du disque à la création</td><td>2,77 Go</td><td>2,77 Go</td><td>2 Mo</td></tr>
<tr><td>Réinitialisation de la MAC</td><td>–</td><td>Oui</td><td>Non</td></tr>
<tr><td>Adresse MAC</td><td>08:00:27:2c:ba:72</td><td>08:00:27:da:d0:1a</td><td>08:00:27:2c:ba:72</td></tr>
<tr><td>Dépend de l'original</td><td>–</td><td>Non</td><td>Oui</td></tr>
</table>""")
cap("C4 – intégral", "C4-integral", "Assistant de clonage : clone intégral, avec génération de nouvelles adresses MAC.")
cap("C4 – lié", "C4-lie", "Assistant de clonage : clone lié, en conservant toutes les adresses MAC.")
cap("C5 – origine", "C5-original", "Le disque de la VM d'origine occupe 2,77 Go.")
cap("C5 – intégral", "C5-integral", "Le clone intégral est une copie complète et autonome : 2,77 Go également.")
cap("C5 – lié", "C5-lie", "Le clone lié n'occupe que 2 Mo : il s'appuie sur le disque de l'original et n'enregistre que ses différences.")
cap("C6 – avec réinitialisation", "C6-integral", "Original …2c:ba:72, clone intégral …da:d0:1a : la MAC a changé, les deux VM sont distinctes sur le réseau.")
cap("C6 – sans réinitialisation", "C6-lie", "Original et clone lié ont la même MAC …2c:ba:72 ; Linux signale l'adresse en double (<code>dadfailed</code>).")
texte("Conclusion : le clone intégral convient à une machine durable, le clone lié à un essai rapide. Si l'original et le clone doivent "
      "fonctionner ensemble, il faut réinitialiser la MAC et aussi changer l'adresse IP, qui est copiée avec le système.")

# ---------------------------------------------------------------- partie D
titre("Partie D – Service web dans un conteneur", True)
code("""
sudo apt install docker.io
docker run -d --name web --restart unless-stopped -p 8000:80 -v /home/roua/site:/usr/share/nginx/html:ro nginx
docker ps
curl http://10.37.2.22:8000        # depuis le client
""")
cap("D1", "D1", "La page <code>index.html</code> contient le nom, le prénom et N = 37 ; elle est montée dans le conteneur Nginx par un volume (<code>-v</code>).")
cap("D2", "D2", "<code>docker ps</code> : le conteneur <i>web</i> est actif et le port 8000 du serveur mène au port 80 de Nginx.")
cap("D3", "D3", "Depuis le client, <code>curl</code> affiche la page personnalisée du serveur, en passant par le routeur.")

# ---------------------------------------------------------------- difficultes
titre("Difficultés rencontrées et solutions")
add("""<ul>
<li><b>Connexion Internet lente et instable.</b> L'image Ubuntu a été téléchargée en plusieurs morceaux, puis contrôlée par SHA-256.
Le premier <code>docker pull</code> a échoué (délai TLS dépassé) ; il a réussi en le relançant.</li>
<li><b>Création de la deuxième VM refusée</b> (UUID du disque source différent). VirtualBox gardait l'image source ouverte ;
un <code>VBoxManage closemedium disk</code> après chaque copie a réglé le problème.</li>
<li><b>Modes Host-only et pont indisponibles.</b> Les pilotes réseau de VirtualBox avaient été retirés par une seconde exécution de
l'installateur. Il a fallu réparer VirtualBox, puis réactiver la carte Host-only dans Windows.</li>
<li><b>Deux VM avec la même adresse en mode pont.</b> La VM de test, clonée du client, avait bien une autre MAC, mais le même
<code>/etc/machine-id</code>, dont Ubuntu tire son identifiant DHCP. La box lui donnait donc la même adresse. Il a suffi de régénérer ce fichier.</li>
<li><b>Hôte muet au ping.</b> Le pare-feu de Windows bloque l'écho ICMP entrant. La liaison a été vérifiée autrement
(<code>ip neigh</code> et ping de l'hôte vers la VM), sans désactiver le pare-feu.</li>
</ul>""")

CSS = """
@page { size: A4; margin: 16mm 16mm 17mm;
  @bottom-left { content: "MERGBI Roua – Groupe C – N = 37"; font: 8.5pt Calibri, Arial; color: #667; }
  @bottom-right { content: "Page " counter(page) " / " counter(pages); font: 8.5pt Calibri, Arial; color: #667; } }
@page :first { @bottom-left { content: "" } @bottom-right { content: "" } }
* { box-sizing: border-box; }
body { font: 10.5pt/1.4 Calibri, Arial, sans-serif; color: #1b2430; margin: 0; }
h1 { font-size: 17pt; color: #1f4e79; margin: 0 0 4mm; padding-bottom: 1.5mm; border-bottom: 1.5pt solid #1f4e79; break-after: avoid; }
h1.saut { break-before: page; }
h2 { font-size: 13pt; color: #1f4e79; margin: 5mm 0 2mm; break-after: avoid; }
p { margin: 0 0 3mm; }
pre { font: 8pt/1.35 Consolas, monospace; background: #f3f5f8; border-left: 2.5pt solid #1f4e79; padding: 2.5mm 3mm; margin: 0 0 4mm;
  white-space: pre-wrap; break-inside: avoid; }
code { font-family: Consolas, monospace; font-size: .92em; }
table { border-collapse: collapse; width: 100%; margin: 0 0 4mm; font-size: 9.5pt; break-inside: avoid; }
th, td { border: .6pt solid #9aa7b5; padding: 1.6mm 2.2mm; text-align: left; vertical-align: top; }
tr:first-child th { background: #dce8f5; }
.modes td:not(:first-child), .modes th:not(:first-child) { text-align: center; }
.o { color: #17663a; font-weight: 700; } .n { color: #a32020; font-weight: 700; }
figure { margin: 0 0 5mm; break-inside: avoid; }
figure img { width: 100%; display: block; border: .6pt solid #9aa7b5; }
figcaption { font-size: 9.5pt; margin-top: 1.3mm; }
li { margin-bottom: 1.6mm; } ul { margin: 0; padding-left: 5mm; }
.garde { height: 258mm; break-after: page; text-align: center; }
.entete { display: flex; justify-content: space-between; text-align: left; font-weight: 700; border: .8pt solid #1b2430; padding: 3mm 4mm; }
.logo { display: block; height: 42mm; max-width: 120mm; object-fit: contain; margin: 12mm auto 0; }
.grand { font-size: 28pt; font-weight: 700; color: #1f4e79; line-height: 1.15; margin-top: 14mm; }
.petit { font-size: 14pt; margin: 4mm 0 22mm; }
.id { width: 100mm; margin: 0 auto; font-size: 12.5pt; } .id th { width: 38mm; background: #dce8f5; }
"""
(ICI / "rapport.html").write_text(
    f'<!doctype html><html lang="fr"><head><meta charset="utf-8"><title>Projet VirtualBox – MERGBI Roua</title>'
    f"<style>{CSS}</style></head><body>{''.join(out)}</body></html>", encoding="utf-8")
print("rapport.html ecrit,", sum(x.startswith("<figure") for x in out), "captures")
