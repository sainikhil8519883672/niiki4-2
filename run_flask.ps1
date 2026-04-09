# PowerShell script to run Flask app
$projectDir = "c:\Users\SaiNikhil Varagani\OneDrive\Desktop\HARSHITH DOCUMENTS\nikhil_project\nikhil_project\project"

Set-Location $projectDir
Write-Host "Current directory: $(Get-Location)" -ForegroundColor Green
Write-Host "======================================================" -ForegroundColor Cyan
Write-Host "Starting Flask app..." -ForegroundColor Green
Write-Host "Flask server will be available at: http://localhost:5000" -ForegroundColor Cyan
Write-Host "======================================================" -ForegroundColor Cyan
Write-Host ""

try {
    & python app.py
} catch {
    Write-Host "Error: $_" -ForegroundColor Red
}
