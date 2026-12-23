# Partie A : creation des trois VM du mini datacenter (N = 37)
# Usage : .\creer-vms.ps1   (ne remplace jamais une VM existante)
$ErrorActionPreference = 'Stop'

$N    = 37
$Nom  = 'MergbiRoua'
$User = 'roua'
$VBox = 'C:\Program Files\Oracle\VirtualBox\VBoxManage.exe'
$Ova  = "$env:USERPROFILE\Downloads\ubuntu-cloud-2404\ubuntu-24.04-server-cloudimg-amd64.ova"
$Base = "$env:USERPROFILE\VirtualBox VMs"
$Work = "$env:USERPROFILE\VirtualBox VMs\_preparation"
$Key  = "$env:USERPROFILE\.ssh\projet_vbox"

function Invoke-VBox {
    # VBoxManage ecrit sa progression sur stderr : seul le code retour compte
    $ErrorActionPreference = 'Continue'
    & $VBox @args
    if ($LASTEXITCODE -ne 0) { throw "VBoxManage $($args -join ' ') : code $LASTEXITCODE" }
}

function Write-Utf8([string]$Path, [string]$Text) {
    # UTF-8 sans BOM et fins de ligne Unix, exiges par cloud-init
    [IO.File]::WriteAllText($Path, $Text.Replace("`r`n", "`n"), (New-Object Text.UTF8Encoding $false))
}

Add-Type -TypeDefinition @'
using System;
using System.IO;
using System.Runtime.InteropServices;
using System.Runtime.InteropServices.ComTypes;
public static class IsoWriter {
    public static void Save(object source, string path) {
        IStream s = (IStream)source;
        byte[] buf = new byte[65536];
        IntPtr read = Marshal.AllocHGlobal(4);
        try {
            using (FileStream f = File.Create(path)) {
                while (true) {
                    s.Read(buf, buf.Length, read);
                    int n = Marshal.ReadInt32(read);
                    if (n <= 0) break;
                    f.Write(buf, 0, n);
                }
            }
        } finally { Marshal.FreeHGlobal(read); }
    }
}
'@

function New-SeedIso([string]$Folder, [string]$Iso) {
    $fs = New-Object -ComObject IMAPI2FS.MsftFileSystemImage
    $fs.FileSystemsToCreate = 3          # ISO9660 + Joliet
    $fs.VolumeName = 'CIDATA'            # etiquette cherchee par cloud-init
    $fs.Root.AddTree($Folder, $false)
    [IsoWriter]::Save($fs.CreateResultImage().ImageStream, $Iso)
}

New-Item -ItemType Directory -Force $Work, (Split-Path $Key) | Out-Null
if (-not (Test-Path $Key)) {
    cmd /c "ssh-keygen -q -t ed25519 -N `"`" -C projet-vbox -f `"$Key`""
    if ($LASTEXITCODE -ne 0) { throw 'ssh-keygen a echoue' }
}
$Pub = (Get-Content "$Key.pub" -Raw).Trim()

if (-not (Get-ChildItem $Work -Filter *.vmdk)) {
    tar.exe -xf $Ova -C $Work
    if ($LASTEXITCODE -ne 0) { throw 'extraction OVA echouee' }
}
$Vmdk = (Get-ChildItem $Work -Filter *.vmdk | Select-Object -First 1).FullName

