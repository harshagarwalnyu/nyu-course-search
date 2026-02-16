# NYU Course Navigator - Unified Startup Script for Windows
# This script replaces the 'make dev' functionality for Windows users.

Write-Host "Starting NYU Course Navigator Setup..." -ForegroundColor Cyan

# Check if Docker is running
docker info > $null 2>&1
if ($LASTEXITCODE -ne 0) {
    Write-Host "Error: Docker is not running or not accessible. Please start Docker Desktop and try again." -ForegroundColor Red
    exit 1
}

Write-Host "Docker is running." -ForegroundColor Green

# Start the stack
Write-Host "Building and starting services - please wait..." -ForegroundColor Yellow
docker-compose up --build -d

# Check results
if ($LASTEXITCODE -ne 0) {
    Write-Host "Error: Failed to start services. Check the logs above for errors." -ForegroundColor Red
    exit 1
}

Write-Host "NYU Course Navigator is running!" -ForegroundColor Green
Write-Host "Frontend: http://localhost:3005" -ForegroundColor Cyan
Write-Host "Backend API Docs: http://localhost:8005/docs" -ForegroundColor Cyan
Write-Host "Use 'docker-compose logs -f' to view logs or 'docker-compose down' to stop." -ForegroundColor Gray
