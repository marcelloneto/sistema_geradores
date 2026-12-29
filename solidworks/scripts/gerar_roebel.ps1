param(
    [string]$Equacoes,
    [string]$Peca,
    [string]$Propriedades,
    [switch]$ListarConfiguracoes,
    [switch]$InventariarEquacoes,
    [Parameter(Mandatory = $true)][ValidateSet('roebel', 'cavalete', 'enchimento', 'forma', 'transposicao_alinhada', 'transposicao_topo', 'transposicao_fundo')][string]$Modelo,
    [Parameter(Mandatory = $true)][string]$ArquivoTemplate
)

$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)

try {
    $desktopSession = (Get-Process -Id $PID).SessionId
    $processo = Get-Process -Name SLDWORKS -ErrorAction SilentlyContinue |
        Where-Object SessionId -eq $desktopSession | Select-Object -First 1
    if (!$processo) { throw 'Abra o SolidWorks na mesma sessao Windows do servidor do piloto.' }

    $template = switch ($Modelo) {
        'roebel' { $env:SOLIDWORKS_ROEBEL_TEMPLATE }
        'cavalete' { $env:SOLIDWORKS_CAVALETE_TEMPLATE }
        'enchimento' { $env:SOLIDWORKS_ENCHIMENTO_TEMPLATE }
        'forma' { $env:SOLIDWORKS_FORMA_TEMPLATE }
        { $_ -in @('transposicao_alinhada', 'transposicao_topo', 'transposicao_fundo') } { $env:SOLIDWORKS_TRANSPOSICAO_ALINHADA_TEMPLATE }
    }
    if (!$template) {
        $template = Get-ChildItem -LiteralPath 'HKCU:\Software\SolidWorks' |
            Where-Object PSChildName -Match '^SOLIDWORKS \d{4}$' |
            Sort-Object PSChildName -Descending | ForEach-Object {
                $chave = Join-Path $_.PSPath 'ExtReferences'
                $pastas = (Get-ItemProperty -LiteralPath $chave -ErrorAction SilentlyContinue).'Document Template Folders'
                foreach ($pasta in ($pastas -split ';')) {
                    if (!$pasta) { continue }
                    $candidato = Join-Path $pasta (Join-Path 'BOBINAS-BARRAS' $ArquivoTemplate)
                    if (Test-Path -LiteralPath $candidato -PathType Leaf) { $candidato }
                }
            } | Select-Object -First 1
    }
    if (!$template -or !(Test-Path -LiteralPath $template -PathType Leaf)) {
        throw "Template $ArquivoTemplate nao encontrado nas pastas do SolidWorks."
    }

    $interop = Split-Path -Parent $processo.Path
    $swDll = Join-Path $interop 'SolidWorks.Interop.sldworks.dll'
    $constDll = Join-Path $interop 'SolidWorks.Interop.swconst.dll'
    Add-Type -Path $swDll
    Add-Type -Path $constDll
    $codigo = @('GeradorRoebel.cs', 'PropriedadesCAD.cs', 'EquacoesModeloCAD.cs') | ForEach-Object { Join-Path $PSScriptRoot $_ }
    Add-Type -Path $codigo -ReferencedAssemblies @($swDll, $constDll)
    if ($ListarConfiguracoes) {
        $configuracoes = @([GeradorRoebel]::Configuracoes($template))
        @{ configuracoes = $configuracoes } | ConvertTo-Json -Compress
        exit 0
    }
    if ($InventariarEquacoes) {
        $variaveis = @([GeradorRoebel]::Inventariar($template))
        @{ variaveis = $variaveis } | ConvertTo-Json -Compress
        exit 0
    }
    if (!$Equacoes -or !$Peca) { throw 'Informe os arquivos de equacoes e da peca.' }

    $dados = [System.Collections.Generic.Dictionary[string,System.Collections.Generic.Dictionary[string,string]]]::new([StringComparer]::Ordinal)
    if ($Propriedades) {
        $manifesto = Get-Content -LiteralPath $Propriedades -Raw -Encoding utf8 | ConvertFrom-Json
        foreach ($config in $manifesto.PSObject.Properties) {
            $campos = [System.Collections.Generic.Dictionary[string,string]]::new([StringComparer]::Ordinal)
            foreach ($campo in $config.Value.PSObject.Properties) {
                $campos.Add($campo.Name, [string]$campo.Value)
            }
            $dados.Add($config.Name, $campos)
        }
    }
    $camposPreenchidos = @($dados.Values | ForEach-Object { $_.Keys } | Sort-Object -Unique)
    if ($camposPreenchidos.Count -gt 0) {
        $perfil = if ($dados.Count -gt 1) { 'PROP. PART. INSIGHT.prtprp' } else { 'PROP. PART. INSIGHT 1.prtprp' }
        $caminhoPerfil = Get-ChildItem -LiteralPath 'HKCU:\Software\SolidWorks' |
            Where-Object PSChildName -Match '^SOLIDWORKS \d{4}$' |
            Sort-Object PSChildName -Descending | ForEach-Object {
                $chave = Join-Path $_.PSPath 'ExtReferences'
                $pastas = (Get-ItemProperty -LiteralPath $chave -ErrorAction SilentlyContinue).'Custom Property Folders'
                foreach ($pasta in ($pastas -split ';')) {
                    if (!$pasta) { continue }
                    $candidato = Join-Path $pasta $perfil
                    if (Test-Path -LiteralPath $candidato -PathType Leaf) { $candidato }
                }
            } | Select-Object -First 1
        if (!$caminhoPerfil) { throw "Perfil $perfil nao encontrado nas pastas de propriedades do SolidWorks." }
        $xml = [xml](Get-Content -LiteralPath $caminhoPerfil -Raw -Encoding utf8)
        $nomesCampos = @($xml.SelectNodes('//Control[@ApplyTo="Config"]') | ForEach-Object { $_.PropName })
        foreach ($campo in $camposPreenchidos) {
            if ($campo -cnotin $nomesCampos) { throw "A propriedade $campo nao consta no perfil $perfil." }
        }
    }
    [GeradorRoebel]::Gerar($template, $Equacoes, $Peca, $Modelo, $dados)
} catch {
    [Console]::Error.WriteLine($_.Exception.GetBaseException().Message)
    exit 1
}
