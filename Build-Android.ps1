$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
if (-not $env:ANDROID_HOME) {
    if ($env:ANDROID_SDK_ROOT) { $env:ANDROID_HOME = $env:ANDROID_SDK_ROOT }
    else { $env:ANDROID_HOME = Join-Path $env:LOCALAPPDATA 'Android\Sdk' }
}
if (-not (Test-Path (Join-Path $env:ANDROID_HOME 'platforms\android-36\android.jar'))) {
    throw 'Install Android SDK Platform 36 and SDK Build Tools 35.0.0 through Android Studio SDK Manager first.'
}
if (-not $env:JAVA_HOME) {
    $jbr = Join-Path $env:ProgramFiles 'Android\Android Studio\jbr'
    if (Test-Path (Join-Path $jbr 'bin\java.exe')) { $env:JAVA_HOME = $jbr }
}
if ($env:JAVA_HOME) { $env:Path = "$env:JAVA_HOME\bin;$env:Path" }
if (-not (Get-Command java -ErrorAction SilentlyContinue)) { throw 'Install JDK 17 or Android Studio first.' }
$cache = Join-Path $env:LOCALAPPDATA 'CubeWorks-build'
$gradle = Join-Path $cache 'gradle-8.13\bin\gradle.bat'
if (-not (Test-Path $gradle)) {
    New-Item -ItemType Directory -Force $cache | Out-Null
    $zip = Join-Path $cache 'gradle-8.13-bin.zip'
    $url = 'https://services.gradle.org/distributions/gradle-8.13-bin.zip'
    Invoke-WebRequest -UseBasicParsing $url -OutFile $zip
    $expected = (Invoke-WebRequest -UseBasicParsing "$url.sha256").Content.Trim()
    if ((Get-FileHash -Algorithm SHA256 $zip).Hash.ToLower() -ne $expected.ToLower()) { throw 'Gradle checksum mismatch' }
    Expand-Archive -Path $zip -DestinationPath $cache -Force
}
& $gradle --no-daemon :app:assembleDebug :app:bundleRelease
if ($LASTEXITCODE -ne 0) { throw "Gradle build failed ($LASTEXITCODE)" }
New-Item -ItemType Directory -Force output | Out-Null
Copy-Item app/build/outputs/apk/debug/app-debug.apk output/CubeWorks.apk -Force
$signingVars = @('CUBEWORKS_KEYSTORE','CUBEWORKS_STORE_PASSWORD','CUBEWORKS_KEY_ALIAS','CUBEWORKS_KEY_PASSWORD')
$missing = @($signingVars | Where-Object { -not [Environment]::GetEnvironmentVariable($_) })
$name = if ($missing.Count -eq 0) { 'CubeWorks.aab' } else { 'CubeWorks-unsigned.aab' }
Copy-Item app/build/outputs/bundle/release/app-release.aab (Join-Path output $name) -Force
Write-Host "Files created: output/CubeWorks.apk and output/$name"
