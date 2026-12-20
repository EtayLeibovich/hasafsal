# Control script for the three agents of "HaSafsal". ASCII only (Windows PowerShell 5.1).
#
#   .\agents\lab.ps1 status    # the idea board
#   .\agents\lab.ps1 update    # agent 1: fetch new games and rebuild the site
#   .\agents\lab.ps1 ideas     # agent 2: propose 3 new ideas into agents\IDEAS.md
#   .\agents\lab.ps1 build     # agent 3: build the oldest approved idea in the lab folder
#   .\agents\lab.ps1 preview   # open the lab version of the site
#   .\agents\lab.ps1 accept    # merge the lab version into the real site
#   .\agents\lab.ps1 reject "why"   # throw the lab version away

param([Parameter(Position = 0)][string]$Cmd = "status", [Parameter(Position = 1)][string]$Note = "")

$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8   # claude prints UTF-8 Hebrew
$OutputEncoding = [System.Text.Encoding]::UTF8
$Main = Split-Path -Parent $PSScriptRoot
$Lab = Join-Path $env:USERPROFILE "football-subs-lab"      # outside OneDrive on purpose
$Py = Join-Path $Main ".venv\Scripts\python.exe"
$LogDir = Join-Path $Main "data\logs"
New-Item -ItemType Directory -Force $LogDir | Out-Null
Set-Location $Main

function Write-Log($msg) {
    $line = "{0:yyyy-MM-dd HH:mm} | {1}" -f (Get-Date), $msg
    Write-Host $line
    Add-Content -Path (Join-Path $LogDir "agents.log") -Value $line -Encoding UTF8
}
function Invoke-Board { & $Py (Join-Path $Main "agents\ideas_board.py") @args }

function Remove-Lab {
    if (Test-Path (Join-Path $Lab "data")) { cmd /c rmdir (Join-Path $Lab "data") | Out-Null }  # unlink only, never delete data
    if (Test-Path $Lab) { git -C $Main worktree remove --force $Lab }
    git -C $Main worktree prune
}

switch ($Cmd) {
    "status" { Invoke-Board show }

    "update" { & $Py (Join-Path $Main "agents\update.py") }

    "ideas" {
        Write-Log "ideas agent: start"
        $out = claude -p "Follow the instructions in agents/ideas_agent.md. Today is $(Get-Date -Format yyyy-MM-dd)." `
            --permission-mode acceptEdits `
            --allowedTools "Read" "Glob" "Grep" "WebSearch" "Edit(agents/IDEAS.md)"
        Write-Log "ideas agent: $($out | Select-Object -Last 1)"
    }

    "build" {
        $num = (Invoke-Board next | Out-String).Trim()
        if (-not $num) { Write-Log "builder: no approved idea - nothing to do"; return }
        if ($num -eq "BUSY") { Write-Log "builder: an idea is still waiting for your review - run accept or reject first"; return }
        if ((git -C $Main rev-parse --verify --quiet HEAD) -eq $null) { throw "no commit on main yet" }

        Remove-Lab
        $branch = "idea/$num"
        if (git -C $Main branch --list $branch) { git -C $Main branch -D $branch | Out-Null }
        git -C $Main worktree add -b $branch $Lab HEAD | Out-Null
        cmd /c mklink /J (Join-Path $Lab "data") (Join-Path $Main "data") | Out-Null
        Copy-Item (Join-Path $Main "site\data.js") (Join-Path $Lab "site\data.js")
        Copy-Item (Join-Path $Main "agents\IDEAS.md") (Join-Path $Lab "agents\current_idea.md") -Force  # git-ignored
        Invoke-Board set $num building | Out-Null
        Write-Log "builder: idea #$num started in $Lab"

        $env:PATH = (Join-Path $Main ".venv\Scripts") + ";" + $env:PATH
        Push-Location $Lab
        try {
            claude -p "Build idea #$num. Follow the instructions in agents/builder_agent.md." `
                --permission-mode acceptEdits `
                --allowedTools "Read" "Glob" "Grep" "Edit" "Write" "Bash(python *)" "Bash(node --check *)" `
                "Bash(git add *)" "Bash(git commit *)" "Bash(git status*)" "Bash(git diff*)" "Bash(git log*)" | Out-Null
        } finally { Pop-Location }

        $report = Join-Path $Lab "agents\last_build.md"
        $commits = [int](git -C $Main rev-list --count "HEAD..$branch")
        if ($commits -gt 0) {
            Invoke-Board set $num review --add-file $report | Out-Null
            Write-Log "builder: idea #$num ready - run: .\agents\lab.ps1 preview"
        } else {
            Invoke-Board set $num proposed --add-file $report | Out-Null
            Remove-Lab
            git -C $Main branch -D $branch | Out-Null
            Write-Log "builder: idea #$num not built - see the question in agents\IDEAS.md"
        }
    }

    "preview" { Start-Process (Join-Path $Lab "site\index.html") }

    "accept" {
        $num = (Invoke-Board current | Out-String).Trim()
        if (-not $num) { Write-Host "nothing waiting for review"; return }
        Remove-Lab
        Invoke-Board set $num live | Out-Null
        git -C $Main add agents/IDEAS.md
        git -C $Main commit -m "Ideas board: #$num accepted" | Out-Null
        git -C $Main merge --no-ff "idea/$num" -m "Merge idea #$num"
        if ($LASTEXITCODE -ne 0) { throw "merge conflict - ask Claude to help resolve it" }
        git -C $Main branch -d "idea/$num" | Out-Null
        & $Py build_tables.py | Out-Null
        & $Py build_site_data.py
        Write-Log "accepted idea #$num - it is now on the site"
    }

    "reject" {
        $num = (Invoke-Board current | Out-String).Trim()
        if (-not $num) { Write-Host "nothing waiting for review"; return }
        Remove-Lab
        git -C $Main branch -D "idea/$num" | Out-Null
        if ($Note) { Invoke-Board set $num rejected --note $Note | Out-Null } else { Invoke-Board set $num rejected | Out-Null }
        Write-Log "rejected idea #$num"
    }

    default { Write-Host "unknown command: $Cmd (status, update, ideas, build, preview, accept, reject)" }
}
