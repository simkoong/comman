# Windows 서비스 자동 설치 스크립트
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
Write-Host "컴퓨터 사용 제어 서비스 설치" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# 프로젝트 경로 설정
$projectPath = "c:\prj\comman"
$pythonExe = "$projectPath\venv\Scripts\python.exe"
$mainScript = "$projectPath\main.py"
$serviceName = "ComputerControlService"
$logDir = "$projectPath\logs"

# 경로 확인
Write-Host "1. 경로 확인 중..." -ForegroundColor Yellow

if (-not (Test-Path $projectPath)) {
    Write-Host "오류: 프로젝트 경로를 찾을 수 없습니다: $projectPath" -ForegroundColor Red
    pause
    exit 1
}

if (-not (Test-Path $pythonExe)) {
    Write-Host "오류: Python 가상환경을 찾을 수 없습니다: $pythonExe" -ForegroundColor Red
    Write-Host "먼저 가상환경을 생성하고 의존성을 설치해주세요:" -ForegroundColor Yellow
    Write-Host "  python -m venv venv" -ForegroundColor White
    Write-Host "  .\venv\Scripts\activate" -ForegroundColor White
    Write-Host "  pip install -r requirements.txt" -ForegroundColor White
    pause
    exit 1
}

if (-not (Test-Path $mainScript)) {
    Write-Host "오류: main.py 파일을 찾을 수 없습니다: $mainScript" -ForegroundColor Red
    pause
    exit 1
}

Write-Host "   ✓ 모든 경로 확인 완료" -ForegroundColor Green
Write-Host ""

# NSSM 확인
Write-Host "2. NSSM 확인 중..." -ForegroundColor Yellow

$nssmPath = Get-Command nssm -ErrorAction SilentlyContinue

if (-not $nssmPath) {
    Write-Host "오류: NSSM이 설치되어 있지 않습니다." -ForegroundColor Red
    Write-Host ""
    Write-Host "NSSM을 다운로드하시겠습니까? (Y/N)" -ForegroundColor Yellow
    $download = Read-Host
    
    if ($download -eq "Y" -or $download -eq "y") {
        Write-Host "NSSM 다운로드 중..." -ForegroundColor Yellow
        
        $nssmZip = "$env:TEMP\nssm.zip"
        $nssmExtract = "$env:TEMP\nssm"
        
        try {
            Invoke-WebRequest -Uri "https://nssm.cc/release/nssm-2.24.zip" -OutFile $nssmZip
            Expand-Archive -Path $nssmZip -DestinationPath $nssmExtract -Force
            
            # 64비트 시스템 확인
            if ([Environment]::Is64BitOperatingSystem) {
                $nssmExe = "$nssmExtract\nssm-2.24\win64\nssm.exe"
            } else {
                $nssmExe = "$nssmExtract\nssm-2.24\win32\nssm.exe"
            }
            
            # System32로 복사
            Copy-Item $nssmExe -Destination "C:\Windows\System32\nssm.exe" -Force
            
            Write-Host "   ✓ NSSM 설치 완료" -ForegroundColor Green
            
            # 정리
            Remove-Item $nssmZip -Force
            Remove-Item $nssmExtract -Recurse -Force
        }
        catch {
            Write-Host "오류: NSSM 다운로드 실패: $_" -ForegroundColor Red
            Write-Host "수동으로 https://nssm.cc/download 에서 다운로드해주세요." -ForegroundColor Yellow
            pause
            exit 1
        }
    }
    else {
        Write-Host "NSSM을 수동으로 설치한 후 다시 실행해주세요." -ForegroundColor Yellow
        Write-Host "다운로드: https://nssm.cc/download" -ForegroundColor White
        pause
        exit 1
    }
}
else {
    Write-Host "   ✓ NSSM 확인 완료: $($nssmPath.Source)" -ForegroundColor Green
}

Write-Host ""

# 로그 디렉토리 생성
Write-Host "3. 로그 디렉토리 생성 중..." -ForegroundColor Yellow

if (-not (Test-Path $logDir)) {
    New-Item -ItemType Directory -Path $logDir -Force | Out-Null
    Write-Host "   ✓ 로그 디렉토리 생성 완료: $logDir" -ForegroundColor Green
}
else {
    Write-Host "   ✓ 로그 디렉토리 존재함: $logDir" -ForegroundColor Green
}

Write-Host ""

# 기존 서비스 확인
Write-Host "4. 기존 서비스 확인 중..." -ForegroundColor Yellow

