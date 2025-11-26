"""
GUI 인터페이스
tkinter 기반 설정 관리 화면
"""

import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import json
from typing import Dict
from config_manager import ConfigManager
from time_tracker import TimeTracker
from url_blocker import URLBlocker


class ControlGUI:
    """GUI 메인 클래스"""
    
    DAYS = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
    DAY_NAMES_KR = ['월요일', '화요일', '수요일', '목요일', '금요일', '토요일', '일요일']
    
    def __init__(self):
        """GUI 초기화"""
        self.config = ConfigManager()
        self.tracker = TimeTracker()
        self.url_blocker = URLBlocker()
        
        # 메인 윈도우
        self.root = tk.Tk()
        self.root.title("컴퓨터 사용 제어 프로그램 - 설정")
        self.root.geometry("800x600")
        
        # 탭 생성
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill='both', expand=True, padx=10, pady=10)
        
        # 각 탭 생성
        self.create_daily_tab()
        self.create_program_tab()
        self.create_url_tab()
        self.create_stats_tab()
        
        # 저장 버튼
        save_frame = tk.Frame(self.root)
        save_frame.pack(fill='x', padx=10, pady=5)
        
        tk.Button(save_frame, text="설정 저장", command=self.save_settings, 
                 bg='#4CAF50', fg='white', font=('Arial', 12, 'bold'),
                 padx=20, pady=10).pack(side='right')
    
    def create_daily_tab(self):
        """요일별 사용시간 설정 탭"""
        tab = tk.Frame(self.notebook)
        self.notebook.add(tab, text="요일별 제한")
        
        # 제목
        tk.Label(tab, text="요일별 컴퓨터 사용시간 제한", 
                font=('Arial', 14, 'bold')).pack(pady=10)
        
        # 설명
        tk.Label(tab, text="각 요일별로 컴퓨터 사용 가능 시간을 분 단위로 설정하세요.",
                fg='gray').pack()
        
        # 요일별 설정 프레임
        settings_frame = tk.Frame(tab)
        settings_frame.pack(pady=20, padx=20, fill='both', expand=True)
        
        self.daily_entries = {}
        
        for i, (day, day_kr) in enumerate(zip(self.DAYS, self.DAY_NAMES_KR)):
            row_frame = tk.Frame(settings_frame)
            row_frame.pack(fill='x', pady=5)
            
            # 요일 라벨
            tk.Label(row_frame, text=f"{day_kr} ({day}):", 
                    width=20, anchor='w', font=('Arial', 10)).pack(side='left')
            
            # 입력 필드
            entry = tk.Entry(row_frame, width=10, font=('Arial', 10))
            entry.insert(0, str(self.config.get_daily_limit(day)))
            entry.pack(side='left', padx=10)
            
            tk.Label(row_frame, text="분", font=('Arial', 10)).pack(side='left')
            
            # 시간 변환 표시
            minutes = self.config.get_daily_limit(day)
            hours = minutes // 60
            mins = minutes % 60
            tk.Label(row_frame, text=f"({hours}시간 {mins}분)", 
                    fg='gray', font=('Arial', 9)).pack(side='left', padx=10)
            
            self.daily_entries[day] = entry
    
    def create_program_tab(self):
        """프로그램별 사용시간 설정 탭"""
        tab = tk.Frame(self.notebook)
        self.notebook.add(tab, text="프로그램 제한")
        
        # 제목
        tk.Label(tab, text="프로그램별 사용시간 제한", 
                font=('Arial', 14, 'bold')).pack(pady=10)
        
        # 버튼 프레임
        btn_frame = tk.Frame(tab)
        btn_frame.pack(fill='x', padx=20, pady=5)
        
        tk.Button(btn_frame, text="프로그램 추가", 
                 command=self.add_program_limit).pack(side='left', padx=5)
        tk.Button(btn_frame, text="선택 항목 삭제", 
                 command=self.remove_program_limit).pack(side='left', padx=5)
        
        # 리스트 프레임
        list_frame = tk.Frame(tab)
        list_frame.pack(fill='both', expand=True, padx=20, pady=10)
        
        # 스크롤바
        scrollbar = tk.Scrollbar(list_frame)
        scrollbar.pack(side='right', fill='y')
        
        # 리스트박스
        self.program_listbox = tk.Listbox(list_frame, yscrollcommand=scrollbar.set,
                                         font=('Arial', 10), height=15)
        self.program_listbox.pack(side='left', fill='both', expand=True)
        scrollbar.config(command=self.program_listbox.yview)
        
        # 차단 프로그램 섹션
        tk.Label(tab, text="완전 차단 프로그램 (실행 금지)", 
                font=('Arial', 12, 'bold')).pack(pady=(20, 5))
        
        btn_frame2 = tk.Frame(tab)
        btn_frame2.pack(fill='x', padx=20, pady=5)
        
        tk.Button(btn_frame2, text="차단 프로그램 추가", 
                 command=self.add_blocked_program).pack(side='left', padx=5)
        tk.Button(btn_frame2, text="선택 항목 삭제", 
                 command=self.remove_blocked_program).pack(side='left', padx=5)
        
        # 차단 프로그램 리스트
        list_frame2 = tk.Frame(tab)
        list_frame2.pack(fill='both', expand=True, padx=20, pady=10)
        
        scrollbar2 = tk.Scrollbar(list_frame2)
        scrollbar2.pack(side='right', fill='y')
        
        self.blocked_program_listbox = tk.Listbox(list_frame2, yscrollcommand=scrollbar2.set,
                                                  font=('Arial', 10), height=8)
        self.blocked_program_listbox.pack(side='left', fill='both', expand=True)
        scrollbar2.config(command=self.blocked_program_listbox.yview)
        
        # 리스트 업데이트
        self.refresh_program_lists()
    
    def create_url_tab(self):
        """URL 차단 설정 탭"""
        tab = tk.Frame(self.notebook)
        self.notebook.add(tab, text="URL 차단")
        
        # 제목
        tk.Label(tab, text="웹사이트 접속 차단", 
                font=('Arial', 14, 'bold')).pack(pady=10)
        
        tk.Label(tab, text="차단할 웹사이트 주소를 입력하세요 (예: www.example.com)",
                fg='gray').pack()
        
        # 버튼 프레임
        btn_frame = tk.Frame(tab)
        btn_frame.pack(fill='x', padx=20, pady=10)
        
        tk.Button(btn_frame, text="URL 추가", 
                 command=self.add_blocked_url).pack(side='left', padx=5)
        tk.Button(btn_frame, text="선택 항목 삭제", 
                 command=self.remove_blocked_url).pack(side='left', padx=5)
        tk.Button(btn_frame, text="즉시 적용", 
                 command=self.apply_url_blocks, bg='#FF9800', fg='white').pack(side='left', padx=5)
        
        # 리스트 프레임
        list_frame = tk.Frame(tab)
        list_frame.pack(fill='both', expand=True, padx=20, pady=10)
        
        scrollbar = tk.Scrollbar(list_frame)
        scrollbar.pack(side='right', fill='y')
        
        self.url_listbox = tk.Listbox(list_frame, yscrollcommand=scrollbar.set,
                                      font=('Arial', 10))
        self.url_listbox.pack(side='left', fill='both', expand=True)
        scrollbar.config(command=self.url_listbox.yview)
        
        # 경고 메시지
        warning = tk.Label(tab, text="⚠️ URL 차단은 관리자 권한이 필요하며, 모든 브라우저에 적용됩니다.",
                          fg='red', font=('Arial', 9))
        warning.pack(pady=10)
        
        # 리스트 업데이트
        self.refresh_url_list()
    
    def create_stats_tab(self):
        """통계 탭"""
        tab = tk.Frame(self.notebook)
        self.notebook.add(tab, text="사용 통계")
        
        # 제목
        tk.Label(tab, text="오늘의 사용 통계", 
                font=('Arial', 14, 'bold')).pack(pady=10)
        
        # 통계 표시 프레임
        self.stats_frame = tk.Frame(tab)
        self.stats_frame.pack(fill='both', expand=True, padx=20, pady=10)
        
        # 새로고침 버튼
        tk.Button(tab, text="새로고침", command=self.refresh_stats).pack(pady=10)
        
        # 초기 통계 표시
        self.refresh_stats()
    
    def refresh_program_lists(self):
        """프로그램 리스트 새로고침"""
        # 제한 프로그램 리스트
        self.program_listbox.delete(0, tk.END)
        for program, limit in self.config.config['program_limits'].items():
            usage = self.tracker.get_program_usage(program)
            self.program_listbox.insert(tk.END, f"{program}: {limit}분 제한 (오늘 사용: {usage}분)")
        
        # 차단 프로그램 리스트
        self.blocked_program_listbox.delete(0, tk.END)
        for program in self.config.config.get('blocked_programs', []):
            self.blocked_program_listbox.insert(tk.END, program)
    
    def refresh_url_list(self):
        """URL 리스트 새로고침"""
        self.url_listbox.delete(0, tk.END)
        for url in self.config.get_blocked_urls():
            self.url_listbox.insert(tk.END, url)
    
    def refresh_stats(self):
        """통계 새로고침"""
        # 기존 위젯 제거
        for widget in self.stats_frame.winfo_children():
            widget.destroy()
        
        # 일일 사용시간
        from datetime import datetime
        days_kr = ['월', '화', '수', '목', '금', '토', '일']
        current_day = days_kr[datetime.now().weekday()]
        
        daily_usage = self.tracker.get_daily_usage()
        daily_limit = self.config.get_daily_limit(self.DAYS[datetime.now().weekday()])
        
        tk.Label(self.stats_frame, text=f"📅 오늘 ({current_day}요일) 사용시간", 
                font=('Arial', 12, 'bold')).pack(anchor='w', pady=5)
        tk.Label(self.stats_frame, 
                text=f"   {daily_usage}분 / {daily_limit}분 (남은시간: {max(0, daily_limit - daily_usage)}분)",
                font=('Arial', 11)).pack(anchor='w', padx=20)
        
        # 프로그램별 사용시간
        tk.Label(self.stats_frame, text="\n💻 프로그램별 사용시간", 
                font=('Arial', 12, 'bold')).pack(anchor='w', pady=5)
        
        program_usage = self.tracker.get_all_program_usage()
        if program_usage:
            for program, usage in sorted(program_usage.items(), key=lambda x: x[1], reverse=True):
                limit = self.config.get_program_limit(program)
                if limit:
                    tk.Label(self.stats_frame, 
                            text=f"   {program}: {usage}분 / {limit}분",
                            font=('Arial', 10)).pack(anchor='w', padx=20)
                else:
                    tk.Label(self.stats_frame, 
                            text=f"   {program}: {usage}분",
                            font=('Arial', 10)).pack(anchor='w', padx=20)
        else:
            tk.Label(self.stats_frame, text="   (사용 기록 없음)", 
                    fg='gray', font=('Arial', 10)).pack(anchor='w', padx=20)
    
    def add_program_limit(self):
        """프로그램 제한 추가"""
        program = simpledialog.askstring("프로그램 추가", 
                                        "프로그램명을 입력하세요 (예: chrome.exe):")
        if not program:
            return
        
        if not program.endswith('.exe'):
            program += '.exe'
        
        limit = simpledialog.askinteger("시간 제한", 
                                       f"{program}의 일일 사용시간 제한을 입력하세요 (분):",
                                       minvalue=1, maxvalue=1440)
        if limit:
            self.config.set_program_limit(program, limit)
            self.refresh_program_lists()
            messagebox.showinfo("성공", f"{program} 제한이 추가되었습니다.")
    
    def remove_program_limit(self):
        """프로그램 제한 제거"""
        selection = self.program_listbox.curselection()
        if not selection:
            messagebox.showwarning("경고", "삭제할 항목을 선택하세요.")
            return
        
        item = self.program_listbox.get(selection[0])
        program = item.split(':')[0]
        
        if messagebox.askyesno("확인", f"{program} 제한을 삭제하시겠습니까?"):
            self.config.remove_program_limit(program)
            self.refresh_program_lists()
    
    def add_blocked_program(self):
        """차단 프로그램 추가"""
        program = simpledialog.askstring("프로그램 차단", 
                                        "차단할 프로그램명을 입력하세요 (예: game.exe):")
        if not program:
            return
        
        if not program.endswith('.exe'):
            program += '.exe'
        
        self.config.add_blocked_program(program)
        self.refresh_program_lists()
        messagebox.showinfo("성공", f"{program}이(가) 차단 목록에 추가되었습니다.")
    
    def remove_blocked_program(self):
        """차단 프로그램 제거"""
        selection = self.blocked_program_listbox.curselection()
        if not selection:
            messagebox.showwarning("경고", "삭제할 항목을 선택하세요.")
            return
        
        program = self.blocked_program_listbox.get(selection[0])
        
        if messagebox.askyesno("확인", f"{program} 차단을 해제하시겠습니까?"):
            self.config.remove_blocked_program(program)
            self.refresh_program_lists()
    
    def add_blocked_url(self):
        """차단 URL 추가"""
        url = simpledialog.askstring("URL 차단", 
                                    "차단할 웹사이트 주소를 입력하세요:\n(예: www.example.com)")
        if url:
            self.config.add_blocked_url(url)
            self.refresh_url_list()
            messagebox.showinfo("성공", f"{url}이(가) 차단 목록에 추가되었습니다.\n'즉시 적용' 버튼을 눌러 적용하세요.")
    
    def remove_blocked_url(self):
        """차단 URL 제거"""
        selection = self.url_listbox.curselection()
        if not selection:
            messagebox.showwarning("경고", "삭제할 항목을 선택하세요.")
            return
        
        url = self.url_listbox.get(selection[0])
        
        if messagebox.askyesno("확인", f"{url} 차단을 해제하시겠습니까?"):
            self.config.remove_blocked_url(url)
            self.refresh_url_list()
            messagebox.showinfo("성공", "차단이 해제되었습니다.\n'즉시 적용' 버튼을 눌러 적용하세요.")
    
    def apply_url_blocks(self):
        """URL 차단 즉시 적용"""
        blocked_urls = self.config.get_blocked_urls()
        success = self.url_blocker.update_blocks(blocked_urls)
        
        if success:
            messagebox.showinfo("성공", "URL 차단이 적용되었습니다.")
        else:
            messagebox.showerror("실패", "URL 차단 적용에 실패했습니다.\n관리자 권한으로 실행해주세요.")
    
    def save_settings(self):
        """설정 저장"""
        try:
            # 요일별 제한 저장
            for day, entry in self.daily_entries.items():
                try:
                    minutes = int(entry.get())
                    if minutes < 0:
                        raise ValueError()
                    self.config.set_daily_limit(day, minutes)
                except ValueError:
                    messagebox.showerror("오류", f"{day}의 값이 올바르지 않습니다.")
                    return
            
            messagebox.showinfo("성공", "설정이 저장되었습니다.")
            
        except Exception as e:
            messagebox.showerror("오류", f"설정 저장 실패: {e}")
    
    def run(self):
        """GUI 실행"""
        self.root.mainloop()


def main():
    """메인 함수"""
    app = ControlGUI()
    app.run()


if __name__ == "__main__":
    main()
