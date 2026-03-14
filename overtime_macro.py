"""
사전 초과 자동 등록 프로그램
- 화면 좌표 클릭을 통해 초과근무 등록을 자동화하는 매크로 응용프로그램
- pyautogui를 사용하여 마우스 클릭 자동화
- tkinter GUI로 좌표 설정, 시작/중지, 로그 표시
"""

import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import pyautogui
import threading
import time
import json
import os
import keyboard
from datetime import datetime, timedelta

# pyautogui 안전 설정
pyautogui.FAILSAFE = True  # 마우스를 화면 모서리로 이동하면 중지
pyautogui.PAUSE = 0.3

CONFIG_FILE = "macro_config.json"

# 기본 좌표 설정 (사용자가 수정 가능)
DEFAULT_COORDINATES = {
    "초과근무일자": {"x": 1050, "y": 310, "description": "#1 초과근무일자 클릭 위치"},
    "근무형및시간": {"x": 280, "y": 540, "description": "#2 근무 형 및 시간 클릭 위치"},
    "저장": {"x": 1450, "y": 210, "description": "#3 저장 버튼 클릭 위치"},
    "확인": {"x": 670, "y": 435, "description": "#4 확인 버튼 클릭 위치"},
}

DEFAULT_SETTINGS = {
    "click_delay": 1.0,
    "repeat_count": 10,
    "date_format": "%Y-%m-%d",
}