$existingService = Get-Service -Name $serviceName -ErrorAction SilentlyContinue

if ($existingService) {
    Write-Host "   ! 기존 서비스가 발견되었습니다." -ForegroundColor Yellow
    Write-Host "   기존 서비스를 제거하고 다시 설치하시겠습니까? (Y/N)" -ForegroundColor Yellow
    $remove = Read-Host
    
    if ($remove -eq "Y" -or $remove -eq "y") {
        Write-Host "   기존 서비스 중지 중..." -ForegroundColor Yellow
        nssm stop $serviceName | Out-Null
        Start-Sleep -Seconds 2
        
        Write-Host "   기존 서비스 제거 중..." -ForegroundColor Yellow
        nssm remove $serviceName confirm | Out-Null
        Start-Sleep -Seconds 2
        
        Write-Host "   ✓ 기존 서비스 제거 완료" -ForegroundColor Green
    }
    else {
        Write-Host "설치를 취소합니다." -ForegroundColor Yellow
        pause
        exit 0
    }
}
else {
    Write-Host "   ✓ 기존 서비스 없음" -ForegroundColor Green
}

Write-Host ""

# 서비스 설치
Write-Host "5. 서비스 설치 중..." -ForegroundColor Yellow

try {
    # 서비스 생성
    nssm install $serviceName $pythonExe $mainScript
    
    # 서비스 설명
    nssm set $serviceName Description "컴퓨터 사용 시간 및 프로그램 제어 서비스"
    
    # 작업 디렉토리
    nssm set $serviceName AppDirectory $projectPath
    
    # 자동 시작
    nssm set $serviceName Start SERVICE_AUTO_START
    
    # 로그 설정
    nssm set $serviceName AppStdout "$logDir\service_output.log"
    nssm set $serviceName AppStderr "$logDir\service_error.log"
    
    # 로그 회전 (10MB)
    nssm set $serviceName AppRotateFiles 1
    nssm set $serviceName AppRotateOnline 1
    nssm set $serviceName AppRotateBytes 10485760
    
    # 환경 변수
    nssm set $serviceName AppEnvironmentExtra "PYTHONUNBUFFERED=1"
    
    # 실패 시 재시작 설정
    nssm set $serviceName AppExit Default Restart
    nssm set $serviceName AppRestartDelay 60000
    
    Write-Host "   ✓ 서비스 설치 완료" -ForegroundColor Green
}
catch {
    Write-Host "오류: 서비스 설치 실패: $_" -ForegroundColor Red
    pause
    exit 1
}

Write-Host ""

# 서비스 시작
Write-Host "6. 서비스 시작 중..." -ForegroundColor Yellow
Write-Host "   서비스를 지금 시작하시겠습니까? (Y/N)" -ForegroundColor Yellow
$start = Read-Host

if ($start -eq "Y" -or $start -eq "y") {
    try {
        nssm start $serviceName
        Start-Sleep -Seconds 3
        
        $status = nssm status $serviceName
        
        if ($status -match "SERVICE_RUNNING") {
            Write-Host "   ✓ 서비스 시작 완료" -ForegroundColor Green
        }
        else {
            Write-Host "   ! 서비스 상태: $status" -ForegroundColor Yellow
            Write-Host "   로그 파일을 확인해주세요: $logDir" -ForegroundColor Yellow
        }
    }
    catch {
        Write-Host "오류: 서비스 시작 실패: $_" -ForegroundColor Red
        Write-Host "로그 파일을 확인해주세요: $logDir" -ForegroundColor Yellow
    }
}
else {
    Write-Host "   서비스가 설치되었지만 시작되지 않았습니다." -ForegroundColor Yellow
    Write-Host "   나중에 시작하려면: nssm start $serviceName" -ForegroundColor White
}

Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "설치 완료!" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "서비스 관리 명령어:" -ForegroundColor White
Write-Host "  시작:    nssm start $serviceName" -ForegroundColor Gray
Write-Host "  중지:    nssm stop $serviceName" -ForegroundColor Gray
Write-Host "  재시작:  nssm restart $serviceName" -ForegroundColor Gray
Write-Host "  상태:    nssm status $serviceName" -ForegroundColor Gray
Write-Host "  제거:    nssm remove $serviceName confirm" -ForegroundColor Gray
Write-Host ""
Write-Host "로그 위치: $logDir" -ForegroundColor White
Write-Host ""

pause
