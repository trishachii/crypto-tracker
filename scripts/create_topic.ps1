param (
    [string]$TopicName = "crypto-prices"
)

$ErrorActionPreference = "Stop"

if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
    $userDocker = "$env:LOCALAPPDATA\Programs\DockerDesktop\resources\bin"
    $progDocker = "$env:ProgramFiles\Docker\Docker\resources\bin"
    if (Test-Path "$userDocker\docker.exe") {
        $env:Path = "$userDocker;$env:Path"
    } elseif (Test-Path "$progDocker\docker.exe") {
        $env:Path = "$progDocker;$env:Path"
    }
}

$ContainerName = "kafka"
$Partitions = 3
$ReplicationFactor = 1

Write-Host "Waiting for Kafka broker in container '$ContainerName' to be ready..."
$maxRetries = 30
$retryCount = 0
$brokerReady = $false

while (-not $brokerReady -and $retryCount -lt $maxRetries) {
    $retryCount++
    try {
        $result = docker exec $ContainerName /opt/kafka/bin/kafka-topics.sh --bootstrap-server localhost:9092 --list 2>$null
        if ($LASTEXITCODE -eq 0) {
            $brokerReady = $true
            break
        }
    }
    catch {
        # continue waiting
    }
    Write-Host "Broker not ready yet (attempt $retryCount/$maxRetries). Retrying in 2s..."
    Start-Sleep -Seconds 2
}

if (-not $brokerReady) {
    Write-Error "Kafka broker was not ready after $maxRetries attempts."
    exit 1
}

Write-Host "Kafka broker is ready."
Write-Host "Creating topic '$TopicName' idempotently..."

docker exec $ContainerName /opt/kafka/bin/kafka-topics.sh `
    --bootstrap-server localhost:9092 `
    --create `
    --if-not-exists `
    --topic $TopicName `
    --partitions $Partitions `
    --replication-factor $ReplicationFactor

if ($LASTEXITCODE -ne 0) {
    Write-Error "Failed to create topic '$TopicName'."
    exit 1
}

Write-Host "Topic '$TopicName' is present and ready."
