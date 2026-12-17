param(
    [string]$Version = '',
    [string]$KeepMdDir = (Join-Path $env:LOCALAPPDATA 'Programs\KeepMD'),
    [switch]$SkipRegister,
    [switch]$SkipShortcuts
)

$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent

if (-not $Version) {
    $cmake = Get-Content -LiteralPath (Join-Path $root 'CMakeLists.txt') -Raw -Encoding UTF8
    if ($cmake -match 'project\(\s*KeepMD\s+VERSION\s+([0-9]+\.[0-9]+\.[0-9]+[^\s\)]*)') {
        $Version = $Matches[1]
    } else {
        throw 'Could not determine version from CMakeLists.txt; pass -Version explicitly.'
    }
}

function Set-RegistryString {
    param([string]$SubKey, [string]$Name, [string]$Value)
    $key = [Microsoft.Win32.Registry]::CurrentUser.CreateSubKey($SubKey)
    try {
        $key.SetValue($Name, $Value, [Microsoft.Win32.RegistryValueKind]::String)
    } finally {
        $key.Dispose()
    }
}

function Set-RegistryNone {
    param([string]$SubKey, [string]$Name)
    $key = [Microsoft.Win32.Registry]::CurrentUser.CreateSubKey($SubKey)
    try {
        $key.SetValue($Name, [byte[]]@(), [Microsoft.Win32.RegistryValueKind]::None)
    } finally {
        $key.Dispose()
    }
}

function Get-RegistryString {
    param([string]$SubKey, [string]$Name)
    $key = [Microsoft.Win32.Registry]::CurrentUser.OpenSubKey($SubKey, $false)
    if (-not $key) { return $null }
    try {
        return $key.GetValue($Name, $null, [Microsoft.Win32.RegistryValueOptions]::DoNotExpandEnvironmentNames)
    } finally {
        $key.Dispose()
    }
}

function Assert-NotRunningTarget {
    param([string]$ProcessName, [string]$TargetExe)
    if (-not (Test-Path -LiteralPath $TargetExe)) { return }
    $resolved = [IO.Path]::GetFullPath($TargetExe)
    $running = @(Get-Process -Name $ProcessName -ErrorAction SilentlyContinue | Where-Object {
        $_.Path -and ([IO.Path]::GetFullPath($_.Path) -ieq $resolved)
    })
    if ($running.Count) {
        $pids = ($running | ForEach-Object { $_.Id }) -join ', '
        throw "Cannot overwrite $TargetExe while it is running (PID: $pids). Close it first and re-run deploy.ps1."
    }
}

function Deploy-PackageTree {
    param(
        [string]$ExeName,
        [string]$BuildExe,
        [string]$DistDir,
        [string]$TargetDir,
        [string[]]$MigrateFromBuild = @()
    )
    if (-not (Test-Path -LiteralPath $BuildExe)) {
        throw "Built executable not found: $BuildExe. Run tools/build.ps1 first."
    }
    New-Item -ItemType Directory -Path $TargetDir -Force | Out-Null
    $targetExe = Join-Path $TargetDir $ExeName
    $useDist = $false
    $distExe = Join-Path $DistDir $ExeName
    if (Test-Path -LiteralPath $distExe) {
        $buildHash = (Get-FileHash -LiteralPath $BuildExe -Algorithm SHA256).Hash
        $distHash = (Get-FileHash -LiteralPath $distExe -Algorithm SHA256).Hash
        if ($buildHash -eq $distHash) {
            $useDist = $true
        } else {
            Write-Warning "$DistDir is out of date with $BuildExe; deploying $BuildExe directly (re-run package.ps1 to refresh docs/results in target)."
        }
    }
    if ($useDist) {
        $preserve = @('keepmd.ini')
        Get-ChildItem -LiteralPath $DistDir -Recurse -File | ForEach-Object {
            $rel = [IO.Path]::GetRelativePath($DistDir, $_.FullName)
            if ($preserve -contains $_.Name) { return }
            $dest = Join-Path $TargetDir $rel
            New-Item -ItemType Directory -Path (Split-Path $dest -Parent) -Force | Out-Null
            Copy-Item -LiteralPath $_.FullName -Destination $dest -Force
        }
    } else {
        Copy-Item -LiteralPath $BuildExe -Destination $targetExe -Force
    }
    $buildDir = Split-Path $BuildExe -Parent
    foreach ($name in $MigrateFromBuild) {
        $src = Join-Path $buildDir $name
        $dst = Join-Path $TargetDir $name
        if ((Test-Path -LiteralPath $src) -and -not (Test-Path -LiteralPath $dst)) {
            Copy-Item -LiteralPath $src -Destination $dst
            Write-Host "Migrated config: $src -> $dst"
        }
    }
    return $targetExe
}

