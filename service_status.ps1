# 서비스 상태 확인 및 로그 보기 스크립트

$serviceName = "ComputerControlService"
$logDir = "c:\prj\comman\logs"

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "컴퓨터 사용 제어 서비스 상태" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# NSSM 확인
$nssmPath = Get-Command nssm -ErrorAction SilentlyContinue

if (-not $nssmPath) {
    Write-Host "오류: NSSM이 설치되어 있지 않습니다." -ForegroundColor Red
    pause
    exit 1
}

# 서비스 상태 확인
Write-Host "서비스 상태:" -ForegroundColor Yellow

try {
    $status = nssm status $serviceName
    
    if ($status -match "SERVICE_RUNNING") {
        Write-Host "   ✓ 실행 중" -ForegroundColor Green
    }
    elseif ($status -match "SERVICE_STOPPED") {
        Write-Host "   ○ 중지됨" -ForegroundColor Gray
    }
    else {
        Write-Host "   ! $status" -ForegroundColor Yellow
    }
}
catch {
    Write-Host "   ✗ 서비스가 설치되어 있지 않습니다." -ForegroundColor Red
    pause
    exit 1
}

Write-Host ""

# 서비스 정보
Write-Host "서비스 정보:" -ForegroundColor Yellow

$appPath = nssm get $serviceName Application
$appDir = nssm get $serviceName AppDirectory
$startType = nssm get $serviceName Start

Write-Host "   실행 파일: $appPath" -ForegroundColor Gray
Write-Host "   작업 디렉토리: $appDir" -ForegroundColor Gray
Write-Host "   시작 유형: $startType" -ForegroundColor Gray

Write-Host ""

# 로그 파일 확인
Write-Host "로그 파일:" -ForegroundColor Yellow

$outputLog = "$logDir\service_output.log"
$errorLog = "$logDir\service_error.log"

if (Test-Path $outputLog) {
    $outputSize = (Get-Item $outputLog).Length / 1KB
    Write-Host "   출력 로그: $outputLog ($([math]::Round($outputSize, 2)) KB)" -ForegroundColor Gray
}
else {
    Write-Host "   출력 로그: 없음" -ForegroundColor Gray
}

if (Test-Path $errorLog) {
    $errorSize = (Get-Item $errorLog).Length / 1KB
    Write-Host "   에러 로그: $errorLog ($([math]::Round($errorSize, 2)) KB)" -ForegroundColor Gray
}
else {
    Write-Host "   에러 로그: 없음" -ForegroundColor Gray
}

Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# 메뉴
Write-Host "작업 선택:" -ForegroundColor White
Write-Host "  1. 최근 출력 로그 보기 (마지막 50줄)" -ForegroundColor Gray
Write-Host "  2. 최근 에러 로그 보기 (마지막 50줄)" -ForegroundColor Gray
Write-Host "  3. 실시간 로그 보기" -ForegroundColor Gray
Write-Host "  4. 서비스 시작" -ForegroundColor Gray
Write-Host "  5. 서비스 중지" -ForegroundColor Gray
Write-Host "  6. 서비스 재시작" -ForegroundColor Gray
Write-Host "  0. 종료" -ForegroundColor Gray
Write-Host ""

$choice = Read-Host "선택"

switch ($choice) {
    "1" {
        if (Test-Path $outputLog) {
            Write-Host ""
            Write-Host "=== 최근 출력 로그 ===" -ForegroundColor Cyan
            Get-Content $outputLog -Tail 50
        }
        else {
            Write-Host "출력 로그 파일이 없습니다." -ForegroundColor Yellow
        }
    }
    "2" {
        if (Test-Path $errorLog) {
            Write-Host ""
            Write-Host "=== 최근 에러 로그 ===" -ForegroundColor Cyan
            Get-Content $errorLog -Tail 50
        }
        else {
            Write-Host "에러 로그 파일이 없습니다." -ForegroundColor Yellow
        }
    }
    "3" {
        if (Test-Path $outputLog) {
            Write-Host ""
            Write-Host "=== 실시간 로그 (Ctrl+C로 종료) ===" -ForegroundColor Cyan
            Get-Content $outputLog -Wait -Tail 20
        }
        else {
            Write-Host "출력 로그 파일이 없습니다." -ForegroundColor Yellow
        }
    }
    "4" {
        Write-Host "서비스 시작 중..." -ForegroundColor Yellow
        nssm start $serviceName
        Start-Sleep -Seconds 2
        $newStatus = nssm status $serviceName
        Write-Host "현재 상태: $newStatus" -ForegroundColor Green
    }
    "5" {
        Write-Host "서비스 중지 중..." -ForegroundColor Yellow
        nssm stop $serviceName
        Start-Sleep -Seconds 2
        $newStatus = nssm status $serviceName
        Write-Host "현재 상태: $newStatus" -ForegroundColor Green
    }
    "6" {
        Write-Host "서비스 재시작 중..." -ForegroundColor Yellow
        nssm restart $serviceName
        Start-Sleep -Seconds 2
        $newStatus = nssm status $serviceName
        Write-Host "현재 상태: $newStatus" -ForegroundColor Green
    }
    "0" {
        exit 0
    }
    default {
        Write-Host "잘못된 선택입니다." -ForegroundColor Red
    }
}

Write-Host ""
pause
