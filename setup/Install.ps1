# Windows PowerShell 5.1, local files only. The entry point is Jill Setup.cmd.
[CmdletBinding()]
param(
    [ValidateSet('Menu','Animated','Check','Original','Static','Display')]
    [string]$Action = 'Menu',
    [string]$GameFolder
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$Data = Join-Path (Split-Path -Parent $PSScriptRoot) 'patches'
$Names = [ordered]@{
    Animated = 'Christmas hoodie  /  short skirt, custom walk and run'
    Static = 'Christmas hoodie  /  short skirt, original movement'
    Original = 'Original S.T.A.R.S. uniform and movement'
}
$Player = @('pl01.arc','ep01.arc')
$Weapon = @('11','12','13','14','16','17','18','19','19a','19f','1a','1b','1c') | ForEach-Object { "wep$_.arc" }

function Get-Digest([string]$Path) {
    if (-not [IO.File]::Exists($Path)) { throw "Missing file - $Path" }
    if ([IO.File]::GetAttributes($Path) -band [IO.FileAttributes]::ReparsePoint) {
        throw "Use a regular file for $Path"
    }
    return (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash
}
function Assert-Folder([string]$Path) {
    if (-not [IO.Directory]::Exists($Path) -or
        ([IO.File]::GetAttributes($Path) -band [IO.FileAttributes]::ReparsePoint)) {
        throw "Missing or linked folder - $Path"
    }
}
function Assert-Closed {
    if (Get-Process -Name bhd -ErrorAction SilentlyContinue) {
        throw 'Close Resident Evil HD Remaster and run setup again.'
    }
}
function Get-GameCandidates {
    $steam = @()
    try { $steam += Get-ItemPropertyValue -LiteralPath 'HKCU:\Software\Valve\Steam' -Name SteamPath } catch {}
    if (${env:ProgramFiles(x86)}) { $steam += Join-Path ${env:ProgramFiles(x86)} 'Steam' }
    $steam += Join-Path $env:ProgramFiles 'Steam'
    $libraries = @($steam)
    foreach ($s in ($steam | Select-Object -Unique)) {
        $vdf = Join-Path $s 'steamapps\libraryfolders.vdf'
        if ([IO.File]::Exists($vdf)) {
            foreach ($line in [IO.File]::ReadLines($vdf)) {
                if ($line -match '^\s*"path"\s+"([^"]+)"') { $libraries += $Matches[1].Replace('\\','\') }
            }
        }
    }
    foreach ($base in $libraries) {
        if ($base -notmatch '^[a-z]:[\\/]') { continue }
        $p = Join-Path $base 'steamapps\common\Resident Evil Biohazard HD REMASTER'
        if ([IO.File]::Exists("$p\bhd.exe") -and [IO.Directory]::Exists("$p\nativePC\arc")) {
            [IO.Path]::GetFullPath($p)
        }
    }
}
function Read-GameFolder {
    $choices = @(Get-GameCandidates | Select-Object -Unique)
    Write-Host ''
    Write-Host 'Select the game folder containing bhd.exe.' -ForegroundColor Cyan
    Write-Host 'In Steam, right-click Resident Evil > Manage > Browse local files.'
    for ($i = 0; $i -lt $choices.Count; $i++) { Write-Host "  $($i+1)  $($choices[$i])" }
    $question = 'Paste the folder path or enter 0 to cancel'
    if ($choices.Count) { $question = 'Enter a number, paste a folder path, or enter 0 to cancel [1]' }
    $answer = (Read-Host $question).Trim().Trim('"')
    if (!$answer -and $choices.Count) { $answer = '1' }
    if (!$answer -or $answer -eq '0') { return }
    if ($answer -match '^\d+$') {
        if ([int]$answer -lt 1 -or [int]$answer -gt $choices.Count) { throw 'Invalid choice.' }
        return $choices[([int]$answer - 1)]
    }
    return $answer
}
function Read-Choice {
    Write-Host '  1   Install Christmas hoodie with custom movement' -ForegroundColor Green
    Write-Host '  2   Check installed outfit and compatibility'
    Write-Host '  3   Install Christmas hoodie with original movement'
    Write-Host '  4   Restore the original uniform and movement'
    Write-Host '  5   Apply windowed display settings for a 3440 x 1440 monitor'
    Write-Host '  0   Exit'
    switch (Read-Host 'Choose an option') {
        '1' { return 'Animated' }
        '2' { return 'Check' }
        '3' { return 'Static' }
        '4' { return 'Original' }
        '5' { return 'Display' }
        '0' { return }
        default { throw 'Invalid option.' }
    }
}

function Get-Plan([string]$Native, [string]$Mode) {
    $manifest = [IO.File]::ReadAllText((Join-Path $Data 'index.json')) | ConvertFrom-Json
    $backup = Join-Path $Native 'JillChristmasBackup'
    foreach ($dir in @($Native,"$Native\arc","$Native\arc\pl","$Native\arc\wep")) { Assert-Folder $dir }
    foreach ($dir in @($backup,"$backup\pl","$backup\wep")) {
        if (Test-Path -LiteralPath $dir) { Assert-Folder $dir }
    }
    foreach ($file in ($Player + $Weapon)) {
        $h = $manifest.$file
        $group = if ($Player -contains $file) { 'pl' } else { 'wep' }
        $path = "$Native\arc\$group\$file"
        $current = Get-Digest $path
        $known = @{Original=$h.original; Static=$h.static; Animated=$h.animated}
        if ($known.Values -notcontains $current) {
            throw "Unrecognized game file - $file. Check for another mod or a different Steam build. No files changed."
        }
        $copy = "$backup\$group\$file"
        $original = $path
        if ([IO.File]::Exists($copy)) {
            $original = $copy
        } elseif ($current -ne $h.original) {
            # A private build may already be installed with its own verified backups.
            $legacy = "$Native\JillBeach\Originals"
            if ($group -eq 'wep') { $legacy = "$legacy\wep" }
            $original = "$legacy\$file"
            if (![IO.File]::Exists($original)) { throw "Missing original for $file. Restore $copy from your backup." }
        }
        if ((Get-Digest $original) -ne $h.original) { throw "Incorrect original backup - $original" }
        $outfit = "$Data\$file.outfit.jdp"
        $motion = "$Data\$file.motion.jdp"
        if ($Mode -ne 'Original') {
            if ($group -eq 'pl' -and (Get-Digest $outfit) -ne $h.outfitPatch) { throw "Invalid outfit patch for $file" }
            if ($Mode -eq 'Animated' -and $h.animated -ne $h.static -and (Get-Digest $motion) -ne $h.motionPatch) {
                throw "Invalid motion patch for $file"
            }
        }
        [pscustomobject]@{
            Name=$file; Path=$path; Current=$current; Hashes=$known; Target=$known[$Mode]
            Source=$original; Backup=$copy; Outfit=$outfit; Motion=$motion
        }
    }
}

function Save-Originals([string]$Native, [array]$Plan) {
    $backup = Join-Path $Native 'JillChristmasBackup'
    foreach ($dir in @($backup,"$backup\pl","$backup\wep")) {
        $null = [IO.Directory]::CreateDirectory($dir)
        Assert-Folder $dir
    }
    foreach ($job in $Plan) {
        if (![IO.File]::Exists($job.Backup)) {
            if ((Get-Digest $job.Source) -ne $job.Hashes.Original) { throw "Original changed - $($job.Name)" }
            $tempCopy = $job.Backup + '.' + [guid]::NewGuid().ToString('N') + '.tmp'
            [IO.File]::Copy($job.Source, $tempCopy, $false)
            if ((Get-Digest $tempCopy) -ne $job.Hashes.Original) { throw "Backup failed for $($job.Name)" }
            [IO.File]::Move($tempCopy, $job.Backup)
        }
        if ((Get-Digest $job.Backup) -ne $job.Hashes.Original) { throw "Backup mismatch - $($job.Name)" }
    }
    Write-Host "Verified originals in $backup"
}

function New-StagedFile($Job, [string]$TempFile) {
    $inputFile = $Job.Backup
    if ($Job.Target -eq $Job.Hashes.Original) {
        [IO.File]::Copy($inputFile, $TempFile, $false)
    } else {
        if ($Job.Hashes.Static -ne $Job.Hashes.Original) {
            $outfitFile = if ($Job.Target -eq $Job.Hashes.Static) { $TempFile } else { "$TempFile.outfit" }
            [JillChristmas.Patch]::Apply($inputFile, $Job.Outfit, $outfitFile)
            if ((Get-Digest $outfitFile) -ne $Job.Hashes.Static) { throw "Outfit check failed - $($Job.Name)" }
            $inputFile = $outfitFile
        }
        if ($Job.Target -ne $Job.Hashes.Static) {
            [JillChristmas.Patch]::Apply($inputFile, $Job.Motion, $TempFile)
        }
    }
    [IO.File]::SetAttributes($TempFile, [IO.FileAttributes]::Normal)
    if ((Get-Digest $TempFile) -ne $Job.Target) { throw "Staging check failed - $($Job.Name)" }
}
function Set-Outfit([string]$Native, [array]$Plan) {
    $todo = @($Plan | Where-Object { $_.Current -ne $_.Target })
    if ($todo.Count -eq 0) {
        Write-Host 'Already installed. All 15 game files match.' -ForegroundColor Green
        return
    }
    Assert-Closed
    if ($todo | Where-Object { $_.Target -ne $_.Hashes.Original }) {
        Add-Type -TypeDefinition ([IO.File]::ReadAllText((Join-Path $PSScriptRoot 'Patch.cs')))
    }
    Save-Originals $Native $Plan
    $stage = Join-Path $Native ('JillTemp-' + [guid]::NewGuid().ToString('N'))
    $null = [IO.Directory]::CreateDirectory($stage)
    $saved = @()
    $preserve = $false
    try {
        foreach ($job in $todo) {
            $tmp = Join-Path $stage $job.Name
            New-StagedFile $job $tmp
        }
        Assert-Closed
        foreach ($job in $todo) {
            $tmp = Join-Path $stage $job.Name
            if ((Get-Digest $job.Path) -ne $job.Current) { throw "A file changed while setup was open - $($job.Name)" }
            [IO.File]::Replace($tmp, $job.Path, "$tmp.old")
            $saved += $job
        }
        foreach ($job in $Plan) {
            if ((Get-Digest $job.Path) -ne $job.Target) { throw "Verification failed - $($job.Name)" }
        }
        Write-Host "Success. Updated $($todo.Count) files and verified all 15." -ForegroundColor Green
    } catch {
        $errorText = $_.Exception.Message
        for ($i = $saved.Count - 1; $i -ge 0; $i--) {
            $job = $saved[$i]
            $tmp = Join-Path $stage $job.Name
            try {
                if ((Get-Digest "$tmp.old") -ne $job.Current) { throw 'Invalid rollback copy.' }
                if ((Get-Digest $job.Path) -ne $job.Target) { throw 'Concurrent change.' }
                [IO.File]::Replace("$tmp.old", $job.Path, "$tmp.failed")
                if ((Get-Digest $job.Path) -ne $job.Current) { throw 'Rollback check failed.' }
            } catch { $preserve = $true }
        }
        foreach ($job in $todo) {
            if ([IO.File]::Exists((Join-Path $stage ($job.Name + '.old')))) { $preserve = $true }
        }
        if ($preserve) { throw "$errorText  Check the remaining backup files in $stage before retrying." }
        throw "$errorText  No changes kept."
    } finally {
        if (!$preserve) {
            foreach ($job in $todo) {
                $tmp = Join-Path $stage $job.Name
                foreach ($p in @($tmp, "$tmp.outfit", "$tmp.old", "$tmp.failed")) {
                    if ([IO.File]::Exists($p)) { [IO.File]::Delete($p) }
                }
            }
            [IO.Directory]::Delete($stage, $false)
        }
    }
}

function Set-DisplayPreset {
    Assert-Closed
    $base = Join-Path $env:LOCALAPPDATA 'CAPCOM'
    $missing = 'Launch the Steam game once and close it. Setup needs one Resident Evil HD REMASTER config.ini in %LOCALAPPDATA%\CAPCOM.'
    if (![IO.Directory]::Exists($base)) { throw $missing }
    $matchesIni = @(Get-ChildItem -LiteralPath $base -Directory | Where-Object {
        $_.Name -like 'Resident Evil - biohazard*HD REMASTER' -and [IO.File]::Exists((Join-Path $_.FullName 'config.ini'))
    })
    if ($matchesIni.Count -ne 1) { throw $missing }
    Assert-Folder $matchesIni[0].FullName
    $ini = Join-Path $matchesIni[0].FullName 'config.ini'
    $previous = Get-Digest $ini
    $attributes = [IO.File]::GetAttributes($ini)
    # Latin-1 maps each byte one-to-one. Unrelated options retain their original bytes.
    $encoding = [Text.Encoding]::GetEncoding(28591)
    $source = [IO.File]::ReadAllText($ini, $encoding)
    if ($source.Contains([char]0) -or $source -notmatch '(?im)^\[DISPLAY\]\s*$' -or
        $source -notmatch '(?im)^\[GRAPHICS\]\s*$') { throw 'Unrecognized settings format. See README.md.' }
    $newline = [Environment]::NewLine
    $settings = [ordered]@{
        DISPLAY = [ordered]@{Resolution='3440x1440';RefreshRate='60.00Hz';FullScreen='OFF';VSYNC='OFF';FrameRate='60FPS'}
        Window = [ordered]@{MainX='-8';MainY='-31'}
    }
    $lines = [Collections.Generic.List[string]]::new()
    $lines.AddRange([string[]]($source -split '\r?\n'))
    foreach ($section in $settings.Keys) {
        $start = -1
        $end = $lines.Count
        for ($i=0; $i -lt $lines.Count; $i++) {
            if ($lines[$i].Trim() -eq "[$section]") {
                if ($start -ge 0) { throw "Duplicate settings section - $section" }
                $start = $i
            } elseif ($start -ge 0 -and $lines[$i].Trim().StartsWith('[') -and $end -eq $lines.Count) {
                $end = $i
            }
        }
        if ($start -lt 0) {
            $start = $lines.Count
            $lines.Add("[$section]")
            $end = $lines.Count
        }
        foreach ($key in $settings[$section].Keys) {
            $line = "$key=$($settings[$section][$key])"
            $found = $false
            for ($i=$start+1; $i -lt $end; $i++) {
                if ($lines[$i] -match "^\s*$key\s*=") { $lines[$i] = $line; $found = $true }
            }
            if (!$found) { $lines.Insert($end, $line); $end++ }
        }
    }
    $new = $lines -join $newline
    if ($source -ceq $new) { Write-Host 'The windowed preset is already active.' -ForegroundColor Green; return }
    Write-Host "Settings file - $ini"
    Write-Host 'For a 3440 x 1440 display only. Windowed, 60 Hz, 60 FPS, VSync off.'
    Write-Host 'Title bar above the screen. Your current config.ini will be backed up.'
    if ((Read-Host 'Apply this preset? [y/N]') -ne 'y') { return }
    $suffix = (Get-Date -Format 'yyyyMMdd-HHmmss-fff')
    $backup = "$ini.before-Jill-$suffix.bak"
    $tmp = "$ini.Jill-$suffix.tmp"
    Assert-Closed
    if ((Get-Digest $ini) -ne $previous) { throw 'Settings have changed. Run setup again.' }
    [IO.File]::Copy($ini, $backup, $false)
    if ((Get-Digest $backup) -ne $previous) { throw 'Could not confirm the display backup.' }
    Write-Host "Previous settings saved in $backup"
    $stream = [IO.File]::Open($tmp, [IO.FileMode]::CreateNew, [IO.FileAccess]::Write)
    try {
        $buffer = $encoding.GetBytes($new)
        $stream.Write($buffer, 0, $buffer.Length)
        $stream.Flush($true)
    } finally { $stream.Dispose() }
    $expected = Get-Digest $tmp
    if ((Get-Digest $ini) -ne $previous) { throw 'Settings have changed. Run setup again.' }
    try {
        if ($attributes -band [IO.FileAttributes]::ReadOnly) { (Get-Item -LiteralPath $ini -Force).IsReadOnly = $false }
        [IO.File]::Replace($tmp, $ini, "$tmp.old")
        if ((Get-Digest $ini) -ne $expected) { throw "Display verification failed. Restore $backup" }
        [IO.File]::Delete("$tmp.old")
    } finally {
        if ([IO.File]::Exists($ini)) { [IO.File]::SetAttributes($ini, $attributes) }
    }
    Write-Host 'Windowed display preset applied. Leave Full Screen off.' -ForegroundColor Green
}

try {
    Write-Host ''
    Write-Host '  JILL   /   CHRISTMAS HOODIE' -ForegroundColor Cyan
    Write-Host '  Resident Evil HD Remaster     Steam for Windows     v1.0'
    Write-Host ''
    if ($Action -eq 'Menu') {
        $selection = Read-Choice
        if (!$selection) { exit 0 }
        $Action = $selection
    }
    if ($Action -eq 'Display') { Set-DisplayPreset; exit 0 }
    if (!$GameFolder) { $GameFolder = Read-GameFolder }
    if (!$GameFolder) { exit 0 }
    $root = [IO.Path]::GetFullPath($GameFolder)
    if ([IO.Path]::GetFileName($root.TrimEnd('\')) -eq 'nativePC') {
        $root = [IO.Path]::GetDirectoryName($root.TrimEnd('\'))
    }
    if (![IO.File]::Exists("$root\bhd.exe")) { throw 'Select the folder that contains bhd.exe and nativePC.' }
    Write-Host "Game folder   $root"
    $native = Join-Path $root 'nativePC'
    $mode = if ($Action -eq 'Check') { 'Animated' } else { $Action }
    Write-Host 'Checking the mod and all 15 game files...'
    $plan = @(Get-Plan $native $mode)
    if ($plan.Count -ne 15) { throw 'File count mismatch.' }
    $currentSet = 'Combination of known versions'
    foreach ($key in $Names.Keys) {
        if (!($plan | Where-Object { $_.Current -ne $_.Hashes[$key] })) { $currentSet = $Names[$key]; break }
    }
    Write-Host "Current       $currentSet"
    if ($Action -eq 'Check') {
        Write-Host 'All 15 files recognized. Patch files and originals verified. No changes made.' -ForegroundColor Green
        exit 0
    }
    Write-Host "Selected      $($Names[$mode])" -ForegroundColor Cyan
    if ($plan | Where-Object { $_.Current -ne $_.Target }) {
        if ((Read-Host 'Close the game. Apply this change? [y/N]') -ne 'y') { Write-Host 'Cancelled.'; exit 0 }
    }
    Set-Outfit $native $plan
    Write-Host "Launch through Steam and choose Jill's default S.T.A.R.S. outfit."
    Write-Host 'If the picture is washed out, see README.md or use option 5 on a 3440 x 1440 monitor.'
    exit 0
} catch {
    Write-Host ("Stopped. " + $_.Exception.Message) -ForegroundColor Red
    exit 1
}
