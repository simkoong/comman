"""
메인 컨트롤러
백그라운드 모니터링 서비스 및 시스템 트레이 아이콘
"""

import sys
import os
import ctypes
import threading
import time
from datetime import datetime

# 모듈 임포트
from config_manager import ConfigManager
from time_tracker import TimeTracker
from process_monitor import ProcessMonitor
from url_blocker import URLBlocker
from notifier import Notifier
from policy_manager import PolicyManager


class ComputerControlService:
    """컴퓨터 사용 제어 서비스"""
    
    def __init__(self):
        """서비스 초기화"""
        print("컴퓨터 사용 제어 프로그램 시작...")
        
        # 관리자 권한 확인
        if not self.is_admin():
            print("경고: 관리자 권한이 필요합니다.")
            print("프로그램을 관리자 권한으로 다시 실행해주세요.")
            self.request_admin()
            sys.exit(1)
        
        # 모듈 초기화
        self.config = ConfigManager()
        self.tracker = TimeTracker()
        self.monitor = ProcessMonitor()
        self.url_blocker = URLBlocker()
        self.notifier = Notifier()
        self.policy = PolicyManager(self.config, self.tracker, self.monitor, self.notifier)
        
        # 서비스 상태
        self.running = False
        self.monitor_thread = None
        
        # URL 차단 적용
        self._apply_url_blocks()
        
        print("초기화 완료!")
    
    def is_admin(self) -> bool:
        """관리자 권한 확인"""
        try:
            return ctypes.windll.shell32.IsUserAnAdmin()
        except:
            return False
    
    def request_admin(self):
        """관리자 권한 요청"""
        try:
            if sys.argv[0].endswith('.py'):
                # Python 스크립트 실행
                ctypes.windll.shell32.ShellExecuteW(
                    None, "runas", sys.executable, f'"{sys.argv[0]}"', None, 1
                )
            else:
                # 실행 파일
                ctypes.windll.shell32.ShellExecuteW(
                    None, "runas", sys.argv[0], None, None, 1
                )
        except Exception as e:
            print(f"관리자 권한 요청 실패: {e}")
    
    def _apply_url_blocks(self):



        
        """URL 차단 적용"""
        blocked_urls = self.config.get_blocked_urls()
        if blocked_urls:
            print(f"URL 차단 적용 중... ({len(blocked_urls)}개)")
            success = self.url_blocker.update_blocks(blocked_urls)
            if success:
                print("URL 차단 적용 완료")
            else:
                print("URL 차단 적용 실패")
    
    def _monitor_loop(self):
        """모니터링 루프 (백그라운드 스레드)"""
        print("모니터링 시작...")
        
        last_minute = datetime.now().minute
        
        while self.running:
            try:
                current_minute = datetime.now().minute
                
                # 1분마다 실행
                if current_minute != last_minute:
                    last_minute = current_minute
                    
                    # 사용시간 추적 업데이트
                    self.policy.update_usage_tracking()
                    
                    # 정책 적용
                    self.policy.apply_all_policies()
                    
                    # 상태 출력 (디버깅용)
                    self._print_status()
                
                # 5초마다 차단된 프로그램 확인
                self.policy.enforce_blocked_programs()
                
                time.sleep(5)
                
            except Exception as e:
                print(f"모니터링 오류: {e}")
                time.sleep(5)
    
    def _print_status(self):
        """현재 상태 출력"""
        summary = self.policy.get_status_summary()
        
        print(f"\n[{datetime.now().strftime('%H:%M:%S')}] 상태 업데이트")
        print(f"  요일: {summary['daily']['day']}")
        print(f"  사용시간: {summary['daily']['usage']}/{summary['daily']['limit']}분 (남은시간: {summary['daily']['remaining']}분)")
        
        if summary['programs']:
            print("  프로그램:")
            for program, status in summary['programs'].items():
                running_status = "실행중" if status['running'] else "중지"
                print(f"    - {program}: {status['usage']}/{status['limit']}분 [{running_status}]")
    
    def start(self):
        """서비스 시작"""
        if self.running:
            print("이미 실행 중입니다.")
            return
        
        self.running = True
        
        # 모니터링 스레드 시작
        self.monitor_thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self.monitor_thread.start()
        
        print("\n컴퓨터 사용 제어 프로그램이 실행 중입니다.")
        print("종료하려면 Ctrl+C를 누르세요.\n")
    
    def stop(self):
        """서비스 중지"""
        print("\n프로그램 종료 중...")
        self.running = False
        
        if self.monitor_thread:
            self.monitor_thread.join(timeout=5)
        
        print("프로그램 종료됨")
    
    def run(self):
        """서비스 실행 (메인 루프)"""
        self.start()
        
        try:
            # 메인 스레드는 대기
            while self.running:
                time.sleep(1)
        except KeyboardInterrupt:
            print("\n\n종료 신호 받음...")
        finally:
            self.stop()


def main():
    """메인 함수"""
    print("=" * 60)
    print("컴퓨터 사용 제어 프로그램 v1.0")
    print("=" * 60)
    print()
    
    # 서비스 생성 및 실행
    service = ComputerControlService()
    service.run()


if __name__ == "__main__":
    main()
