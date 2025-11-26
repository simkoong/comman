"""
프로세스 모니터링 모듈
실행 중인 프로세스 감지 및 제어
"""

import psutil
import os
import subprocess
from typing import List, Dict, Optional, Set
from datetime import datetime


class ProcessMonitor:
    """프로세스 모니터링 클래스"""
    
    def __init__(self):
        """ProcessMonitor 초기화"""
        self.monitored_processes: Dict[int, Dict] = {}  # PID -> 프로세스 정보
        self.last_check_time = datetime.now()
    
    def get_running_processes(self) -> List[Dict]:
        """
        현재 실행 중인 모든 프로세스 조회
        
        Returns:
            프로세스 정보 리스트 (pid, name, exe, create_time)
        """
        processes = []
        
        for proc in psutil.process_iter(['pid', 'name', 'exe', 'create_time']):
            try:
                pinfo = proc.info
                if pinfo['name'] and pinfo['name'].endswith('.exe'):
                    processes.append({
                        'pid': pinfo['pid'],
                        'name': pinfo['name'],
                        'exe': pinfo['exe'],
                        'create_time': pinfo['create_time']
                    })
            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                pass
        
        return processes
    
    def get_process_by_name(self, process_name: str) -> List[Dict]:
        """
        특정 이름의 프로세스 조회
        
        Args:
            process_name: 프로세스명 (예: chrome.exe)
        
        Returns:
            해당 프로세스 정보 리스트
        """
        matching_processes = []
        
        for proc in psutil.process_iter(['pid', 'name', 'exe', 'create_time']):
            try:
                if proc.info['name'] and proc.info['name'].lower() == process_name.lower():
                    matching_processes.append({
                        'pid': proc.info['pid'],
                        'name': proc.info['name'],
                        'exe': proc.info['exe'],
                        'create_time': proc.info['create_time']
                    })
            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                pass
        
        return matching_processes
    
    def is_process_running(self, process_name: str) -> bool:
        """
        특정 프로세스가 실행 중인지 확인
        
        Args:
            process_name: 프로세스명
        
        Returns:
            실행 중이면 True
        """
        return len(self.get_process_by_name(process_name)) > 0
    
    def terminate_process(self, pid: int, force: bool = False) -> bool:
        """
        프로세스 종료
        
        Args:
            pid: 프로세스 ID
            force: 강제 종료 여부
        
        Returns:
            성공하면 True
        """
        try:
            proc = psutil.Process(pid)
            
            if force:
                proc.kill()  # 강제 종료
            else:
                proc.terminate()  # 정상 종료 요청
            
            # 종료 대기 (최대 5초)
            proc.wait(timeout=5)
            return True
            
        except psutil.NoSuchProcess:
            return True  # 이미 종료됨
        except psutil.AccessDenied:
            print(f"프로세스 {pid} 종료 권한 없음 (관리자 권한 필요)")
            return False
        except psutil.TimeoutExpired:
            # 정상 종료 실패 시 강제 종료 시도
            if not force:
                return self.terminate_process(pid, force=True)
            return False
        except Exception as e:
            print(f"프로세스 종료 실패: {e}")
            return False
    
    def terminate_process_by_name(self, process_name: str, force: bool = False) -> int:
        """
        특정 이름의 모든 프로세스 종료
        
        Args:
            process_name: 프로세스명
            force: 강제 종료 여부
        
        Returns:
            종료된 프로세스 수
        """
        processes = self.get_process_by_name(process_name)
        terminated_count = 0
        
        for proc in processes:
            if self.terminate_process(proc['pid'], force):
                terminated_count += 1
        
        return terminated_count
    
    def get_monitored_programs(self, program_list: List[str]) -> Dict[str, List[Dict]]:
        """
        모니터링 대상 프로그램들의 실행 상태 조회
        
        Args:
            program_list: 모니터링할 프로그램명 리스트
        
        Returns:
            프로그램명 -> 프로세스 정보 리스트
        """
        result = {}
        
        for program in program_list:
            processes = self.get_process_by_name(program)
            if processes:
                result[program] = processes
        
        return result
    
    def block_program_execution(self, process_name: str) -> bool:
        """
        프로그램 실행 차단 (실행 시 즉시 종료)
        
        Args:
            process_name: 차단할 프로그램명
        
        Returns:
            차단 성공 여부
        """
        # 현재 실행 중인 프로세스 종료
        terminated = self.terminate_process_by_name(process_name, force=True)
        return terminated > 0
    
    def get_process_cpu_usage(self, pid: int) -> Optional[float]:
        """
        프로세스의 CPU 사용률 조회
        
        Args:
            pid: 프로세스 ID
        
        Returns:
            CPU 사용률 (퍼센트)
        """
        try:
            proc = psutil.Process(pid)
            return proc.cpu_percent(interval=0.1)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            return None
    
    def get_process_memory_usage(self, pid: int) -> Optional[int]:
        """
        프로세스의 메모리 사용량 조회
        
        Args:
            pid: 프로세스 ID
        
        Returns:
            메모리 사용량 (MB)
        """
        try:
            proc = psutil.Process(pid)
            mem_info = proc.memory_info()
            return mem_info.rss // (1024 * 1024)  # 바이트를 MB로 변환
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            return None
    
    def update_monitored_processes(self, program_list: List[str]):
        """
        모니터링 중인 프로세스 목록 업데이트
        
        Args:
            program_list: 모니터링할 프로그램명 리스트
        """
        current_processes = self.get_monitored_programs(program_list)
        
        # 새로운 프로세스 추가
        for program, processes in current_processes.items():
            for proc in processes:
                if proc['pid'] not in self.monitored_processes:
                    self.monitored_processes[proc['pid']] = {
                        'name': proc['name'],
                        'start_time': datetime.now(),
                        'create_time': proc['create_time']
                    }
        
        # 종료된 프로세스 제거
        terminated_pids = []
        for pid in self.monitored_processes.keys():
            if not psutil.pid_exists(pid):
                terminated_pids.append(pid)
        
        for pid in terminated_pids:
            del self.monitored_processes[pid]
        
        self.last_check_time = datetime.now()
    
    def get_active_programs(self) -> Set[str]:
        """
        현재 모니터링 중인 활성 프로그램명 집합 반환
        
        Returns:
            프로그램명 집합
        """
        return {info['name'] for info in self.monitored_processes.values()}


if __name__ == "__main__":
    # 테스트 코드
    monitor = ProcessMonitor()
    
    print("실행 중인 프로세스 (처음 10개):")
    processes = monitor.get_running_processes()[:10]
    for proc in processes:
        print(f"  - {proc['name']} (PID: {proc['pid']})")
    
    # Chrome 프로세스 확인
    chrome_procs = monitor.get_process_by_name("chrome.exe")
    if chrome_procs:
        print(f"\nChrome 프로세스 {len(chrome_procs)}개 실행 중")
    else:
        print("\nChrome 프로세스 없음")
