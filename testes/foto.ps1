# Fotografa só a janela do Vulto for Editors (nada mais da tela). Uso: foto.ps1 saida.png [pid]
param($saida, [int]$id = 0)
Add-Type -AssemblyName System.Drawing
Add-Type @"
using System; using System.Runtime.InteropServices;
public static class J { [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out R r); [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr d, uint f); [DllImport("user32.dll")] public static extern IntPtr SetThreadDpiAwarenessContext(IntPtr c); public struct R { public int L, T, D, B; } }
"@
[void][J]::SetThreadDpiAwarenessContext([IntPtr](-4))
$p = Get-Process 'Vulto for Editors' -ErrorAction Stop | Where-Object { $_.MainWindowHandle -ne 0 -and ($id -eq 0 -or $_.Id -eq $id) } | Select-Object -First 1
if (-not $p) { 'sem janela aberta'; exit 1 }
$r = New-Object J+R; [void][J]::GetWindowRect($p.MainWindowHandle, [ref]$r)
$b = New-Object Drawing.Bitmap ($r.D - $r.L), ($r.B - $r.T); $g = [Drawing.Graphics]::FromImage($b); $h = $g.GetHdc()
[void][J]::PrintWindow($p.MainWindowHandle, $h, 2); $g.ReleaseHdc($h); $b.Save($saida); "$($b.Width)x$($b.Height) pid $($p.Id) $($p.MainWindowTitle)"
