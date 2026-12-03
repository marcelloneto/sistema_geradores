@echo off
setlocal EnableExtensions

echo ====================================================================
echo   Sistema de Geradores - Instalador do Abridor SolidWorks (sgcad://)
echo ====================================================================
echo.

set "DEST_DIR=%LOCALAPPDATA%\SistemaGeradores"
if not exist "%DEST_DIR%" mkdir "%DEST_DIR%"

set "PS1_FILE=%DEST_DIR%\abrir_solidworks.ps1"
set "VBS_FILE=%DEST_DIR%\abrir_solidworks.vbs"
set "SELF_BAT=%~f0"

echo [1/3] Extraindo script abridor em "%PS1_FILE%"...
powershell -NoProfile -ExecutionPolicy Bypass -Command "$c = Get-Content -LiteralPath $env:SELF_BAT -Raw -Encoding UTF8; $m = [regex]::Match($c, '(?s)#__PS1_BEGIN__\r?\n(.*?)\r?\n#__PS1_END__'); if (-not $m.Success) { exit 1 }; [System.IO.File]::WriteAllText($env:PS1_FILE, $m.Groups[1].Value, [System.Text.UTF8Encoding]::new($true))"
if errorlevel 1 (
    echo [ERRO] Falha ao extrair script PowerShell.
    if /i "%~1" NEQ "--silent" pause
    exit /b 1
)

echo [2/3] Criando wrapper silencioso em "%VBS_FILE%"...
powershell -NoProfile -ExecutionPolicy Bypass -Command "$c = Get-Content -LiteralPath $env:SELF_BAT -Raw -Encoding UTF8; $m = [regex]::Match($c, '(?s)#__VBS_BEGIN__\r?\n(.*?)\r?\n#__VBS_END__'); if (-not $m.Success) { exit 1 }; $v = $m.Groups[1].Value.Replace('__PS1_PATH__', $env:PS1_FILE); [System.IO.File]::WriteAllText($env:VBS_FILE, $v, [System.Text.Encoding]::Default)"
if errorlevel 1 (
    echo [ERRO] Falha ao criar wrapper VBS.
    if /i "%~1" NEQ "--silent" pause
    exit /b 1
)

echo [3/3] Registrando protocolo sgcad:// no Windows (usuario atual)...
reg add "HKCU\Software\Classes\sgcad" /ve /d "URL:Sistema de Geradores SolidWorks" /f >nul
reg add "HKCU\Software\Classes\sgcad" /v "URL Protocol" /d "" /f >nul
reg add "HKCU\Software\Classes\sgcad\DefaultIcon" /ve /d "shell32.dll,1" /f >nul
reg add "HKCU\Software\Classes\sgcad\shell\open\command" /ve /d "wscript.exe \"%VBS_FILE%\" \"%%1\"" /f >nul

echo.
echo [OK] Instalacao concluida com sucesso!
echo      Agora voce pode clicar em "Abrir no SolidWorks" direto no navegador.
echo      Na primeira vez, marque "Sempre permitir" no aviso do Chrome/Edge.
echo.
if /i "%~1" NEQ "--silent" pause
exit /b 0

#__VBS_BEGIN__
Set objArgs = WScript.Arguments
If objArgs.Count = 0 Then WScript.Quit 0
strUrl = objArgs(0)
Set objShell = CreateObject("WScript.Shell")
strCmd = "powershell.exe -NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File ""__PS1_PATH__"" """ & Replace(strUrl, """", """""") & """"
objShell.Run strCmd, 0, False
#__VBS_END__

#__PS1_BEGIN__
param([string]$RawUrl)
Add-Type -AssemblyName System.Windows.Forms

if ([string]::IsNullOrWhiteSpace($RawUrl)) { exit 0 }

$encoded = ''
if ($RawUrl -match '[?&]path=([^&]+)') {
    $encoded = $Matches[1]
} else {
    $encoded = $RawUrl -replace '^sgcad://open/?', '' -replace '^sgcad://', ''
}

$caminho = [System.Uri]::UnescapeDataString($encoded).Trim().Trim('"').Trim("'")
if ($caminho.EndsWith('/') -and -not $caminho.EndsWith(':/')) {
    $caminho = $caminho.TrimEnd('/')
}

if ([string]::IsNullOrWhiteSpace($caminho) -or -not (Test-Path -LiteralPath $caminho)) {
    [System.Windows.Forms.MessageBox]::Show(
        "Arquivo não encontrado no caminho informado:`n`n$caminho`n`nVerifique se a unidade de rede (ex.: K:\) está conectada.",
        "Sistema de Geradores - SolidWorks",
        [System.Windows.Forms.MessageBoxButtons]::OK,
        [System.Windows.Forms.MessageBoxIcon]::Warning
    ) | Out-Null
    exit 1
}

$ext = [System.IO.Path]::GetExtension($caminho).ToLowerInvariant()
$docType = 0
if ($ext -eq '.sldprt') { $docType = 1 }
elseif ($ext -eq '.sldasm') { $docType = 2 }
elseif ($ext -eq '.slddrw') { $docType = 3 }

$abertoCom = $false
if ($docType -gt 0) {
    try {
        $sw = [Runtime.InteropServices.Marshal]::GetActiveObject('SldWorks.Application')
        $sw.Visible = $true
        $errs = 0
        $warns = 0
        $doc = $sw.OpenDoc6($caminho, $docType, 1, '', [ref]$errs, [ref]$warns)
        if ($null -ne $doc) {
            $sw.ActivateDoc3([System.IO.Path]::GetFileName($caminho), $false, 0, [ref]$errs) | Out-Null
            try {
                Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;
public class SwFocusWin {
    [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr hWnd, int nCmdShow);
    [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr hWnd);
}
"@ -ErrorAction SilentlyContinue
                $hwnd = [IntPtr]$sw.Frame().GetHWnd()
                if ($hwnd -ne [IntPtr]::Zero) {
                    [SwFocusWin]::ShowWindow($hwnd, 9) | Out-Null
                    [SwFocusWin]::SetForegroundWindow($hwnd) | Out-Null
                }
            } catch {}
            $abertoCom = $true
        }
    } catch {}
}

if (-not $abertoCom) {
    Start-Process -FilePath $caminho
}
#__PS1_END__
