# Deterministically package Linux arm64 Lambda bundle on Windows PowerShell
$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"

$RootDir = Resolve-Path (Join-Path $PSScriptRoot "..")
$OutDir = Join-Path $RootDir "infrastructure\terraform\builds"
$TmpDir = Join-Path $RootDir ".lambda_build_tmp"
$PythonExe = Join-Path $RootDir ".venv\Scripts\python.exe"
if (-not (Test-Path $PythonExe)) { $PythonExe = "python" }

if (Test-Path $TmpDir) { Remove-Item $TmpDir -Recurse -Force }
if (Test-Path $OutDir) { Remove-Item $OutDir -Recurse -Force }
New-Item -ItemType Directory -Path $TmpDir | Out-Null
New-Item -ItemType Directory -Path $OutDir | Out-Null

# Note: boto3/botocore are omitted or optional since AWS Lambda Python 3.10 runtime provides them,
# keeping the bundle fast and compact (< 25 MB). Keeping pure deps here for deterministic builds:
& $PythonExe -m pip install --target $TmpDir `
  --platform manylinux2014_aarch64 --implementation cp --python-version 3.10 --only-binary=:all: `
  fastapi mangum pydantic pydantic-settings email-validator httpx cryptography PyJWT fpdf2 python-multipart
if ($LASTEXITCODE -ne 0) { throw "pip install failed with exit code $LASTEXITCODE" }

Copy-Item (Join-Path $RootDir "backend\app") (Join-Path $TmpDir "app") -Recurse
Copy-Item (Join-Path $RootDir "backend\lambdas") (Join-Path $TmpDir "lambdas") -Recurse

$ZipPath = Join-Path $OutDir "lambda_bundle.zip"
& $PythonExe -c "import os, zipfile; src=r'$TmpDir'; dst=r'$ZipPath'; z=zipfile.ZipFile(dst, 'w', zipfile.ZIP_DEFLATED); [z.write(os.path.join(r,f), os.path.relpath(os.path.join(r,f), src)) for r,_,fs in os.walk(src) for f in fs if '__pycache__' not in r]; z.close()"
if ($LASTEXITCODE -ne 0) { throw "zip creation failed" }

Remove-Item $TmpDir -Recurse -Force
$SizeMB = [math]::Round((Get-Item $ZipPath).Length / 1MB, 2)
Write-Host "Built Linux arm64 bundle ($SizeMB MB) at $ZipPath" -ForegroundColor Green
