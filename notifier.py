"""
알림 시스템 모듈
사용시간 제한 경고 알림 표시
"""

import tkinter as tk
from tkinter import messagebox
from typing import Optional
import threading


class Notifier:
    """알림 시스템 클래스"""
    
    def __init__(self):
        """Notifier 초기화"""
        self.notification_lock = threading.Lock()
    
    def show_warning(self, title: str, message: str, warning_type: str = "warning"):
        """
        경고 알림창 표시
        
        Args:
            title: 알림창 제목
            message: 알림 메시지
            warning_type: 알림 타입 (info, warning, error)
        """
        with self.notification_lock:
            # 메인 스레드에서 실행되도록 보장
            root = tk.Tk()
            root.withdraw()  # 메인 윈도우 숨기기
            root.attributes('-topmost', True)  # 항상 위에 표시
            
            if warning_type == "info":
                messagebox.showinfo(title, message, parent=root)
            elif warning_type == "warning":
                messagebox.showwarning(title, message, parent=root)
            elif warning_type == "error":
                messagebox.showerror(title, message, parent=root)
            
            root.destroy()
    
    def show_daily_limit_warning(self, remaining_minutes: int, day_name: str):
        """
        요일별 사용시간 제한 경고
        
        Args:
            remaining_minutes: 남은 시간 (분)
            day_name: 요일명
        """
        if remaining_minutes == 10:
            title = "⚠️ 사용시간 경고"
            message = f"{day_name} 사용시간이 10분 남았습니다!\n\n작업을 저장하고 종료 준비를 해주세요."
            self.show_warning(title, message, "warning")
        elif remaining_minutes == 1:
            title = "🚨 최종 경고"
            message = f"{day_name} 사용시간이 1분 남았습니다!\n\n곧 컴퓨터가 자동으로 종료됩니다.\n지금 즉시 작업을 저장하세요!"
            self.show_warning(title, message, "error")
    
    def show_program_limit_warning(self, remaining_minutes: int, program_name: str):
        """
        프로그램별 사용시간 제한 경고
        
        Args:
            remaining_minutes: 남은 시간 (분)
            program_name: 프로그램명
        """
        if remaining_minutes == 10:
            title = "⚠️ 프로그램 사용시간 경고"
            message = f"{program_name} 사용시간이 10분 남았습니다!\n\n작업을 저장하고 종료 준비를 해주세요."
            self.show_warning(title, message, "warning")
        elif remaining_minutes == 1:
            title = "🚨 프로그램 최종 경고"
            message = f"{program_name} 사용시간이 1분 남았습니다!\n\n곧 프로그램이 자동으로 종료됩니다.\n지금 즉시 작업을 저장하세요!"
            self.show_warning(title, message, "error")
    
    def show_time_exceeded(self, limit_type: str, target: str):
        """
        시간 초과 알림
        
        Args:
            limit_type: 'daily' 또는 'program'
            target: 요일명 또는 프로그램명
        """
        if limit_type == "daily":
            title = "🛑 사용시간 초과"
            message = f"{target} 사용시간이 초과되었습니다.\n\n컴퓨터가 곧 종료됩니다."
            self.show_warning(title, message, "error")
        elif limit_type == "program":
            title = "🛑 프로그램 사용시간 초과"
            message = f"{target} 사용시간이 초과되었습니다.\n\n프로그램이 종료됩니다."
            self.show_warning(title, message, "error")
    
    def show_blocked_program(self, program_name: str):
        """
        차단된 프로그램 실행 시도 알림
        
        Args:
            program_name: 프로그램명
        """
        title = "🚫 프로그램 차단"
        message = f"{program_name}은(는) 차단된 프로그램입니다.\n\n실행이 허용되지 않습니다."
        self.show_warning(title, message, "error")
    
    def show_info(self, title: str, message: str):
        """
        일반 정보 알림
        
        Args:
            title: 알림창 제목
            message: 알림 메시지
        """
        self.show_warning(title, message, "info")
    
    def show_custom_warning(self, title: str, message: str, is_critical: bool = False):
        """
        사용자 정의 경고 알림
        
        Args:
            title: 알림창 제목
            message: 알림 메시지
            is_critical: 중요 경고 여부
        """
        warning_type = "error" if is_critical else "warning"
        self.show_warning(title, message, warning_type)


def show_notification_async(notifier: Notifier, title: str, message: str, warning_type: str = "warning"):
    """
    비동기로 알림 표시 (백그라운드 스레드에서 호출 가능)
    
    Args:
        notifier: Notifier 인스턴스
        title: 알림창 제목
        message: 알림 메시지
        warning_type: 알림 타입
    """
    thread = threading.Thread(
        target=notifier.show_warning,
        args=(title, message, warning_type),
        daemon=True
    )
    thread.start()


if __name__ == "__main__":
    # 테스트 코드
    notifier = Notifier()
    
    # 테스트 알림들
    print("10분 경고 테스트...")
    notifier.show_daily_limit_warning(10, "월요일")
    
    print("1분 경고 테스트...")
    notifier.show_daily_limit_warning(1, "월요일")
    
    print("프로그램 경고 테스트...")
    notifier.show_program_limit_warning(10, "chrome.exe")
    
    print("차단 프로그램 테스트...")
    notifier.show_blocked_program("game.exe")
