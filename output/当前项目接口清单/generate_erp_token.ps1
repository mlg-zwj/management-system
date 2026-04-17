param(
    [string]$BaseUrl = 'http://192.168.3.52:80/dev-api',
    [string]$Username = 'admin',
    [string]$Password = 'admin123',
    [switch]$SkipVerify,
    [switch]$SkipClipboard
)

$ErrorActionPreference = 'Stop'

if (-not $PSBoundParameters.ContainsKey('BaseUrl') -and $env:ORDER_API_BASE_URL) {
    $BaseUrl = $env:ORDER_API_BASE_URL
}

if (-not $PSBoundParameters.ContainsKey('Username') -and $env:ORDER_API_USERNAME) {
    $Username = $env:ORDER_API_USERNAME
}

if (-not $PSBoundParameters.ContainsKey('Password') -and $env:ORDER_API_PASSWORD) {
    $Password = $env:ORDER_API_PASSWORD
}

$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$outputFile = Join-Path $scriptDir 'latest_erp_api_token.txt'
$headers = @{ Referer = "$BaseUrl/docs" }

function Get-JwtExpirationText {
    param(
        [Parameter(Mandatory = $true)]
        [string]$Token
    )

    try {
        $parts = $Token.Split('.')
        if ($parts.Length -lt 2) {
            return $null
        }

        $payload = $parts[1].Replace('-', '+').Replace('_', '/')
        switch ($payload.Length % 4) {
            2 { $payload += '==' }
            3 { $payload += '=' }
        }

        $json = [System.Text.Encoding]::UTF8.GetString([System.Convert]::FromBase64String($payload))
        $data = $json | ConvertFrom-Json
        if (-not $data.exp) {
            return $null
        }

        return [DateTimeOffset]::FromUnixTimeSeconds([int64]$data.exp).ToLocalTime().ToString('yyyy-MM-dd HH:mm:ss zzz')
    } catch {
        return $null
    }
}

try {
    Write-Host "[generate_token] Base URL : $BaseUrl"
    Write-Host "[generate_token] Username : $Username"
    Write-Host '[generate_token] Logging in...'

    $loginBody = @{
        username = $Username
        password = $Password
    }

    $loginResponse = Invoke-RestMethod `
        -Method Post `
        -Uri "$BaseUrl/login" `
        -Headers $headers `
        -Body $loginBody `
        -ContentType 'application/x-www-form-urlencoded'

    $token = $null
    if ($loginResponse.access_token) {
        $token = $loginResponse.access_token
    } elseif ($loginResponse.token) {
        $token = $loginResponse.token
    } elseif ($loginResponse.data -and $loginResponse.data.token) {
        $token = $loginResponse.data.token
    }

    if (-not $token) {
        throw 'Login succeeded but no token was returned.'
    }

    if (-not $SkipVerify) {
        Write-Host '[generate_token] Verifying token...'
        $verifyHeaders = @{ Authorization = "Bearer $token" }
        $null = Invoke-RestMethod `
            -Method Get `
            -Uri "$BaseUrl/production/workOrder/list?pageNum=1&pageSize=1" `
            -Headers $verifyHeaders
    }

    Set-Content -LiteralPath $outputFile -Value $token -Encoding ascii

    if (-not $SkipClipboard) {
        try {
            Set-Clipboard -Value $token
            Write-Host '[generate_token] Token copied to clipboard.'
        } catch {
            Write-Host "[generate_token] Clipboard copy skipped: $($_.Exception.Message)"
        }
    }

    $expiresAt = Get-JwtExpirationText -Token $token

    Write-Host "[generate_token] Token saved to: $outputFile"
    if ($expiresAt) {
        Write-Host "[generate_token] JWT expires at: $expiresAt"
    }

    Write-Host ''
    Write-Host $token
    exit 0
} catch {
    Write-Host "[generate_token] Error: $($_.Exception.Message)"
    exit 1
}