function Register-MarkdownSupport {
    param([string]$KeepMdExe)
    $command = "`"$KeepMdExe`" `"%1`""
    $icon = "`"$KeepMdExe`",0"
    $capabilities = 'Software\KeepMD\Capabilities'

    Set-RegistryString 'Software\Classes\KeepMD.Markdown' '' 'Markdown document'
    Set-RegistryString 'Software\Classes\KeepMD.Markdown\DefaultIcon' '' $icon
    Set-RegistryString 'Software\Classes\KeepMD.Markdown\shell\open\command' '' $command

    Set-RegistryString 'Software\Classes\Applications\keepmd.exe' 'FriendlyAppName' 'KeepMD'
    Set-RegistryString 'Software\Classes\Applications\keepmd.exe\DefaultIcon' '' $icon
    Set-RegistryString 'Software\Classes\Applications\keepmd.exe\shell\open\command' '' $command

    Set-RegistryString $capabilities 'ApplicationName' 'KeepMD'
    Set-RegistryString $capabilities 'ApplicationDescription' 'Native Markdown reader and source editor'
    Set-RegistryString 'Software\RegisteredApplications' 'KeepMD' $capabilities

    foreach ($ext in @('.md', '.markdown', '.mmd')) {
        Set-RegistryNone "Software\Classes\$ext\OpenWithProgids" 'KeepMD.Markdown'
        Set-RegistryString 'Software\Classes\Applications\keepmd.exe\SupportedTypes' $ext ''
        Set-RegistryString "$capabilities\FileAssociations" $ext 'KeepMD.Markdown'
    }

    # Update Explorer OpenWithProgids / OpenWithList for .md without touching UserChoice.
    Set-RegistryNone 'Software\Microsoft\Windows\CurrentVersion\Explorer\FileExts\.md\OpenWithProgids' 'KeepMD.Markdown'
    $mruKey = [Microsoft.Win32.Registry]::CurrentUser.CreateSubKey('Software\Microsoft\Windows\CurrentVersion\Explorer\FileExts\.md\OpenWithList')
    try {
        $mruList = [string]$mruKey.GetValue('MRUList', '')
        $hasKeepMd = $false
        foreach ($name in $mruKey.GetValueNames()) {
            if ($name -ne 'MRUList' -and ([string]$mruKey.GetValue($name, '') -ieq 'keepmd.exe')) {
                $hasKeepMd = $true
                break
            }
        }
        if (-not $hasKeepMd) {
            foreach ($letter in [char[]]'abcdefghijklmnopqrstuvwxyz') {
                if ($mruKey.GetValueNames() -notcontains [string]$letter) {
                    $mruKey.SetValue([string]$letter, 'keepmd.exe', [Microsoft.Win32.RegistryValueKind]::String)
                    $mruKey.SetValue('MRUList', $mruList + $letter, [Microsoft.Win32.RegistryValueKind]::String)
                    break
                }
            }
        }
    } finally {
        $mruKey.Dispose()
    }

    # Update any existing per-user KeepMD handler entries (such as stale build/release paths) to the deployed EXE.
    foreach ($sub in @('Software\Classes\.md', 'Software\Classes\Markdown')) {
        foreach ($leaf in @('DefaultIcon', 'shell\open\command')) {
            $path = "$sub\$leaf"
            $cur = Get-RegistryString $path ''
            if ($cur -and ($cur -match '(?i)keepmd\.exe')) {
                Set-RegistryString $path '' ($(if ($leaf -eq 'DefaultIcon') { $icon } else { $command }))
            }
        }
    }

    Add-Type -Namespace KeepMdShell -Name Notify -MemberDefinition @'
        [System.Runtime.InteropServices.DllImport("shell32.dll")]
        public static extern void SHChangeNotify(int wEventId, uint uFlags, System.IntPtr dwItem1, System.IntPtr dwItem2);
'@ -ErrorAction SilentlyContinue | Out-Null
    [KeepMdShell.Notify]::SHChangeNotify(0x08000000, 0, [IntPtr]::Zero, [IntPtr]::Zero)
}

function Set-StartMenuShortcut {
    param([string]$ShortcutName, [string]$TargetPath, [string]$Arguments = '', [string]$Description = '')
    $programsDir = Join-Path $env:APPDATA 'Microsoft\Windows\Start Menu\Programs'
    $lnkPath = Join-Path $programsDir "$ShortcutName.lnk"
    $shell = New-Object -ComObject WScript.Shell
    try {
        $shortcut = $shell.CreateShortcut($lnkPath)
        $shortcut.TargetPath = $TargetPath
        if ($Arguments) { $shortcut.Arguments = $Arguments }
        $shortcut.WorkingDirectory = Split-Path $TargetPath -Parent
        $shortcut.IconLocation = "$TargetPath,0"
        if ($Description) { $shortcut.Description = $Description }
        $shortcut.Save()
    } finally {
        [void][Runtime.InteropServices.Marshal]::ReleaseComObject($shell)
    }
}

$buildKeepMd = Join-Path $root 'build/release/keepmd.exe'
$distKeepMd = Join-Path $root "dist/KeepMD-$Version-windows-x64"
$targetKeepMdExe = Join-Path $KeepMdDir 'keepmd.exe'
Assert-NotRunningTarget -ProcessName 'keepmd' -TargetExe $targetKeepMdExe
$deployedKeepMd = Deploy-PackageTree -ExeName 'keepmd.exe' -BuildExe $buildKeepMd -DistDir $distKeepMd -TargetDir $KeepMdDir -MigrateFromBuild @('keepmd.ini')
Write-Output "Deployed KeepMD ($Version): $deployedKeepMd"

if (-not $SkipRegister) {
    Register-MarkdownSupport -KeepMdExe $deployedKeepMd
    Write-Output "Registered .md/.markdown/.mmd OpenWith & handlers for: $deployedKeepMd"
}

if (-not $SkipShortcuts) {
    Set-StartMenuShortcut -ShortcutName 'KeepMD' -TargetPath $deployedKeepMd -Description 'KeepMD native Markdown reader and editor'
    Write-Output 'Updated Start Menu shortcut.'
}
