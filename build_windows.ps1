# Compila o aplicativo a partir da pasta do projeto no Windows.
param([string]$PythonExecutable)

$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot

# Use o Python informado ou prepare o ambiente isolado do projeto.
if (-not $PythonExecutable) {
    $PythonExecutable = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
    if (-not (Test-Path -LiteralPath $PythonExecutable)) {
        python -m venv .venv
        if ($LASTEXITCODE -ne 0) { throw 'Falha ao criar o ambiente virtual.' }
    }
    & $PythonExecutable -m pip install -r requirements-v2.txt
    if ($LASTEXITCODE -ne 0) { throw 'Falha ao instalar dependencias.' }
}
# Executa todos os testes descobertos antes de gerar a distribuição.
& $PythonExecutable -m unittest discover -p 'test*.py' -v
if ($LASTEXITCODE -ne 0) { throw 'Os testes falharam.' }

# Empacota a interface em uma pasta com executável e ícone.
& $PythonExecutable -m PyInstaller --noconfirm --clean --windowed --onedir --exclude-module numpy --name DocOrganizer2 --icon assets\docorganizer.ico --add-data 'assets\docorganizer.ico;assets' app_v2.py
if ($LASTEXITCODE -ne 0) { throw 'Falha ao criar o executável.' }

# Usa a instalação local do Tesseract para incluir o executável e as bibliotecas.
$ocrSource = 'C:\Program Files\Tesseract-OCR'
if (-not (Test-Path -LiteralPath (Join-Path $ocrSource 'tesseract.exe'))) {
    throw 'Tesseract OCR com português precisa estar instalado em C:\Program Files\Tesseract-OCR.'
}
$ocrTarget = Join-Path $PSScriptRoot 'dist\DocOrganizer2\Tesseract-OCR'
New-Item -ItemType Directory -Force -Path $ocrTarget | Out-Null
Get-ChildItem -LiteralPath $ocrSource -File | Where-Object { $_.Extension -eq '.dll' -or $_.Name -eq 'tesseract.exe' } | Copy-Item -Destination $ocrTarget -Force
# Exige os modelos de português e inglês no pacote do instalador.
$dataTarget = Join-Path $ocrTarget 'tessdata'
New-Item -ItemType Directory -Force -Path $dataTarget | Out-Null
foreach ($language in @('eng.traineddata', 'por.traineddata')) {
    $source = Join-Path $ocrSource "tessdata\$language"
    if (-not (Test-Path -LiteralPath $source)) { throw "Idioma de OCR ausente: $language" }
    Copy-Item -LiteralPath $source -Destination $dataTarget -Force
}
# Copia os avisos e as informações de autoria do OCR disponíveis na instalação.
$docTarget = Join-Path $ocrTarget 'doc'
New-Item -ItemType Directory -Force -Path $docTarget | Out-Null
Get-ChildItem -LiteralPath (Join-Path $ocrSource 'doc') -File | Where-Object { $_.Name -in @('LICENSE', 'AUTHORS', 'README.md') } | Copy-Item -Destination $docTarget -Force

# Reúne as licenças distribuídas com os componentes Python selecionados.
$runtimeLicenses = Join-Path $PSScriptRoot 'dist\DocOrganizer2\licenses'
New-Item -ItemType Directory -Force -Path $runtimeLicenses | Out-Null
foreach ($package in @('pypdfium2', 'Pillow', 'pytesseract', 'packaging')) {
    $licenseSource = & $PythonExecutable -c 'import sys; from importlib.metadata import distribution; d = distribution(sys.argv[1]); entry = next(p for p in d.files if p.parts[0].endswith(".dist-info") and (p.parts[1:2] == ("licenses",) or p.name == "LICENSE")); print(d.locate_file(entry.parts[0]) / entry.parts[1])' $package
    if ($LASTEXITCODE -ne 0 -or -not (Test-Path -LiteralPath $licenseSource)) {
        throw "Licencas ausentes no pacote $package."
    }
    $packageTarget = Join-Path $runtimeLicenses $package
    New-Item -ItemType Directory -Force -Path $packageTarget | Out-Null
    Copy-Item -LiteralPath $licenseSource -Destination $packageTarget -Recurse -Force
}

# O Inno Setup transforma a pasta gerada em um instalador para o usuário atual.
$compiler = 'C:\Program Files (x86)\Inno Setup 6\ISCC.exe'
if (-not (Test-Path -LiteralPath $compiler)) { throw 'Inno Setup 6 precisa estar instalado.' }
& $compiler installer.iss
if ($LASTEXITCODE -ne 0) { throw 'Falha ao criar o instalador.' }
