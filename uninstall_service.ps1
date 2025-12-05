# Windows 서비스 제거 스크립트
# 이 스크립트는 관리자 권한으로 실행해야 합니다.

# 관리자 권한 확인
$isAdmin = ([Security.Principal.WindowsPrincipal] [Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)

if (-not $isAdmin) {
    Write-Host "오류: 이 스크립트는 관리자 권한으로 실행해야 합니다." -ForegroundColor Red
    Write-Host "PowerShell을 관리자 권한으로 다시 실행해주세요." -ForegroundColor Yellow
    pause
    exit 1
}

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "컴퓨터 사용 제어 서비스 제거" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

$serviceName = "ComputerControlService"

# NSSM 확인
$nssmPath = Get-Command nssm -ErrorAction SilentlyContinue

if (-not $nssmPath) {
    Write-Host "오류: NSSM이 설치되어 있지 않습니다." -ForegroundColor Red
    pause
    exit 1
}

# 서비스 확인
Write-Host "서비스 확인 중..." -ForegroundColor Yellow

$existingService = Get-Service -Name $serviceName -ErrorAction SilentlyContinue

if (-not $existingService) {
    Write-Host "서비스가 설치되어 있지 않습니다: $serviceName" -ForegroundColor Yellow
    pause
    exit 0
}

Write-Host "서비스 발견: $serviceName" -ForegroundColor Green
Write-Host ""

# 확인
Write-Host "정말로 서비스를 제거하시겠습니까? (Y/N)" -ForegroundColor Yellow
$confirm = Read-Host

if ($confirm -ne "Y" -and $confirm -ne "y") {
    Write-Host "제거를 취소합니다." -ForegroundColor Yellow
    pause
    exit 0
}

Write-Host ""

# 서비스 중지
Write-Host "서비스 중지 중..." -ForegroundColor Yellow

try {
    $status = nssm status $serviceName
    
    if ($status -match "SERVICE_RUNNING") {
        nssm stop $serviceName
        Start-Sleep -Seconds 3
        Write-Host "   ✓ 서비스 중지 완료" -ForegroundColor Green
    }
    else {
        Write-Host "   서비스가 실행 중이 아닙니다." -ForegroundColor Gray
    }
}
catch {
    Write-Host "   ! 서비스 중지 중 오류 발생 (계속 진행합니다)" -ForegroundColor Yellow
}

Write-Host ""

# 서비스 제거
Write-Host "서비스 제거 중..." -ForegroundColor Yellow

try {
    nssm remove $serviceName confirm
    Start-Sleep -Seconds 2
    Write-Host "   ✓ 서비스 제거 완료" -ForegroundColor Green
}
catch {
    Write-Host "오류: 서비스 제거 실패: $_" -ForegroundColor Red
    pause
    exit 1
}

Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "제거 완료!" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

pause
