# Windows 서비스 설정 가이드 (NSSM 사용)

이 가이드는 `main.py`를 Windows 서비스로 등록하여 컴퓨터 부팅 시 자동으로 실행되도록 설정하는 방법을 안내합니다.

## 1. NSSM 다운로드 및 설치

### 1.1 NSSM 다운로드
1. [NSSM 공식 웹사이트](https://nssm.cc/download)에서 최신 버전 다운로드
2. 또는 PowerShell에서 직접 다운로드:
```powershell
# PowerShell을 관리자 권한으로 실행
Invoke-WebRequest -Uri "https://nssm.cc/release/nssm-2.24.zip" -OutFile "$env:TEMP\nssm.zip"
Expand-Archive -Path "$env:TEMP\nssm.zip" -DestinationPath "$env:TEMP\nssm"
```

### 1.2 NSSM 설치
1. 다운로드한 zip 파일 압축 해제
2. 시스템에 맞는 버전 선택:
   - 64비트 Windows: `win64\nssm.exe`
   - 32비트 Windows: `win32\nssm.exe`
3. `nssm.exe`를 `C:\Windows\System32\` 폴더에 복사 (또는 PATH에 추가)

## 2. Python 가상환경 및 의존성 설치

서비스가 안정적으로 실행되도록 가상환경을 사용하는 것을 권장합니다.

```powershell
# 프로젝트 디렉토리로 이동
cd c:\prj\comman

# 가상환경 생성
python -m venv venv

# 가상환경 활성화
.\venv\Scripts\activate

# 의존성 설치
pip install -r requirements.txt
```

## 3. 서비스 등록

### 3.1 자동 설치 스크립트 사용 (권장)

**PowerShell을 관리자 권한으로 실행**한 후:

```powershell
cd c:\prj\comman
.\install_service.ps1
```

### 3.2 수동 설치

**명령 프롬프트(CMD)를 관리자 권한으로 실행**한 후:

```cmd
cd c:\prj\comman

REM 서비스 설치
nssm install ComputerControlService "c:\prj\comman\venv\Scripts\python.exe" "c:\prj\comman\main.py"

REM 서비스 설명 설정
nssm set ComputerControlService Description "컴퓨터 사용 시간 및 프로그램 제어 서비스"

REM 서비스 시작 디렉토리 설정
nssm set ComputerControlService AppDirectory "c:\prj\comman"

REM 서비스 자동 시작 설정
nssm set ComputerControlService Start SERVICE_AUTO_START

REM 서비스 실패 시 재시작 설정
nssm set ComputerControlService AppStdout "c:\prj\comman\logs\service_output.log"
nssm set ComputerControlService AppStderr "c:\prj\comman\logs\service_error.log"

REM 로그 파일 회전 설정 (10MB마다)
nssm set ComputerControlService AppRotateFiles 1
nssm set ComputerControlService AppRotateBytes 10485760
```

## 4. 서비스 관리

### 4.1 서비스 시작
```cmd
nssm start ComputerControlService
```
또는
```cmd
net start ComputerControlService
```

### 4.2 서비스 중지
```cmd
nssm stop ComputerControlService
```
또는
```cmd
net stop ComputerControlService
```

### 4.3 서비스 재시작
```cmd
nssm restart ComputerControlService
```

### 4.4 서비스 상태 확인
```cmd
nssm status ComputerControlService
```
또는 Windows 서비스 관리자에서 확인:
```cmd
services.msc
```

### 4.5 서비스 제거
```cmd
nssm stop ComputerControlService
nssm remove ComputerControlService confirm
```

## 5. 로그 확인

서비스 실행 로그는 다음 위치에 저장됩니다:
- 표준 출력: `c:\prj\comman\logs\service_output.log`
- 에러 로그: `c:\prj\comman\logs\service_error.log`

로그 파일을 실시간으로 확인:
```powershell
Get-Content c:\prj\comman\logs\service_output.log -Wait -Tail 50
```

## 6. 문제 해결

### 서비스가 시작되지 않는 경우

1. **관리자 권한 확인**
   - 서비스는 관리자 권한이 필요합니다
   - NSSM 설정에서 권한 확인

2. **Python 경로 확인**
   ```cmd
   nssm get ComputerControlService Application
   ```

3. **로그 파일 확인**
   - `service_error.log` 파일에서 오류 메시지 확인

4. **수동 실행 테스트**
   ```cmd
   cd c:\prj\comman
   venv\Scripts\python.exe main.py
   ```

5. **서비스 재설치**
   ```cmd
   nssm stop ComputerControlService
   nssm remove ComputerControlService confirm
   # 위의 설치 과정 다시 실행
   ```

### 서비스가 자동으로 재시작되는 경우

프로그램에 오류가 있을 수 있습니다. 로그 파일을 확인하세요.

```cmd
nssm set ComputerControlService AppExit Default Restart
nssm set ComputerControlService AppRestartDelay 60000
```

## 7. 고급 설정

### GUI와 함께 사용하기

서비스는 기본적으로 백그라운드에서 실행되며 GUI를 표시하지 않습니다. 
GUI가 필요한 경우:

1. **서비스와 별도로 GUI 실행**
   - `gui.py`를 시작 프로그램에 등록
   - 서비스는 백그라운드 모니터링만 담당

2. **데스크톱과 상호작용 허용** (권장하지 않음)
   ```cmd
   nssm set ComputerControlService Type SERVICE_INTERACTIVE_PROCESS
   ```

### 환경 변수 설정

```cmd
nssm set ComputerControlService AppEnvironmentExtra PYTHONUNBUFFERED=1
```

## 8. 보안 고려사항

> [!WARNING]
> 이 서비스는 관리자 권한으로 실행되며, 시스템 hosts 파일을 수정하고 프로세스를 종료할 수 있습니다.

- 설정 파일(`config.json`)의 권한을 적절히 설정하세요
- 로그 파일이 민감한 정보를 포함하지 않도록 주의하세요
- 정기적으로 서비스 상태를 모니터링하세요

## 9. 자동 업데이트

서비스를 업데이트하려면:

```cmd
# 1. 서비스 중지
nssm stop ComputerControlService

# 2. 코드 업데이트 (git pull 등)
cd c:\prj\comman
git pull

# 3. 의존성 업데이트 (필요시)
venv\Scripts\pip install -r requirements.txt

# 4. 서비스 재시작
nssm start ComputerControlService
```

## 참고 자료

- [NSSM 공식 문서](https://nssm.cc/)
- [NSSM 사용법](https://nssm.cc/usage)
- [Windows 서비스 관리](https://docs.microsoft.com/windows-server/administration/windows-commands/sc-create)