$Vms = @(
    @{ Role = 'router'; Ram = 2048; Disk = 20480
       Nics = @('--nic1', 'nat', '--nic2', 'intnet', '--intnet2', 'neta', '--nic3', 'intnet', '--intnet3', 'netb')
       Net  = @"
network:
  version: 2
  ethernets:
    enp0s3:
      dhcp4: true
    enp0s8:
      addresses: [10.$N.1.1/24]
    enp0s9:
      addresses: [10.$N.2.1/24]
"@ },
    @{ Role = 'server'; Ram = 2048; Disk = 20480
       Nics = @('--nic1', 'intnet', '--intnet1', 'netb')
       Net  = @"
network:
  version: 2
  ethernets:
    enp0s3:
      addresses: [10.$N.2.22/24]
      routes:
        - to: default
          via: 10.$N.2.1
      nameservers:
        addresses: [8.8.8.8, 1.1.1.1]
"@ },
    @{ Role = 'client'; Ram = 1024; Disk = 15360
       Nics = @('--nic1', 'intnet', '--intnet1', 'neta')
       Net  = @"
network:
  version: 2
  ethernets:
    enp0s3:
      addresses: [10.$N.1.11/24]
      routes:
        - to: default
          via: 10.$N.1.1
      nameservers:
        addresses: [8.8.8.8, 1.1.1.1]
"@ }
)

# Fichiers propres au routeur : routage et masquerade persistants
$RouterFiles = @"
  - path: /etc/sysctl.d/99-routage.conf
    content: |
      net.ipv4.ip_forward=1
  - path: /etc/nftables.conf
    permissions: '0755'
    content: |
      #!/usr/sbin/nft -f
      flush ruleset
      table ip nat {
        chain postrouting {
          type nat hook postrouting priority srcnat; policy accept;
          ip saddr 10.$N.0.0/16 oifname "enp0s3" masquerade
        }
      }
"@
$RouterCmds = @"
  - sysctl --system
  - systemctl enable nftables
  - systemctl restart nftables
"@

$Existing = (Invoke-VBox list vms) -join "`n"
foreach ($vm in $Vms) {
    $name = "$Nom-$($vm.Role)"
    if ($Existing -match "`"$name`"") { Write-Host "$name existe deja, ignoree"; continue }
    Write-Host "=== $name"

    $isRouter = $vm.Role -eq 'router'
    $seed = "$Work\seed-$($vm.Role)"
    New-Item -ItemType Directory -Force $seed | Out-Null
    Write-Utf8 "$seed\meta-data" "instance-id: $name`nlocal-hostname: $name`n"
    Write-Utf8 "$seed\network-config" (($vm.Net -replace '(?m)^network:\r?\n', '') -replace '(?m)^  ', '')
    $files = if ($isRouter) { "`n$RouterFiles" } else { '' }
    $cmds  = if ($isRouter) { "`n$RouterCmds" } else { '' }
    Write-Utf8 "$seed\user-data" @"
#cloud-config
hostname: $name
preserve_hostname: false
manage_etc_hosts: true
timezone: Africa/Tunis
users:
  - name: $User
    shell: /bin/bash
    groups: [adm, sudo]
    sudo: 'ALL=(ALL) NOPASSWD:ALL'
    lock_passwd: true
    ssh_authorized_keys:
      - $Pub
write_files:
  - path: /etc/systemd/system/getty@tty1.service.d/autologin.conf
    content: |
      [Service]
      ExecStart=
      ExecStart=-/sbin/agetty --autologin $User --noclear %I linux$files
runcmd:$cmds
  - systemctl daemon-reload
  - systemctl restart getty@tty1
  - touch /etc/cloud/cloud-init.disabled
"@
    $iso = "$Work\seed-$($vm.Role).iso"
    New-SeedIso $seed $iso

    Invoke-VBox createvm --name $name --ostype Ubuntu_64 --register --basefolder $Base
    $nics = $vm.Nics
    Invoke-VBox modifyvm $name --memory $vm.Ram --cpus 1 --vram 16 --graphicscontroller vmsvga `
        --boot1 disk --audio-enabled off --rtcuseutc on @nics
    if ($isRouter) { Invoke-VBox modifyvm $name --natpf1 'ssh,tcp,127.0.0.1,2222,,22' }

    $vdi = "$Base\$name\$name.vdi"
    Invoke-VBox clonemedium disk $Vmdk $vdi --format VDI
    # L'image source n'a pas d'UUID : la liberer, sinon la copie suivante echoue
    Invoke-VBox closemedium disk $Vmdk
    Invoke-VBox modifymedium disk $vdi --resize $vm.Disk
    Invoke-VBox storagectl $name --name SATA --add sata --controller IntelAhci --portcount 2
    Invoke-VBox storageattach $name --storagectl SATA --port 0 --device 0 --type hdd --medium $vdi
    Invoke-VBox storageattach $name --storagectl SATA --port 1 --device 0 --type dvddrive --medium $iso
    # La console serie evite un demarrage tres lent des images cloud Ubuntu
    Invoke-VBox modifyvm $name --uart1 0x3F8 4 --uartmode1 file "$Base\$name\console.log"
}
Invoke-VBox list vms
