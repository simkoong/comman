"""
설정 파일 관리 모듈
JSON 형식의 설정 파일을 로드하고 저장하는 기능 제공
"""

import json
import os
from typing import Dict, List, Optional
import hashlib


class ConfigManager:
    """설정 파일 관리 클래스"""
    
    DEFAULT_CONFIG = {
        "daily_limits": {
            "Monday": 180,      # 분 단위 (3시간)
            "Tuesday": 180,
            "Wednesday": 180,
            "Thursday": 180,
            "Friday": 180,
            "Saturday": 300,    # 주말 5시간
            "Sunday": 300
        },
        "program_limits": {
            # "프로그램명.exe": 제한시간(분)
            # 예: "chrome.exe": 60
        },
        "blocked_programs": [
            # 완전히 차단할 프로그램 목록
            # 예: "game.exe"
        ],
        "blocked_urls": [
            # 차단할 URL 목록
            # 예: "www.example.com"
        ],
        "admin_password": "",  # SHA-256 해시값 저장
        "notifications": {
            "warning_times": [10, 1],  # 10분 전, 1분 전 알림
            "enabled": True
        },
        "actions": {
            "daily_limit_action": "warn",  # warn, logoff, shutdown
            "program_limit_action": "terminate"  # warn, terminate
        }
    }
    
    def __init__(self, config_path: str = "config.json"):
        """
        ConfigManager 초기화
        
        Args:
            config_path: 설정 파일 경로
        """
        self.config_path = config_path
        self.config = self._load_config()
    
    def _load_config(self) -> Dict:
        """설정 파일 로드"""
        if not os.path.exists(self.config_path):
            # 설정 파일이 없으면 기본 설정으로 생성
            self._save_config(self.DEFAULT_CONFIG)
            return self.DEFAULT_CONFIG.copy()
        
        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                config = json.load(f)
                # 기본 설정과 병합 (새로운 키가 추가된 경우 대비)
                return self._merge_configs(self.DEFAULT_CONFIG, config)
        except Exception as e:
            print(f"설정 파일 로드 실패: {e}")
            return self.DEFAULT_CONFIG.copy()
    
    def _merge_configs(self, default: Dict, loaded: Dict) -> Dict:
        """기본 설정과 로드된 설정 병합"""
        result = default.copy()
        for key, value in loaded.items():
            if key in result and isinstance(result[key], dict) and isinstance(value, dict):
                result[key] = self._merge_configs(result[key], value)
            else:
                result[key] = value
        return result
    
    def _save_config(self, config: Dict) -> bool:
        """설정 파일 저장"""
        try:
            with open(self.config_path, 'w', encoding='utf-8') as f:
                json.dump(config, f, indent=4, ensure_ascii=False)
            return True
        except Exception as e:
            print(f"설정 파일 저장 실패: {e}")
            return False
    
    def save(self) -> bool:
        """현재 설정 저장"""
        return self._save_config(self.config)
    
    def get_daily_limit(self, day: str) -> int:
        """요일별 사용시간 제한 조회 (분 단위)"""
        return self.config["daily_limits"].get(day, 180)
    
    def set_daily_limit(self, day: str, minutes: int) -> bool:
        """요일별 사용시간 제한 설정"""
        self.config["daily_limits"][day] = minutes
        return self.save()
    
    def get_program_limit(self, program: str) -> Optional[int]:
        """프로그램별 사용시간 제한 조회 (분 단위)"""
        return self.config["program_limits"].get(program)
    
    def set_program_limit(self, program: str, minutes: int) -> bool:
        """프로그램별 사용시간 제한 설정"""
        self.config["program_limits"][program] = minutes
        return self.save()
    
    def remove_program_limit(self, program: str) -> bool:
        """프로그램별 사용시간 제한 제거"""
        if program in self.config["program_limits"]:
            del self.config["program_limits"][program]
            return self.save()
        return False
    
    def is_program_blocked(self, program: str) -> bool:
        """프로그램이 완전히 차단되었는지 확인"""
        return program in self.config["blocked_programs"]
    
    def add_blocked_program(self, program: str) -> bool:
        """차단 프로그램 추가"""
        if program not in self.config["blocked_programs"]:
            self.config["blocked_programs"].append(program)
            return self.save()
        return False
    
    def remove_blocked_program(self, program: str) -> bool:
        """차단 프로그램 제거"""
        if program in self.config["blocked_programs"]:
            self.config["blocked_programs"].remove(program)
            return self.save()
        return False
    
    def get_blocked_urls(self) -> List[str]:
        """차단된 URL 목록 조회"""
        return self.config["blocked_urls"].copy()
    
    def add_blocked_url(self, url: str) -> bool:
        """차단 URL 추가"""
        if url not in self.config["blocked_urls"]:
            self.config["blocked_urls"].append(url)
            return self.save()
        return False
    
    def remove_blocked_url(self, url: str) -> bool:
        """차단 URL 제거"""
        if url in self.config["blocked_urls"]:
            self.config["blocked_urls"].remove(url)
            return self.save()
        return False
    
    def set_admin_password(self, password: str) -> bool:
        """관리자 비밀번호 설정 (SHA-256 해시)"""
        hashed = hashlib.sha256(password.encode()).hexdigest()
        self.config["admin_password"] = hashed
        return self.save()
    
    def verify_admin_password(self, password: str) -> bool:
        """관리자 비밀번호 확인"""
        if not self.config["admin_password"]:
            return True  # 비밀번호가 설정되지 않은 경우
        hashed = hashlib.sha256(password.encode()).hexdigest()
        return hashed == self.config["admin_password"]
    
    def get_notification_settings(self) -> Dict:
        """알림 설정 조회"""
        return self.config["notifications"].copy()
    
    def get_warning_times(self) -> List[int]:
        """경고 알림 시간 목록 조회 (분 단위)"""
        return self.config["notifications"]["warning_times"].copy()
    
    def is_notification_enabled(self) -> bool:
        """알림 활성화 여부 확인"""
        return self.config["notifications"]["enabled"]
    
    def get_daily_limit_action(self) -> str:
        """요일별 제한 초과 시 동작 조회"""
        return self.config["actions"]["daily_limit_action"]
    
    def get_program_limit_action(self) -> str:
        """프로그램별 제한 초과 시 동작 조회"""
        return self.config["actions"]["program_limit_action"]


if __name__ == "__main__":
    # 테스트 코드
    config = ConfigManager()
    print("현재 설정:")
    print(json.dumps(config.config, indent=2, ensure_ascii=False))
