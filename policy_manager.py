"""
정책 관리 모듈
사용시간 제한 정책 적용 및 관리
"""

import os
import subprocess
from datetime import datetime
from typing import Dict, Optional
from config_manager import ConfigManager
from time_tracker import TimeTracker
from process_monitor import ProcessMonitor
from notifier import Notifier


class PolicyManager:
    """정책 관리 클래스"""
    
    def __init__(self, config: ConfigManager, tracker: TimeTracker, 
                 monitor: ProcessMonitor, notifier: Notifier):
        """
        PolicyManager 초기화
        
        Args:
            config: 설정 관리자
            tracker: 시간 추적기
            monitor: 프로세스 모니터
            notifier: 알림 시스템
        """
        self.config = config
        self.tracker = tracker
        self.monitor = monitor
        self.notifier = notifier
        
        # 알림 상태 추적
        self.daily_warnings_shown = set()  # (day, warning_time)
        self.program_warnings_shown = {}   # program -> set(warning_time)
    
    def get_current_day(self) -> str:
        """현재 요일 반환 (영문)"""
        days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
        return days[datetime.now().weekday()]
    
    def check_daily_limit(self) -> Dict:
        """
        요일별 사용시간 제한 확인
        
        Returns:
            상태 정보 딕셔너리
        """
        current_day = self.get_current_day()
        limit = self.config.get_daily_limit(current_day)
        usage = self.tracker.get_daily_usage()
        remaining = self.tracker.get_remaining_time(limit, usage)
        
        result = {
            'day': current_day,
            'limit': limit,
            'usage': usage,
            'remaining': remaining,
            'exceeded': remaining == 0,
            'action_needed': False
        }
        
        # 알림 확인
        if self.config.is_notification_enabled():
            warning_times = self.config.get_warning_times()
            
            for warning_time in warning_times:
                if remaining == warning_time:
                    # 중복 알림 방지
                    if self.tracker.should_notify('daily', current_day, warning_time):
                        self.notifier.show_daily_limit_warning(warning_time, current_day)
                        self.tracker.record_notification('daily', current_day, warning_time)
        
        # 시간 초과 시 조치
        if result['exceeded']:
            action = self.config.get_daily_limit_action()
            result['action'] = action
            result['action_needed'] = True
        
        return result
    
    def check_program_limit(self, program_name: str) -> Dict:
        """
        프로그램별 사용시간 제한 확인
        
        Args:
            program_name: 프로그램명
        
        Returns:
            상태 정보 딕셔너리
        """
        limit = self.config.get_program_limit(program_name)
        
        if limit is None:
            return {
                'program': program_name,
                'has_limit': False,
                'action_needed': False
            }
        
        usage = self.tracker.get_program_usage(program_name)
        remaining = self.tracker.get_remaining_time(limit, usage)
        
        result = {
            'program': program_name,
            'has_limit': True,
            'limit': limit,
            'usage': usage,
            'remaining': remaining,
            'exceeded': remaining == 0,
            'action_needed': False
        }
        
        # 알림 확인
        if self.config.is_notification_enabled():
            warning_times = self.config.get_warning_times()
            
            for warning_time in warning_times:
                if remaining == warning_time:
                    # 중복 알림 방지
                    if self.tracker.should_notify('program', program_name, warning_time):
                        self.notifier.show_program_limit_warning(warning_time, program_name)
                        self.tracker.record_notification('program', program_name, warning_time)
        
        # 시간 초과 시 조치
        if result['exceeded']:
            result['action'] = 'terminate'
            result['action_needed'] = True
        
        return result
    
    def check_blocked_program(self, program_name: str) -> bool:
        """
        프로그램이 차단되었는지 확인
        
        Args:
            program_name: 프로그램명
        
        Returns:
            차단되었으면 True
        """
        return self.config.is_program_blocked(program_name)
    
    def enforce_daily_limit(self):
        """요일별 사용시간 제한 강제 적용"""
        status = self.check_daily_limit()
        
        if status['action_needed']:
            action = status['action']
            current_day = status['day']
            
            self.notifier.show_time_exceeded('daily', current_day)
            
            if action == 'logoff':
                self._logoff_system()
            elif action == 'shutdown':
                self._shutdown_system()
            # 'warn'인 경우 알림만 표시
    
    def enforce_program_limit(self, program_name: str):
        """
        프로그램별 사용시간 제한 강제 적용
        
        Args:
            program_name: 프로그램명
        """
        status = self.check_program_limit(program_name)
        
        if status['action_needed']:
            self.notifier.show_time_exceeded('program', program_name)
            # 프로그램 종료
            terminated = self.monitor.terminate_process_by_name(program_name, force=True)
            if terminated > 0:
                print(f"{program_name} 종료됨 (사용시간 초과)")
    
    def enforce_blocked_programs(self):
        """차단된 프로그램 강제 종료"""
        blocked_programs = self.config.config.get('blocked_programs', [])
        
        for program in blocked_programs:
            if self.monitor.is_process_running(program):
                self.notifier.show_blocked_program(program)
                self.monitor.terminate_process_by_name(program, force=True)
                print(f"{program} 차단됨 (실행 금지)")
    
    def update_usage_tracking(self):
        """사용시간 추적 업데이트 (1분마다 호출)"""
        # 일일 사용시간 증가
        self.tracker.increment_daily_usage(1)
        
        # 모니터링 대상 프로그램 목록
        monitored_programs = list(self.config.config['program_limits'].keys())
        
        # 프로세스 목록 업데이트
        self.monitor.update_monitored_processes(monitored_programs)
        
        # 실행 중인 프로그램의 사용시간 증가
        active_programs = self.monitor.get_active_programs()
        
        for program in monitored_programs:
            if program in active_programs:
                self.tracker.increment_program_usage(program, 1)
    
    def apply_all_policies(self):
        """모든 정책 적용 (주기적으로 호출)"""
        # 1. 차단된 프로그램 확인 및 종료
        self.enforce_blocked_programs()
        
        # 2. 프로그램별 제한 확인
        monitored_programs = list(self.config.config['program_limits'].keys())
        for program in monitored_programs:
            if self.monitor.is_process_running(program):
                self.enforce_program_limit(program)
        
        # 3. 요일별 제한 확인
        self.enforce_daily_limit()
    
    def _logoff_system(self):
        """시스템 로그오프"""
        try:
            print("시스템 로그오프 실행...")
            subprocess.run(['shutdown', '/l'], check=True)
        except Exception as e:
            print(f"로그오프 실패: {e}")
    
    def _shutdown_system(self, delay_seconds: int = 60):
        """
        시스템 종료
        
        Args:
            delay_seconds: 종료 지연 시간 (초)
        """
        try:
            print(f"시스템 종료 실행 ({delay_seconds}초 후)...")
            subprocess.run(['shutdown', '/s', '/t', str(delay_seconds)], check=True)
        except Exception as e:
            print(f"종료 실패: {e}")
    
    def cancel_shutdown(self):
        """예약된 시스템 종료 취소"""
        try:
            subprocess.run(['shutdown', '/a'], check=True)
            print("시스템 종료 취소됨")
        except Exception as e:
            print(f"종료 취소 실패: {e}")
    
    def get_status_summary(self) -> Dict:
        """현재 상태 요약 정보 반환"""
        current_day = self.get_current_day()
        daily_limit = self.config.get_daily_limit(current_day)
        daily_usage = self.tracker.get_daily_usage()
        
        program_status = {}
        for program, limit in self.config.config['program_limits'].items():
            usage = self.tracker.get_program_usage(program)
            program_status[program] = {
                'limit': limit,
                'usage': usage,
                'remaining': max(0, limit - usage),
                'running': self.monitor.is_process_running(program)
            }
        
        return {
            'daily': {
                'day': current_day,
                'limit': daily_limit,
                'usage': daily_usage,
                'remaining': max(0, daily_limit - daily_usage)
            },
            'programs': program_status,
            'blocked_programs': self.config.config.get('blocked_programs', []),
            'blocked_urls': self.config.get_blocked_urls()
        }


if __name__ == "__main__":
    # 테스트 코드
    config = ConfigManager()
    tracker = TimeTracker()
    monitor = ProcessMonitor()
    notifier = Notifier()
    
    policy = PolicyManager(config, tracker, monitor, notifier)
    
    # 상태 요약 출력
    import json
    summary = policy.get_status_summary()
    print("현재 상태:")
    print(json.dumps(summary, indent=2, ensure_ascii=False))
