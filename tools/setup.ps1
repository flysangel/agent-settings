# Install or update agent-settings into ~/.claude and, when agy is on PATH, into ~/.gemini/config.
# When Orca has a bot named "Project Supervisor", its rules and skills are installed too.
#
#   irm https://raw.githubusercontent.com/flysangel/agent-settings/main/tools/setup.ps1 | iex
#   & ([scriptblock]::Create((irm https://raw.githubusercontent.com/flysangel/agent-settings/main/tools/setup.ps1))) --replace
#   & ([scriptblock]::Create((irm https://raw.githubusercontent.com/flysangel/agent-settings/main/tools/setup.ps1))) remove
#
# Exit codes: those of tools/deploy.py, plus 3 when a required command is missing.

# The public repository this script installs from.
$DefaultRepoUrl = 'https://github.com/flysangel/agent-settings.git'

function Invoke-AgentSettingsSetup {
    param([string[]]$DeployArgs)

    $repoUrl = if ($env:AGENT_SETTINGS_REPO) { $env:AGENT_SETTINGS_REPO } else { $DefaultRepoUrl }
    $cloneDir = Join-Path $env:USERPROFILE '.agent-settings'
    # The name used before the project was renamed.
    $oldCloneDir = Join-Path $env:USERPROFILE '.claude-settings'
    $record = Join-Path $env:USERPROFILE '.claude/.agent-settings'
    $oldRecord = Join-Path $env:USERPROFILE '.claude/.claude-settings'

    $missing = @('git', 'uv') | Where-Object { -not (Get-Command $_ -ErrorAction SilentlyContinue) }
    if ($missing) {
        foreach ($cmd in $missing) { Write-Host ('{0,-9} {1}' -f 'missing', $cmd) }
        Write-Host 'Install the missing commands and run this again. Nothing was written.'
        return 3
    }

    $hasOldClone = Test-Path (Join-Path $oldCloneDir '.git')
    $conflicts = @()
    if ($hasOldClone -and (Test-Path $cloneDir)) {
        $conflicts += '~/.claude-settings and ~/.agent-settings both exist'
    }
    if ((Test-Path $oldRecord -PathType Container) -and (Test-Path $record)) {
        $conflicts += '~/.claude/.claude-settings and ~/.claude/.agent-settings both exist'
    }
    if ($conflicts.Count -gt 0) {
        foreach ($conflict in $conflicts) { Write-Host ('{0,-9} {1}' -f 'conflict', $conflict) }
        Write-Host 'Nothing was written. Keep only one of each pair, then run this again.'
        return 2
    }

    # deploy.py renames the old clone once it knows there are no conflicts.
    if ($hasOldClone) { $cloneDir = $oldCloneDir }

    if (-not $repoUrl) {
        [Console]::Error.WriteLine('error: the repository URL is not configured in setup.ps1')
        return 1
    }

    if (Test-Path (Join-Path $cloneDir '.git')) {
        & git -C $cloneDir pull --ff-only --quiet | Out-Host
        if ($LASTEXITCODE -ne 0) {
            [Console]::Error.WriteLine("error: could not update $cloneDir")
            return 1
        }
    }
    elseif (Test-Path $cloneDir) {
        [Console]::Error.WriteLine("error: $cloneDir exists and is not a clone made by this tool")
        return 1
    }
    else {
        & git clone --quiet $repoUrl $cloneDir | Out-Host
        if ($LASTEXITCODE -ne 0) {
            [Console]::Error.WriteLine("error: could not clone $repoUrl")
            return 1
        }
    }

    & uv run --quiet (Join-Path $cloneDir 'tools/deploy.py') @DeployArgs | Out-Host
    return $LASTEXITCODE
}

$code = Invoke-AgentSettingsSetup -DeployArgs $args
$global:LASTEXITCODE = $code
# Only end the process when run as a file; under `irm | iex` that would close the user's shell.
if ($MyInvocation.MyCommand.Path) { exit $code }
