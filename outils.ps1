# Fonctions communes : fenetres, saisie dans les consoles des VM et captures plein ecran
$VBox = 'C:\Program Files\Oracle\VirtualBox\VBoxManage.exe'
$Nom  = 'MergbiRoua'
$Cap  = Join-Path $PSScriptRoot 'captures'
New-Item -ItemType Directory -Force $Cap | Out-Null
Add-Type -AssemblyName System.Drawing, System.Windows.Forms
if (-not ('Win' -as [type])) {
Add-Type @'
using System;
using System.Collections.Generic;
using System.Runtime.InteropServices;
using System.Text;
public static class Win {
    public delegate bool EnumProc(IntPtr h, IntPtr l);
    [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
    [DllImport("user32.dll")] static extern bool EnumWindows(EnumProc p, IntPtr l);
    [DllImport("user32.dll", CharSet = CharSet.Unicode)] static extern int GetWindowText(IntPtr h, StringBuilder s, int n);
    [DllImport("user32.dll")] static extern bool IsWindowVisible(IntPtr h);
    [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int c);
    [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr h, IntPtr a, int x, int y, int w, int t, uint f);
    [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
    [StructLayout(LayoutKind.Sequential)] public struct RECT { public int L, T, R, B; }
    [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
    public static List<KeyValuePair<IntPtr, string>> All() {
        var list = new List<KeyValuePair<IntPtr, string>>();
        EnumWindows((h, l) => {
            if (IsWindowVisible(h)) {
                var s = new StringBuilder(512); GetWindowText(h, s, 512);
                if (s.Length > 0) list.Add(new KeyValuePair<IntPtr, string>(h, s.ToString()));
            }
            return true;
        }, IntPtr.Zero);
        return list;
    }
}
'@
}
[Win]::SetProcessDPIAware() | Out-Null

function Get-Win([string]$Pattern) {
    [Win]::All() | Where-Object { $_.Value -match $Pattern } | Select-Object -First 1
}
function Show-Win([string]$Pattern, [int]$X = -1, [int]$Y = 0, [int]$W = 0, [int]$H = 0) {
    $w0 = Get-Win $Pattern
    if (-not $w0) { throw "fenetre introuvable : $Pattern" }
    [Win]::ShowWindow($w0.Key, 9) | Out-Null
    $size = if ($W -gt 0) { 0 } else { 1 }     # 1 = SWP_NOSIZE
    $move = if ($X -ge 0) { 0 } else { 2 }     # 2 = SWP_NOMOVE
    # topmost puis non-topmost : passe devant sans voler durablement le premier plan
    [Win]::SetWindowPos($w0.Key, [IntPtr](-1), $X, $Y, $W, $H, 0x40 -bor $size -bor $move) | Out-Null
    [Win]::SetWindowPos($w0.Key, [IntPtr](-2), $X, $Y, $W, $H, 0x40 -bor $size -bor $move) | Out-Null
}
function Hide-Others([string]$Keep = 'VirtualBox') {
    foreach ($w0 in [Win]::All()) {
        if ($w0.Value -notmatch $Keep -and $w0.Value -ne 'Program Manager') { [Win]::ShowWindow($w0.Key, 6) | Out-Null }
    }
}
function Save-Screen([string]$Name) {
    $b = [Windows.Forms.Screen]::PrimaryScreen.Bounds
    $bmp = New-Object Drawing.Bitmap $b.Width, $b.Height
    $g = [Drawing.Graphics]::FromImage($bmp)
    $g.CopyFromScreen($b.Location, [Drawing.Point]::Empty, $b.Size)
    $f = Join-Path $Cap "$Name.png"
    $bmp.Save($f, [Drawing.Imaging.ImageFormat]::Png)
    $g.Dispose(); $bmp.Dispose()
    "capture : $f ($($b.Width)x$($b.Height))"
}
function Send-Vm([string]$Role, [string]$Command, [int]$Wait = 3) {
    # saisie reelle au clavier dans la console de la VM
    $ErrorActionPreference = 'Continue'
    & $VBox controlvm "$Nom-$Role" keyboardputstring $Command
    Start-Sleep -Milliseconds 400
    & $VBox controlvm "$Nom-$Role" keyboardputscancode 1c 9c
    Start-Sleep $Wait
}

$Id = 'echo $USER; hostname; date'
function Show-Pair([string]$Role) {
    # gestionnaire a gauche, console de la VM a droite, barre des taches visible
    Hide-Others
    Show-Win 'Gestionnaire de machines' 0 0 1366 720
    Show-Win "^$Nom-$Role [\[(].*VirtualBox" 545 0
    Start-Sleep 1
}
function Invoke-Vm([string]$Role, [object[]]$Steps) {
    # chaque commande est tapee a part pour rester visible ; un nombre = pause en secondes
    Send-Vm $Role 'clear' 1
    Send-Vm $Role $Id 1
    foreach ($s in $Steps) { if ($s -is [int]) { Start-Sleep $s } else { Send-Vm $Role $s 1 } }
}
function Save-Vm([string]$Name, [string]$Role, [object[]]$Steps = @()) {
    Invoke-Vm $Role $Steps
    Show-Pair $Role
    Save-Screen $Name
}
