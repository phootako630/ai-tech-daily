param(
    [Parameter(Mandatory = $true)]
    [ValidateSet("morning", "market-close")]
    [string]$Edition,

    [string]$ProjectRoot = "",
    [string]$Python = "python"
)

$ErrorActionPreference = "Stop"

if (-not $ProjectRoot) {
    $scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
    $ProjectRoot = (Resolve-Path (Join-Path $scriptDir "..")).Path
}

$logsDir = Join-Path $ProjectRoot "logs"
New-Item -ItemType Directory -Force -Path $logsDir | Out-Null

$timestamp = Get-Date -Format "yyyy-MM-dd-HHmmss"
$logPath = Join-Path $logsDir "$timestamp-$Edition.log"

function Write-Log {
    param([string]$Message)
    $line = "$(Get-Date -Format "yyyy-MM-dd HH:mm:ss") $Message"
    Write-Output $line
    Add-Content -Path $logPath -Value $line -Encoding UTF8
}

function Quote-Argument {
    param([string]$Value)
    if ($Value -match '\s') {
        return '"' + ($Value -replace '"', '\"') + '"'
    }
    return $Value
}

function Invoke-LoggedCommand {
    param(
        [string]$FilePath,
        [string[]]$Arguments
    )

    $processInfo = New-Object System.Diagnostics.ProcessStartInfo
    $processInfo.FileName = $FilePath
    $processInfo.Arguments = ($Arguments | ForEach-Object { Quote-Argument $_ }) -join " "
    $processInfo.WorkingDirectory = $ProjectRoot
    $processInfo.UseShellExecute = $false
    $processInfo.RedirectStandardOutput = $true
    $processInfo.RedirectStandardError = $true
    $processInfo.CreateNoWindow = $true

    $process = New-Object System.Diagnostics.Process
    $process.StartInfo = $processInfo
    [void]$process.Start()
    $stdout = $process.StandardOutput.ReadToEnd()
    $stderr = $process.StandardError.ReadToEnd()
    $process.WaitForExit()

    if ($stdout) {
        $stdout.TrimEnd() -split "`r?`n" | ForEach-Object {
            Write-Output $_
            Add-Content -Path $logPath -Value $_ -Encoding UTF8
        }
    }

    if ($stderr) {
        $stderr.TrimEnd() -split "`r?`n" | ForEach-Object {
            Write-Output $_
            Add-Content -Path $logPath -Value $_ -Encoding UTF8
        }
    }

    if ($process.ExitCode -ne 0) {
        throw "$FilePath failed with exit code $($process.ExitCode)"
    }
}

Write-Log "Starting AI-Tech Daily report: $Edition"
Write-Log "Project root: $ProjectRoot"

Push-Location $ProjectRoot
try {
    Write-Log "Installing dependencies from requirements.txt"
    Invoke-LoggedCommand -FilePath $Python -Arguments @("-m", "pip", "install", "-r", "requirements.txt")

    Write-Log "Generating report"
    Invoke-LoggedCommand -FilePath $Python -Arguments @("-m", "src.main", $Edition)

    Write-Log "Finished AI-Tech Daily report: $Edition"
}
finally {
    Pop-Location
}
