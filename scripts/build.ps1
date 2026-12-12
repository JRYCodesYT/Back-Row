param(
    [string]$Python,
    [string]$SdkArchive
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
if (!$Python) { $Python = Join-Path $Root ".venv\Scripts\python.exe" }
if (!(Test-Path -LiteralPath $Python)) {
    throw "Create the build environment first. See README.md."
}
$Python = (Resolve-Path -LiteralPath $Python).Path

$Build = Join-Path $Root ".build"
$HostFiles = Join-Path $Build "host"
$Sdk = Join-Path $Build "webview2"
$Dist = Join-Path $Root "dist"
New-Item -ItemType Directory -Force -Path $Build, $HostFiles, $Dist | Out-Null

if (!$SdkArchive) {
    $SdkArchive = Join-Path $Build "webview2-1.0.2903.40.zip"
    if (!(Test-Path -LiteralPath $SdkArchive)) {
        $Url = "https://api.nuget.org/v3-flatcontainer/microsoft.web.webview2/1.0.2903.40/microsoft.web.webview2.1.0.2903.40.nupkg"
        Invoke-WebRequest -Uri $Url -OutFile $SdkArchive
    }
}

$Expected = "EF128016DD1E51C59178C827ED5B8AA3322C57AFA8675D930F8109505542AD74"
if ((Get-FileHash -LiteralPath $SdkArchive -Algorithm SHA256).Hash -ne $Expected) {
    throw "The WebView2 SDK checksum did not match."
}
Expand-Archive -LiteralPath $SdkArchive -DestinationPath $Sdk -Force

$Lib = Join-Path $Sdk "lib\net462"
if (!(Test-Path -LiteralPath $Lib)) { $Lib = Join-Path $Sdk "lib\net45" }
$Names = @("Microsoft.Web.WebView2.Core.dll", "Microsoft.Web.WebView2.WinForms.dll", "WebView2Loader.dll")
foreach ($Name in $Names[0..1]) {
    Copy-Item -LiteralPath (Join-Path $Lib $Name) -Destination $HostFiles
}
Copy-Item -LiteralPath (Join-Path $Sdk "build\native\x64\WebView2Loader.dll") -Destination $HostFiles

$Compiler = Join-Path $env:WINDIR "Microsoft.NET\Framework64\v4.0.30319\csc.exe"
if (!(Test-Path -LiteralPath $Compiler)) { throw "The .NET Framework C# compiler was not found." }
$Window = Join-Path $HostFiles "BackRowWindow.exe"
$References = @(
    "/r:System.Windows.Forms.dll",
    "/r:System.Drawing.dll",
    "/r:$HostFiles\Microsoft.Web.WebView2.Core.dll",
    "/r:$HostFiles\Microsoft.Web.WebView2.WinForms.dll"
)
& $Compiler /nologo /target:winexe /platform:x64 "/out:$Window" @References (Join-Path $Root "windows\BackRowWindow.cs")
if ($LASTEXITCODE -ne 0) { throw "The Windows viewer did not compile." }

$Options = @(
    "-m", "PyInstaller", "--noconfirm", "--onefile", "--windowed",
    "--name", "Back-Row", "--distpath", $Dist, "--workpath", (Join-Path $Build "pyinstaller"),
    "--specpath", $Build, "--collect-all", "pypdfium2", "--collect-all", "pypdfium2_raw",
    "--add-data", ("$Root\backrow\assets" + ":backrow/assets")
)
foreach ($Name in ($Names + "BackRowWindow.exe")) {
    $Options += @("--add-data", ("$HostFiles\$Name" + ":."))
}

Push-Location $Root
try {
    & $Python @Options "back_row.py"
    if ($LASTEXITCODE -ne 0) { throw "PyInstaller failed." }

    $Release = Join-Path $Build "release"
    $Notices = Join-Path $Release "licenses"
    New-Item -ItemType Directory -Force -Path $Release, $Notices | Out-Null
    foreach ($File in @("$Dist\Back-Row.exe", "$Root\docs\GETTING_STARTED.txt", "$Root\LICENSE", "$Root\THIRD_PARTY_NOTICES.md")) {
        Copy-Item -LiteralPath $File -Destination $Release
    }
    Copy-Item -LiteralPath "$Root\examples\bicycle-racks.pdf" -Destination $Release
    Copy-Item -LiteralPath "$Sdk\LICENSE.txt" -Destination "$Notices\WebView2-LICENSE.txt"
    Copy-Item -LiteralPath "$Sdk\NOTICE.txt" -Destination "$Notices\WebView2-NOTICE.txt"
    & $Python "$Root\scripts\collect_licenses.py" $Notices
    if ($LASTEXITCODE -ne 0) { throw "Could not collect dependency notices." }

    $Zip = Join-Path $Dist "Back-Row-v0.1.0-beta-Windows-x64.zip"
    Compress-Archive -Path "$Release\*" -DestinationPath $Zip -Force
    (Get-FileHash -LiteralPath $Zip -Algorithm SHA256).Hash.ToLowerInvariant() |
        Set-Content -LiteralPath "$Zip.sha256" -Encoding ascii
    Write-Output "Windows release: $Zip"
} finally {
    Pop-Location
}