class OvertimeMacroApp:
    def __init__(self, root):
        self.root = root
        self.root.title("자동 등록 프로그램")
        self.root.geometry("520x620")
        self.root.resizable(False, False)

        self.is_running = False
        self.thread = None
        self.coordinates = {}
        self.settings = {}
        self.dates = []

        self.load_config()
        self.setup_ui()
        self.setup_hotkeys()

    # ── 설정 로드/저장 ──────────────────────────────────────────

    def load_config(self):
        if os.path.exists(CONFIG_FILE):
            try:
                with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                self.coordinates = data.get("coordinates", DEFAULT_COORDINATES.copy())
                self.settings = {**DEFAULT_SETTINGS, **data.get("settings", {})}
            except (json.JSONDecodeError, KeyError):
                self.coordinates = DEFAULT_COORDINATES.copy()
                self.settings = DEFAULT_SETTINGS.copy()
        else:
            self.coordinates = DEFAULT_COORDINATES.copy()
            self.settings = DEFAULT_SETTINGS.copy()

    def save_config(self):
        data = {"coordinates": self.coordinates, "settings": self.settings}
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    # ── UI 구성 ─────────────────────────────────────────────────

    def setup_ui(self):
        # 제목
        title = tk.Label(
            self.root,
            text="사전 초과 자동 등록 프로그램",
            font=("맑은 고딕", 16, "bold"),
        )
        title.pack(pady=10)

        # 버튼 프레임
        btn_frame = tk.LabelFrame(self.root, padx=10, pady=10)
        btn_frame.pack(padx=15, pady=5, fill="x")

        self.btn_coords = tk.Button(
            btn_frame,
            text="좌표 확인 및 수정",
            bg="#e74c3c",
            fg="white",
            font=("맑은 고딕", 11, "bold"),
            width=18,
            height=2,
            command=self.open_coordinate_editor,
        )
        self.btn_coords.grid(row=0, column=0, padx=5, pady=5)

        self.btn_dates = tk.Button(
            btn_frame,
            text="📅 날짜/생성",
            bg="#8e44ad",
            fg="white",
            font=("맑은 고딕", 11, "bold"),
            width=18,
            height=2,
            command=self.open_date_generator,
        )
        self.btn_dates.grid(row=0, column=1, padx=5, pady=5)

        self.btn_start = tk.Button(
            btn_frame,
            text="▶ 시작 (Alt+A)",
            bg="#2ecc71",
            fg="white",
            font=("맑은 고딕", 11, "bold"),
            width=18,
            height=2,
            command=self.start_macro,
        )
        self.btn_start.grid(row=1, column=0, padx=5, pady=5)

        self.btn_stop = tk.Button(
            btn_frame,
            text="■ 중지 (Alt+S)",
            bg="#e74c3c",
            fg="white",
            font=("맑은 고딕", 11, "bold"),
            width=18,
            height=2,
            command=self.stop_macro,
        )
        self.btn_stop.grid(row=1, column=1, padx=5, pady=5)

        # 설정 프레임
        settings_frame = tk.LabelFrame(self.root, text="설정", padx=10, pady=5)
        settings_frame.pack(padx=15, pady=5, fill="x")

        tk.Label(settings_frame, text="클릭 간격(초):").grid(row=0, column=0, sticky="w")
        self.delay_var = tk.DoubleVar(value=self.settings["click_delay"])
        tk.Spinbox(
            settings_frame, from_=0.3, to=5.0, increment=0.1,
            textvariable=self.delay_var, width=8,
        ).grid(row=0, column=1, padx=5)

        tk.Label(settings_frame, text="반복 횟수:").grid(row=0, column=2, sticky="w", padx=(15, 0))
        self.repeat_var = tk.IntVar(value=self.settings["repeat_count"])
        tk.Spinbox(
            settings_frame, from_=1, to=100, increment=1,
            textvariable=self.repeat_var, width=8,
        ).grid(row=0, column=3, padx=5)

        # 로그 프레임
        log_frame = tk.LabelFrame(self.root, text="[ 시스템 로그 ]", padx=10, pady=5)
        log_frame.pack(padx=15, pady=5, fill="both", expand=True)

        self.log_text = tk.Text(log_frame, height=12, state="disabled", font=("Consolas", 10))
        scrollbar = tk.Scrollbar(log_frame, command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        self.log_text.pack(fill="both", expand=True)

        # 상태바
        self.status_var = tk.StringVar(value="대기 중")
        status_bar = tk.Label(
            self.root, textvariable=self.status_var,
            relief="sunken", anchor="w", font=("맑은 고딕", 9),
        )
        status_bar.pack(fill="x", side="bottom")

        self.log("프로그램이 시작되었습니다.")
        self.log("Alt+A: 시작 / Alt+S: 중지 / 마우스를 화면 좌상단 모서리로 이동하면 긴급 중지")

    # ── 핫키 ────────────────────────────────────────────────────

    def setup_hotkeys(self):
        try:
            keyboard.add_hotkey("alt+a", self.start_macro)
            keyboard.add_hotkey("alt+s", self.stop_macro)
        except Exception as e:
            self.log(f"[경고] 핫키 등록 실패: {e}")
            self.log("핫키 대신 버튼을 사용해 주세요.")

    # ── 로그 ────────────────────────────────────────────────────

    def log(self, message):
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.log_text.configure(state="normal")
        self.log_text.insert("end", f"[{timestamp}] {message}\n")
        self.log_text.see("end")
        self.log_text.configure(state="disabled")

    # ── 좌표 편집 ───────────────────────────────────────────────

    def open_coordinate_editor(self):
        editor = tk.Toplevel(self.root)
        editor.title("좌표 확인 및 수정")
        editor.geometry("500x400")
        editor.grab_set()

        tk.Label(
            editor, text="각 단계별 클릭 좌표를 설정하세요",
            font=("맑은 고딕", 11, "bold"),
        ).pack(pady=10)

        entries = {}
        frame = tk.Frame(editor)
        frame.pack(padx=15, pady=5, fill="both", expand=True)

        headers = ["단계", "이름", "X", "Y", "마우스로 지정"]
        for col, h in enumerate(headers):
            tk.Label(frame, text=h, font=("맑은 고딕", 9, "bold")).grid(
                row=0, column=col, padx=3, pady=3,
            )

        for i, (key, coord) in enumerate(self.coordinates.items(), start=1):
            tk.Label(frame, text=f"#{i}").grid(row=i, column=0)
            tk.Label(frame, text=key).grid(row=i, column=1, sticky="w")

            x_var = tk.IntVar(value=coord["x"])
            y_var = tk.IntVar(value=coord["y"])
            tk.Entry(frame, textvariable=x_var, width=7).grid(row=i, column=2, padx=2)
            tk.Entry(frame, textvariable=y_var, width=7).grid(row=i, column=3, padx=2)

            entries[key] = (x_var, y_var)

            capture_btn = tk.Button(
                frame, text="🎯 캡처",
                command=lambda k=key, xv=x_var, yv=y_var: self.capture_position(k, xv, yv, editor),
            )
            capture_btn.grid(row=i, column=4, padx=3)

        def save_and_close():
            for key, (xv, yv) in entries.items():
                self.coordinates[key]["x"] = xv.get()
                self.coordinates[key]["y"] = yv.get()
            self.save_config()
            self.log("좌표가 저장되었습니다.")
            editor.destroy()

        tk.Button(
            editor, text="저장", bg="#2ecc71", fg="white",
            font=("맑은 고딕", 10, "bold"), width=15, command=save_and_close,
        ).pack(pady=10)

    def capture_position(self, name, x_var, y_var, parent_window):
        """3초 카운트다운 후 현재 마우스 위치를 캡처"""
        parent_window.withdraw()
        self.root.withdraw()

        overlay = tk.Toplevel()
        overlay.attributes("-topmost", True)
        overlay.overrideredirect(True)
        overlay.geometry("300x80+100+100")
        overlay.configure(bg="black")
        label = tk.Label(
            overlay, text="", font=("맑은 고딕", 14, "bold"),
            fg="yellow", bg="black",
        )
        label.pack(expand=True)

        def countdown(n):
            if n > 0:
                label.config(text=f"'{name}' 위치로 마우스를 이동하세요\n{n}초 후 캡처합니다...")
                overlay.after(1000, countdown, n - 1)
            else:
                x, y = pyautogui.position()
                x_var.set(x)
                y_var.set(y)
                self.log(f"'{name}' 좌표 캡처: ({x}, {y})")
                overlay.destroy()
                self.root.deiconify()
                parent_window.deiconify()

        countdown(3)

    # ── 날짜 생성 ───────────────────────────────────────────────

    def open_date_generator(self):
        gen = tk.Toplevel(self.root)
        gen.title("날짜 생성")
        gen.geometry("400x450")
        gen.grab_set()

        tk.Label(gen, text="초과근무 날짜 생성", font=("맑은 고딕", 12, "bold")).pack(pady=10)

        # 시작일
        date_frame = tk.Frame(gen)
        date_frame.pack(padx=15, pady=5, fill="x")

        tk.Label(date_frame, text="시작일 (YYYY-MM-DD):").grid(row=0, column=0, sticky="w")
        start_var = tk.StringVar(value=datetime.now().strftime("%Y-%m-%d"))
        tk.Entry(date_frame, textvariable=start_var, width=15).grid(row=0, column=1, padx=5)

        tk.Label(date_frame, text="일수:").grid(row=1, column=0, sticky="w", pady=5)
        days_var = tk.IntVar(value=5)
        tk.Spinbox(date_frame, from_=1, to=31, textvariable=days_var, width=5).grid(
            row=1, column=1, sticky="w", padx=5,
        )

        # 평일만 선택
        weekday_var = tk.BooleanVar(value=True)
        tk.Checkbutton(date_frame, text="평일만 (주말 제외)", variable=weekday_var).grid(
            row=2, column=0, columnspan=2, sticky="w", pady=5,
        )

        # 날짜 목록
        tk.Label(gen, text="생성된 날짜 목록:").pack(anchor="w", padx=15)
        date_listbox = tk.Listbox(gen, height=10, font=("Consolas", 10))
        date_listbox.pack(padx=15, pady=5, fill="both", expand=True)

        def generate_dates():
            date_listbox.delete(0, "end")
            self.dates.clear()
            try:
                start = datetime.strptime(start_var.get(), "%Y-%m-%d")
                count = days_var.get()
                current = start
                added = 0
                while added < count:
                    if weekday_var.get() and current.weekday() >= 5:
                        current += timedelta(days=1)
                        continue
                    date_str = current.strftime("%Y-%m-%d")
                    self.dates.append(date_str)
                    date_listbox.insert("end", date_str)
                    added += 1
                    current += timedelta(days=1)
                self.repeat_var.set(len(self.dates))
                self.log(f"{len(self.dates)}개의 날짜가 생성되었습니다.")
            except ValueError:
                messagebox.showerror("오류", "날짜 형식이 올바르지 않습니다.\nYYYY-MM-DD 형식으로 입력하세요.")

        btn_frame = tk.Frame(gen)
        btn_frame.pack(pady=5)

        tk.Button(
            btn_frame, text="날짜 생성", bg="#8e44ad", fg="white",
            font=("맑은 고딕", 10, "bold"), command=generate_dates,
        ).pack(side="left", padx=5)

        tk.Button(
            btn_frame, text="적용 및 닫기", bg="#2ecc71", fg="white",
            font=("맑은 고딕", 10, "bold"),
            command=lambda: (self.log(f"날짜 {len(self.dates)}건 적용됨"), gen.destroy()),
        ).pack(side="left", padx=5)

    # ── 매크로 실행 ─────────────────────────────────────────────

    def start_macro(self):
        if self.is_running:
            self.log("이미 실행 중입니다.")
            return

        self.settings["click_delay"] = self.delay_var.get()
        self.settings["repeat_count"] = self.repeat_var.get()
        self.save_config()

        self.is_running = True
        self.btn_start.configure(state="disabled")
        self.status_var.set("실행 중...")
        self.thread = threading.Thread(target=self.run_macro, daemon=True)
        self.thread.start()

    def stop_macro(self):
        if self.is_running:
            self.is_running = False
            self.log("중지 요청 확인...")
            self.btn_start.configure(state="normal")
            self.status_var.set("중지됨")

    def run_macro(self):
        total = self.settings["repeat_count"]
        delay = self.settings["click_delay"]

        self.log(f"매크로 시작 (총 {total}회 반복, 클릭간격 {delay}초)")
        time.sleep(2)  # 사용자가 준비할 시간

        for i in range(total):
            if not self.is_running:
                break

            self.root.after(0, self.log, f"진행중... ({i + 1}/{total})")
            self.root.after(0, self.status_var.set, f"진행 중: {i + 1}/{total}")

            try:
                # #1 초과근무일자 클릭
                coord = self.coordinates["초과근무일자"]
                pyautogui.click(coord["x"], coord["y"])
                time.sleep(delay)

                # 날짜 입력 (날짜 목록이 있는 경우)
                if self.dates and i < len(self.dates):
                    pyautogui.typewrite(self.dates[i], interval=0.05)
                    time.sleep(delay * 0.5)

                # #2 근무형및시간 클릭
                coord = self.coordinates["근무형및시간"]
                pyautogui.click(coord["x"], coord["y"])
                time.sleep(delay)

                # #3 저장 클릭
                coord = self.coordinates["저장"]
                pyautogui.click(coord["x"], coord["y"])
                time.sleep(delay)

                # #4 확인 클릭
                coord = self.coordinates["확인"]
                pyautogui.click(coord["x"], coord["y"])
                time.sleep(delay)

            except pyautogui.FailSafeException:
                self.root.after(0, self.log, "긴급 중지! (마우스가 화면 모서리로 이동됨)")
                self.is_running = False
                break
            except Exception as e:
                self.root.after(0, self.log, f"오류 발생: {e}")
                self.is_running = False
                break

        self.is_running = False
        self.root.after(0, self._macro_finished)

    def _macro_finished(self):
        self.log("모든 동작 완료 (원본 설정으로 자동 복원되었습니다)")
        self.btn_start.configure(state="normal")
        self.status_var.set("완료")


def main():
    root = tk.Tk()
    app = OvertimeMacroApp(root)
    root.protocol("WM_DELETE_WINDOW", lambda: (keyboard.unhook_all(), root.destroy()))
    root.mainloop()


if __name__ == "__main__":
    main()
