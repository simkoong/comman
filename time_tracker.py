"""
시간 추적 모듈
SQLite 데이터베이스를 사용하여 컴퓨터 및 프로그램별 사용시간 추적
"""

import sqlite3
import os
from datetime import datetime, date
from typing import Dict, Optional, Tuple


class TimeTracker:
    """시간 추적 클래스"""
    
    def __init__(self, db_path: str = "usage.db"):
        """
        TimeTracker 초기화
        
        Args:
            db_path: 데이터베이스 파일 경로
        """
        self.db_path = db_path
        self._init_database()
        self._check_daily_reset()
    
    def _init_database(self):
        """데이터베이스 초기화 및 테이블 생성"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # 일일 사용시간 테이블
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS daily_usage (
                date TEXT PRIMARY KEY,
                total_minutes INTEGER DEFAULT 0,
                last_update TEXT
            )
        ''')
        
        # 프로그램별 사용시간 테이블
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS program_usage (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT,
                program_name TEXT,
                minutes INTEGER DEFAULT 0,
                last_update TEXT,
                UNIQUE(date, program_name)
            )
        ''')
        
        # 알림 이력 테이블 (중복 알림 방지)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS notification_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT,
                notification_type TEXT,
                target TEXT,
                warning_time INTEGER,
                timestamp TEXT,
                UNIQUE(date, notification_type, target, warning_time)
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def _check_daily_reset(self):
        """날짜가 바뀌었는지 확인하고 필요시 리셋"""
        today = date.today().isoformat()
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('SELECT date FROM daily_usage WHERE date = ?', (today,))
        if not cursor.fetchone():
            # 오늘 날짜 레코드가 없으면 생성
            cursor.execute('''
                INSERT INTO daily_usage (date, total_minutes, last_update)
                VALUES (?, 0, ?)
            ''', (today, datetime.now().isoformat()))
            conn.commit()
        
        conn.close()
    
    def get_daily_usage(self) -> int:
        """오늘 총 사용시간 조회 (분 단위)"""
        today = date.today().isoformat()
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('SELECT total_minutes FROM daily_usage WHERE date = ?', (today,))
        result = cursor.fetchone()
        conn.close()
        
        return result[0] if result else 0
    
    def update_daily_usage(self, minutes: int):
        """오늘 총 사용시간 업데이트"""
        today = date.today().isoformat()
        now = datetime.now().isoformat()
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO daily_usage (date, total_minutes, last_update)
            VALUES (?, ?, ?)
            ON CONFLICT(date) DO UPDATE SET
                total_minutes = ?,
                last_update = ?
        ''', (today, minutes, now, minutes, now))
        
        conn.commit()
        conn.close()
    
    def increment_daily_usage(self, increment: int = 1):
        """오늘 총 사용시간 증가"""
        current = self.get_daily_usage()
        self.update_daily_usage(current + increment)
    
    def get_program_usage(self, program_name: str) -> int:
        """특정 프로그램의 오늘 사용시간 조회 (분 단위)"""
        today = date.today().isoformat()
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT minutes FROM program_usage 
            WHERE date = ? AND program_name = ?
        ''', (today, program_name))
        
        result = cursor.fetchone()
        conn.close()
        
        return result[0] if result else 0
    
    def update_program_usage(self, program_name: str, minutes: int):
        """특정 프로그램의 오늘 사용시간 업데이트"""
        today = date.today().isoformat()
        now = datetime.now().isoformat()
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO program_usage (date, program_name, minutes, last_update)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(date, program_name) DO UPDATE SET
                minutes = ?,
                last_update = ?
        ''', (today, program_name, minutes, now, minutes, now))
        
        conn.commit()
        conn.close()
    
    def increment_program_usage(self, program_name: str, increment: int = 1):
        """특정 프로그램의 오늘 사용시간 증가"""
        current = self.get_program_usage(program_name)
        self.update_program_usage(program_name, current + increment)
    
    def get_all_program_usage(self) -> Dict[str, int]:
        """오늘 모든 프로그램의 사용시간 조회"""
        today = date.today().isoformat()
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT program_name, minutes FROM program_usage 
            WHERE date = ?
        ''', (today,))
        
        results = cursor.fetchall()
        conn.close()
        
        return {program: minutes for program, minutes in results}
    
    def get_remaining_time(self, limit: int, current_usage: int) -> int:
        """남은 시간 계산 (분 단위)"""
        remaining = limit - current_usage
        return max(0, remaining)
    
    def should_notify(self, notification_type: str, target: str, warning_time: int) -> bool:
        """
        알림을 표시해야 하는지 확인 (중복 알림 방지)
        
        Args:
            notification_type: 'daily' 또는 'program'
            target: 요일명 또는 프로그램명
            warning_time: 경고 시간 (분)
        
        Returns:
            알림을 표시해야 하면 True
        """
        today = date.today().isoformat()
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT id FROM notification_history
            WHERE date = ? AND notification_type = ? AND target = ? AND warning_time = ?
        ''', (today, notification_type, target, warning_time))
        
        result = cursor.fetchone()
        conn.close()
        
        return result is None
    
    def record_notification(self, notification_type: str, target: str, warning_time: int):
        """알림 이력 기록"""
        today = date.today().isoformat()
        now = datetime.now().isoformat()
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                INSERT INTO notification_history (date, notification_type, target, warning_time, timestamp)
                VALUES (?, ?, ?, ?, ?)
            ''', (today, notification_type, target, warning_time, now))
            conn.commit()
        except sqlite3.IntegrityError:
            # 이미 기록된 알림
            pass
        
        conn.close()
    
    def get_usage_statistics(self, days: int = 7) -> Dict:
        """최근 N일간의 사용 통계 조회"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # 최근 N일간의 일일 사용시간
        cursor.execute('''
            SELECT date, total_minutes FROM daily_usage
            ORDER BY date DESC LIMIT ?
        ''', (days,))
        daily_stats = cursor.fetchall()
        
        # 최근 N일간의 프로그램별 사용시간
        cursor.execute('''
            SELECT program_name, SUM(minutes) as total
            FROM program_usage
            WHERE date IN (SELECT date FROM daily_usage ORDER BY date DESC LIMIT ?)
            GROUP BY program_name
            ORDER BY total DESC
        ''', (days,))
        program_stats = cursor.fetchall()
        
        conn.close()
        
        return {
            'daily': [(d, m) for d, m in daily_stats],
            'programs': [(p, m) for p, m in program_stats]
        }


if __name__ == "__main__":
    # 테스트 코드
    tracker = TimeTracker()
    
    print(f"오늘 총 사용시간: {tracker.get_daily_usage()}분")
    
    # 테스트: 사용시간 증가
    tracker.increment_daily_usage(1)
    tracker.increment_program_usage("chrome.exe", 1)
    
    print(f"업데이트 후 총 사용시간: {tracker.get_daily_usage()}분")
    print(f"Chrome 사용시간: {tracker.get_program_usage('chrome.exe')}분")
    
    # 통계 조회
    stats = tracker.get_usage_statistics(7)
    print("\n최근 7일 통계:")
    print("일별:", stats['daily'])
    print("프로그램별:", stats['programs'])
