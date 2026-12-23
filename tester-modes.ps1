# Partie B.4 : essai des quatre modes sur la VM client, avec MergbiRoua-test comme seconde VM
param([string[]]$Modes = @('NAT', 'HostOnly', 'Interne', 'Pont'))
. "$PSScriptRoot\outils.ps1"
$Wifi = 'Intel(R) Dual Band Wireless-AC 8265'
$HostOnly = 'VirtualBox Host-Only Ethernet Adapter'
$HoteLan = '192.168.1.246'; $Box = '192.168.1.1'
function Set-Nic([string]$Role, [string[]]$Mode) { & $VBox controlvm "$Nom-$Role" nic1 @Mode; Start-Sleep 2 }
function Test-Mode([string]$Name, [string]$Hote, [string]$Autre) {
    $p = 'ping -q -c 2 -W 2 '
    Invoke-Vm client @($(if ($Name -eq 'B7-Pont') { 'ip -br -4 a' } else { 'ip -br -4 a; ip route' }), "$p$Hote", 4, "$p$Box", 4, "${p}8.8.8.8", 4, "$p$Autre", 6, $(if ($Name -eq 'B7-NAT') { 1 } else { 'ip neigh' }))
    Hide-Others
    [Windows.Forms.Cursor]::Position = New-Object Drawing.Point 1360, 300   # evite les apercus de la barre des taches
    # gestionnaire decale a gauche pour laisser lire la ligne Reseau (mode de la carte)
    $w0 = Get-Win 'Gestionnaire de machines'
    [Win]::ShowWindow($w0.Key, 9) | Out-Null
    foreach ($z in -1, -2) { [Win]::SetWindowPos($w0.Key, [IntPtr]$z, -478, 0, 1700, 720, 0x40) | Out-Null }
    Show-Win "^$Nom-client [\[(].*VirtualBox" 545 0
    Start-Sleep 2
    Save-Screen $Name
}
function Test-DepuisHote([string]$Ip) { "--- hote vers $Ip"; ping.exe -n 2 -w 2000 $Ip | Select-String 'TTL|perte|nacces' | ForEach-Object Line }

if ($Modes -contains 'NAT') {
    Set-Nic client nat; Set-Nic test nat
    Send-Vm test 'sudo mode 10.0.2.16/24' 12; Send-Vm client 'sudo mode dhcp' 18
    Test-Mode 'B7-NAT' '10.0.2.2' '10.0.2.16'; Test-DepuisHote '10.0.2.15'
}
if ($Modes -contains 'HostOnly') {
    Set-Nic client 'hostonly', $HostOnly; Set-Nic test 'hostonly', $HostOnly
    Send-Vm test 'sudo mode 192.168.56.12/24' 12; Send-Vm client 'sudo mode 192.168.56.11/24' 12
    Test-Mode 'B7-HostOnly' '192.168.56.1' '192.168.56.12'; Test-DepuisHote '192.168.56.11'
}
if ($Modes -contains 'Interne') {
    Set-Nic client 'intnet', 'nettest'; Set-Nic test 'intnet', 'nettest'
    Send-Vm test 'sudo mode 10.37.3.12/24' 12; Send-Vm client 'sudo mode 10.37.3.11/24' 12
    Test-Mode 'B7-Interne' '192.168.56.1' '10.37.3.12'; Test-DepuisHote '10.37.3.11'
}
if ($Modes -contains 'Pont') {
    Set-Nic client 'bridged', $Wifi; Set-Nic test 'bridged', $Wifi
    Send-Vm test 'sudo mode dhcp' 20; Send-Vm client 'sudo mode dhcp' 20
}
if ($Modes -contains 'PontCapture') {
    # adresses donnees par le DHCP de la box : client .190, test .191
    Test-Mode 'B7-Pont' $HoteLan '192.168.1.191'; Test-DepuisHote '192.168.1.190'
}
if ($Modes -contains 'Entrant') {
    # MergbiRoua-test reste en pont (192.168.1.191) et joue l'autre machine du reseau
    $q = 'ping -c 2 -W 2 '
    Send-Vm test 'clear' 1; Send-Vm test $Id 1; Send-Vm test 'ip -br -4 a' 1
    Send-Vm test "${q}192.168.1.190   # client en pont" 6
    Set-Nic client nat;                    Send-Vm client 'sudo mode dhcp' 18;            Send-Vm test "${q}10.0.2.15   # client en NAT" 7
    Set-Nic client 'hostonly', $HostOnly;  Send-Vm client 'sudo mode 192.168.56.11/24' 12; Send-Vm test "${q}192.168.56.11   # client en host-only" 7
    Set-Nic client 'intnet', 'nettest';    Send-Vm client 'sudo mode 10.37.3.11/24' 12;    Send-Vm test "${q}10.37.3.11   # client en reseau interne" 7
    Show-Pair test; [Windows.Forms.Cursor]::Position = New-Object Drawing.Point 1360, 300; Start-Sleep 2
    Save-Screen 'B7-Entrant'
}