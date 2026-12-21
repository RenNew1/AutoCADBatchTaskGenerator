"""Graphical interface (tkinter, no third-party dependencies).

Fulfils two goals:
  1. Point-and-click operation, no need to memorize command lines.
  2. The input / output / backup folders for each run are chosen interactively
     in the UI, not hard-coded in the program or config.

The UI language defaults to English and can be switched between
English / 中文 / 日本語 / 한국어 at runtime.

Layout: language switch -> module picker -> folder pickers -> run options
-> live log. The job runs on a background thread; log lines are streamed into
the text box through a queue. Supports stop, environment check, resume reset,
edit-module-config, open-output and an in-app help dialog. Last-used folders,
options and language are remembered.
Module business parameters still live in config/<module>.json (open them with
the "Edit module config" button).
"""

from __future__ import annotations

import json
import logging
import os
import queue
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from . import accore, modules
from .config import DATA_ROOT, PROJECT_ROOT, load_config
from .orchestrator import Orchestrator
from .resume import ResumeState

_STATE_FILE = DATA_ROOT / "config" / ".gui_state.json"
_HELP_FILE = PROJECT_ROOT / "HELP.md"
_DONE = object()  # end-of-run sentinel

# Selectable languages: (code, display name shown in the switcher)
LANGS = [("en", "English"), ("zh", "中文"), ("ja", "日本語"), ("ko", "한국어")]

# UI string table. Every user-facing label is keyed here per language.
TR: dict[str, dict[str, str]] = {
    "en": {
        "title": "AutoCAD Batch Task Generator",
        "lang": "Language",
        "module": "Module",
        "input": "Input folder (drawings)",
        "output": "Output folder (results)",
        "backup": "Backup folder (originals)",
        "exe": "accoreconsole.exe (blank = auto-detect)",
        "browse": "Browse…",
        "options": "Run options",
        "opt_backup": "Back up originals",
        "opt_recursive": "Recurse subfolders",
        "opt_resume": "Resume (skip done)",
        "opt_overwrite": "Overwrite source (danger)",
        "opt_dryrun": "Dry run (no execution)",
        "workers": "Workers",
        "timeout": "Timeout per file (s)",
        "run": "▶ Run",
        "stop": "■ Stop",
        "doctor": "Check env",
        "reset": "Clear resume state",
        "edit_cfg": "Edit module config",
        "open_out": "Open output folder",
        "help": "Help",
        "log_title": "Run log",
        "st_ready": "Ready",
        "st_running": "Running…",
        "st_done": "Done",
        "st_stopping": "Stopping (waiting for current file)…",
        "warn_input": "Please choose an input folder first.",
        "err_input_missing": "Input folder does not exist.",
        "info_no_config": "This module has no separate config file.",
        "info_no_output": "The output folder does not exist yet.",
        "err_open": "Cannot open {path}\n{err}",
        "doctor_head": "=== Environment check ===",
        "doctor_notfound": "accoreconsole: NOT FOUND — set the path manually",
        "doctor_exe": "accoreconsole: {exe}",
        "doctor_ver": "Detected version: {ver}",
        "doctor_dir": "{name} folder: {path}  {ok}",
        "d_input": "Input",
        "d_output": "Output",
        "d_backup": "Backup",
        "reset_done": "Cleared resume state for module {mid}.",
        "mode_modify": "modify",
        "mode_readonly": "read-only",
        "mode_convert": "convert",
        "mod_m01": "Batch print / export PDF",
        "mod_m02": "Batch DWG version convert",
        "mod_m03": "Batch repair & purge",
        "mod_m04": "Layer standardization",
        "mod_m05": "Title block attribute edit",
        "mod_m06": "Text find & replace",
        "mod_m07": "External reference (Xref) handling",
        "mod_m08": "Extract drawing data",
        "mod_m09": "Layout & style cleanup",
        "mod_m10": "Compliance pipeline",
    },
    "zh": {
        "title": "AutoCAD 批处理任务生成器",
        "lang": "语言",
        "module": "功能模块",
        "input": "输入目录 (待处理图纸)",
        "output": "输出目录 (结果)",
        "backup": "备份目录 (原文件)",
        "exe": "accoreconsole.exe (留空自动探测)",
        "browse": "浏览…",
        "options": "运行选项",
        "opt_backup": "备份原文件",
        "opt_recursive": "递归子目录",
        "opt_resume": "断点续跑",
        "opt_overwrite": "覆盖源文件(危险)",
        "opt_dryrun": "试运行(不实际执行)",
        "workers": "并发数",
        "timeout": "单文件超时(秒)",
        "run": "▶ 运行",
        "stop": "■ 停止",
        "doctor": "环境检测",
        "reset": "清除续跑记录",
        "edit_cfg": "编辑模块参数",
        "open_out": "打开输出目录",
        "help": "帮助",
        "log_title": "运行日志",
        "st_ready": "就绪",
        "st_running": "运行中…",
        "st_done": "完成",
        "st_stopping": "正在停止 (等待当前文件完成)…",
        "warn_input": "请先选择输入目录。",
        "err_input_missing": "输入目录不存在。",
        "info_no_config": "该模块无独立配置文件。",
        "info_no_output": "输出目录尚不存在。",
        "err_open": "无法打开 {path}\n{err}",
        "doctor_head": "=== 环境检测 ===",
        "doctor_notfound": "accoreconsole：未找到 —— 请手动指定路径",
        "doctor_exe": "accoreconsole：{exe}",
        "doctor_ver": "推断版本：{ver}",
        "doctor_dir": "{name}目录：{path}  {ok}",
        "d_input": "输入",
        "d_output": "输出",
        "d_backup": "备份",
        "reset_done": "已清除模块 {mid} 的断点续跑记录。",
        "mode_modify": "修改",
        "mode_readonly": "只读",
        "mode_convert": "转换",
        "mod_m01": "批量打印 / 导出 PDF",
        "mod_m02": "DWG 版本批量转换",
        "mod_m03": "批量修复与清理",
        "mod_m04": "图层标准化",
        "mod_m05": "图签属性编辑",
        "mod_m06": "文字查找替换",
        "mod_m07": "外部参照 (Xref) 处理",
        "mod_m08": "图纸数据提取",
        "mod_m09": "布局与样式清理",
        "mod_m10": "合规检测流水线",
    },
    "ja": {
        "title": "AutoCAD バッチ処理ジェネレーター",
        "lang": "言語",
        "module": "機能モジュール",
        "input": "入力フォルダー (対象図面)",
        "output": "出力フォルダー (結果)",
        "backup": "バックアップフォルダー (元ファイル)",
        "exe": "accoreconsole.exe (空欄で自動検出)",
        "browse": "参照…",
        "options": "実行オプション",
        "opt_backup": "元ファイルをバックアップ",
        "opt_recursive": "サブフォルダーを再帰",
        "opt_resume": "中断再開 (完了分をスキップ)",
        "opt_overwrite": "元ファイルを上書き(危険)",
        "opt_dryrun": "ドライラン(実行しない)",
        "workers": "並列数",
        "timeout": "1ファイルのタイムアウト(秒)",
        "run": "▶ 実行",
        "stop": "■ 停止",
        "doctor": "環境チェック",
        "reset": "再開記録をクリア",
        "edit_cfg": "モジュール設定を編集",
        "open_out": "出力フォルダーを開く",
        "help": "ヘルプ",
        "log_title": "実行ログ",
        "st_ready": "準備完了",
        "st_running": "実行中…",
        "st_done": "完了",
        "st_stopping": "停止中 (現在のファイルを待機)…",
        "warn_input": "先に入力フォルダーを選択してください。",
        "err_input_missing": "入力フォルダーが存在しません。",
        "info_no_config": "このモジュールに専用設定ファイルはありません。",
        "info_no_output": "出力フォルダーはまだ存在しません。",
        "err_open": "{path} を開けません\n{err}",
        "doctor_head": "=== 環境チェック ===",
        "doctor_notfound": "accoreconsole：見つかりません — パスを手動指定してください",
        "doctor_exe": "accoreconsole：{exe}",
        "doctor_ver": "推定バージョン：{ver}",
        "doctor_dir": "{name}フォルダー：{path}  {ok}",
        "d_input": "入力",
        "d_output": "出力",
        "d_backup": "バックアップ",
        "reset_done": "モジュール {mid} の再開記録をクリアしました。",
        "mode_modify": "変更",
        "mode_readonly": "読み取り専用",
        "mode_convert": "変換",
        "mod_m01": "一括印刷 / PDF 出力",
        "mod_m02": "DWG バージョン一括変換",
        "mod_m03": "一括修復とクリーンアップ",
        "mod_m04": "画層の標準化",
        "mod_m05": "図面枠属性の編集",
        "mod_m06": "文字の検索と置換",
        "mod_m07": "外部参照 (Xref) の処理",
        "mod_m08": "図面データ抽出",
        "mod_m09": "レイアウトとスタイルの整理",
        "mod_m10": "コンプライアンス パイプライン",
    },
    "ko": {
        "title": "AutoCAD 일괄 처리 생성기",
        "lang": "언어",
        "module": "기능 모듈",
        "input": "입력 폴더 (대상 도면)",
        "output": "출력 폴더 (결과)",
        "backup": "백업 폴더 (원본 파일)",
        "exe": "accoreconsole.exe (비우면 자동 검색)",
        "browse": "찾아보기…",
        "options": "실행 옵션",
        "opt_backup": "원본 백업",
        "opt_recursive": "하위 폴더 재귀",
        "opt_resume": "이어서 실행 (완료 건너뛰기)",
        "opt_overwrite": "원본 덮어쓰기(위험)",
        "opt_dryrun": "테스트 실행(실행 안 함)",
        "workers": "동시 실행 수",
        "timeout": "파일당 제한시간(초)",
        "run": "▶ 실행",
        "stop": "■ 중지",
        "doctor": "환경 점검",
        "reset": "이어서 실행 기록 지우기",
        "edit_cfg": "모듈 설정 편집",
        "open_out": "출력 폴더 열기",
        "help": "도움말",
        "log_title": "실행 로그",
        "st_ready": "준비됨",
        "st_running": "실행 중…",
        "st_done": "완료",
        "st_stopping": "중지 중 (현재 파일 대기)…",
        "warn_input": "먼저 입력 폴더를 선택하세요.",
        "err_input_missing": "입력 폴더가 존재하지 않습니다.",
        "info_no_config": "이 모듈에는 별도 설정 파일이 없습니다.",
        "info_no_output": "출력 폴더가 아직 없습니다.",
        "err_open": "{path} 을(를) 열 수 없습니다\n{err}",
        "doctor_head": "=== 환경 점검 ===",
        "doctor_notfound": "accoreconsole: 찾을 수 없음 — 경로를 수동 지정하세요",
        "doctor_exe": "accoreconsole: {exe}",
        "doctor_ver": "감지된 버전: {ver}",
        "doctor_dir": "{name} 폴더: {path}  {ok}",
        "d_input": "입력",
        "d_output": "출력",
        "d_backup": "백업",
        "reset_done": "모듈 {mid} 의 이어서 실행 기록을 지웠습니다.",
        "mode_modify": "수정",
        "mode_readonly": "읽기 전용",
        "mode_convert": "변환",
        "mod_m01": "일괄 인쇄 / PDF 내보내기",
        "mod_m02": "DWG 버전 일괄 변환",
        "mod_m03": "일괄 복구 및 정리",
        "mod_m04": "도면층 표준화",
        "mod_m05": "표제란 속성 편집",
        "mod_m06": "문자 찾기 및 바꾸기",
        "mod_m07": "외부 참조(Xref) 처리",
        "mod_m08": "도면 데이터 추출",
        "mod_m09": "배치 및 스타일 정리",
        "mod_m10": "규정 준수 파이프라인",
    },
}

# Short in-app help text per language (the full guide lives in HELP.md).
HELP_TEXT = {
    "en": (
        "Quick start\n"
        "1. Pick a Module.\n"
        "2. Browse to choose the Input / Output / Backup folders for this run.\n"
        "3. (Optional) set accoreconsole.exe path, or leave blank to auto-detect.\n"
        "4. Adjust run options, then click Run. The log streams live below.\n\n"
        "Buttons\n"
        "• Check env  – verify accoreconsole and the chosen folders.\n"
        "• Clear resume state – re-process everything next run.\n"
        "• Edit module config – open config/<module>.json for detailed parameters.\n"
        "• Open output folder – view results.\n"
        "• Stop – abort after the current file finishes.\n\n"
        "Modes: modify = edit a copy in Output; read-only = export only; "
        "convert = save-as to Output. Originals are never changed unless "
        "'Overwrite source' is on. See HELP.md for the full guide."
    ),
    "zh": (
        "快速开始\n"
        "1. 选择功能模块。\n"
        "2. 用“浏览”为本次运行选择 输入/输出/备份 目录。\n"
        "3. (可选) 指定 accoreconsole.exe 路径，留空则自动探测。\n"
        "4. 调整运行选项后点“运行”，日志在下方实时显示。\n\n"
        "按钮\n"
        "• 环境检测 —— 检查 accoreconsole 与所选目录。\n"
        "• 清除续跑记录 —— 下次运行重新处理全部文件。\n"
        "• 编辑模块参数 —— 打开 config/<模块>.json 修改细节参数。\n"
        "• 打开输出目录 —— 查看结果。\n"
        "• 停止 —— 处理完当前文件后中止。\n\n"
        "模式：修改=在输出副本上编辑；只读=仅导出；转换=另存到输出。"
        "除非勾选“覆盖源文件”，否则原文件永不改动。完整说明见 HELP.md。"
    ),
    "ja": (
        "クイックスタート\n"
        "1. 機能モジュールを選択。\n"
        "2. 「参照」で今回の 入力/出力/バックアップ フォルダーを選択。\n"
        "3. (任意) accoreconsole.exe のパスを指定。空欄で自動検出。\n"
        "4. オプションを調整し「実行」。ログは下に随時表示されます。\n\n"
        "ボタン\n"
        "• 環境チェック — accoreconsole とフォルダーを確認。\n"
        "• 再開記録をクリア — 次回すべて再処理。\n"
        "• モジュール設定を編集 — config/<module>.json を開く。\n"
        "• 出力フォルダーを開く — 結果を表示。\n"
        "• 停止 — 現在のファイル完了後に中止。\n\n"
        "モード：変更=出力のコピーを編集／読み取り専用=出力のみ／変換=出力へ保存。"
        "「元ファイルを上書き」をオンにしない限り元ファイルは変更されません。詳細は HELP.md。"
    ),
    "ko": (
        "빠른 시작\n"
        "1. 기능 모듈을 선택합니다.\n"
        "2. '찾아보기'로 이번 실행의 입력/출력/백업 폴더를 선택합니다.\n"
        "3. (선택) accoreconsole.exe 경로 지정, 비우면 자동 검색.\n"
        "4. 옵션을 조정한 뒤 '실행'. 로그가 아래에 실시간 표시됩니다.\n\n"
        "버튼\n"
        "• 환경 점검 — accoreconsole 및 폴더 확인.\n"
        "• 이어서 실행 기록 지우기 — 다음 실행에서 전체 재처리.\n"
        "• 모듈 설정 편집 — config/<module>.json 열기.\n"
        "• 출력 폴더 열기 — 결과 보기.\n"
        "• 중지 — 현재 파일 완료 후 중단.\n\n"
        "모드: 수정=출력 사본 편집 / 읽기 전용=내보내기만 / 변환=출력으로 저장. "
        "'원본 덮어쓰기'를 켜지 않으면 원본은 변경되지 않습니다. 자세한 내용은 HELP.md."
    ),
}


class _QueueHandler(logging.Handler):
    """Push formatted log records into a queue for the main thread to display."""

    def __init__(self, q: "queue.Queue[str]"):
        super().__init__()
        self.q = q

    def emit(self, record):
        try:
            self.q.put(self.format(record))
        except Exception:  # noqa: BLE001
            pass


class App:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.lang = "en"
        self.queue: "queue.Queue" = queue.Queue()
        self.worker: threading.Thread | None = None
        self.cancel_event = threading.Event()
        # widget -> translation key, for relabeling on language change
        self._labeled: list[tuple[tk.Widget, str]] = []
        self._status_key = "st_ready"

        root.geometry("880x720")
        root.minsize(760, 600)

        self._build()
        self._load_state()
        self._apply_language()
        self.root.after(120, self._poll)
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    def _t(self, key: str, **kw) -> str:
        s = TR.get(self.lang, TR["en"]).get(key) or TR["en"].get(key, key)
        return s.format(**kw) if kw else s

    def _reg(self, widget: tk.Widget, key: str) -> tk.Widget:
        """Register a widget so its text is refreshed when language changes."""
        self._labeled.append((widget, key))
        return widget

    # ------------------------------------------------------------------ UI
    def _build(self):
        pad = {"padx": 6, "pady": 4}
        frm = ttk.Frame(self.root, padding=10)
        frm.pack(fill="both", expand=True)
        frm.columnconfigure(1, weight=1)
        row = 0

        # Language switch (top-right)
        self.lbl_lang = ttk.Label(frm)
        self.lbl_lang.grid(row=row, column=0, sticky="w", **pad)
        self._reg(self.lbl_lang, "lang")
        self.lang_var = tk.StringVar(value="English")
        self.lang_cb = ttk.Combobox(
            frm, textvariable=self.lang_var, state="readonly", values=[name for _, name in LANGS], width=12
        )
        self.lang_cb.grid(row=row, column=2, sticky="e", **pad)
        self.lang_cb.bind("<<ComboboxSelected>>", lambda e: self._on_lang())
        row += 1

        # Module picker
        self.lbl_module = ttk.Label(frm)
        self.lbl_module.grid(row=row, column=0, sticky="w", **pad)
        self._reg(self.lbl_module, "module")
        self.module_var = tk.StringVar()
        self.module_cb = ttk.Combobox(frm, textvariable=self.module_var, state="readonly")
        self.module_cb.grid(row=row, column=1, columnspan=2, sticky="ew", **pad)
        self.module_cb.bind("<<ComboboxSelected>>", lambda e: self._update_desc())
        row += 1

        self.desc_var = tk.StringVar()
        ttk.Label(frm, textvariable=self.desc_var, foreground="#555", wraplength=780, justify="left").grid(
            row=row, column=0, columnspan=3, sticky="w", padx=6
        )
        row += 1

        # Folder pickers (interactive, per run)
        self.input_var = tk.StringVar()
        self.output_var = tk.StringVar()
        self.backup_var = tk.StringVar()
        self.exe_var = tk.StringVar()
        row = self._path_row(frm, row, "input", self.input_var, pad, self._pick_dir)
        row = self._path_row(frm, row, "output", self.output_var, pad, self._pick_dir)
        row = self._path_row(frm, row, "backup", self.backup_var, pad, self._pick_dir)
        row = self._path_row(frm, row, "exe", self.exe_var, pad, self._pick_file)

        # Options
        self.opt_frame = ttk.LabelFrame(frm, padding=8)
        self.opt_frame.grid(row=row, column=0, columnspan=3, sticky="ew", **pad)
        self._reg(self.opt_frame, "options")
        row += 1
        self.backup_on = tk.BooleanVar(value=True)
        self.recursive = tk.BooleanVar(value=True)
        self.resume = tk.BooleanVar(value=True)
        self.overwrite = tk.BooleanVar(value=False)
        self.dry_run = tk.BooleanVar(value=False)
        self._reg(self._chk(self.opt_frame, self.backup_on, 0, 0), "opt_backup")
        self._reg(self._chk(self.opt_frame, self.recursive, 0, 1), "opt_recursive")
        self._reg(self._chk(self.opt_frame, self.resume, 0, 2), "opt_resume")
        self._reg(self._chk(self.opt_frame, self.overwrite, 0, 3), "opt_overwrite")
        self._reg(self._chk(self.opt_frame, self.dry_run, 0, 4), "opt_dryrun")
        self.lbl_workers = ttk.Label(self.opt_frame)
        self.lbl_workers.grid(row=1, column=0, sticky="e", padx=6, pady=4)
        self._reg(self.lbl_workers, "workers")
        self.workers = tk.IntVar(value=1)
        ttk.Spinbox(self.opt_frame, from_=1, to=32, width=6, textvariable=self.workers).grid(
            row=1, column=1, sticky="w"
        )
        self.lbl_timeout = ttk.Label(self.opt_frame)
        self.lbl_timeout.grid(row=1, column=2, sticky="e", padx=6)
        self._reg(self.lbl_timeout, "timeout")
        self.timeout = tk.IntVar(value=600)
        ttk.Spinbox(self.opt_frame, from_=30, to=3600, increment=30, width=8, textvariable=self.timeout).grid(
            row=1, column=3, sticky="w"
        )

        # Buttons
        btns = ttk.Frame(frm)
        btns.grid(row=row, column=0, columnspan=3, sticky="ew", **pad)
        row += 1
        self.run_btn = ttk.Button(btns, command=self._on_run)
        self.run_btn.pack(side="left", padx=4)
        self._reg(self.run_btn, "run")
        self.stop_btn = ttk.Button(btns, command=self._on_stop, state="disabled")
        self.stop_btn.pack(side="left", padx=4)
        self._reg(self.stop_btn, "stop")
        for cmd, key in (
            (self._on_doctor, "doctor"),
            (self._on_reset, "reset"),
            (self._on_edit_config, "edit_cfg"),
            (self._on_open_output, "open_out"),
            (self._on_help, "help"),
        ):
            b = ttk.Button(btns, command=cmd)
            b.pack(side="left", padx=4)
            self._reg(b, key)

        # Log
        self.log_frame = ttk.LabelFrame(frm, padding=4)
        self.log_frame.grid(row=row, column=0, columnspan=3, sticky="nsew", **pad)
        self._reg(self.log_frame, "log_title")
        frm.rowconfigure(row, weight=1)
        self.log = tk.Text(
            self.log_frame, height=16, wrap="none", bg="#1e1e1e", fg="#d4d4d4", insertbackground="#d4d4d4"
        )
        yscroll = ttk.Scrollbar(self.log_frame, orient="vertical", command=self.log.yview)
        self.log.configure(yscrollcommand=yscroll.set)
        self.log.pack(side="left", fill="both", expand=True)
        yscroll.pack(side="right", fill="y")

        self.status = tk.StringVar()
        ttk.Label(self.root, textvariable=self.status, relief="sunken", anchor="w").pack(fill="x", side="bottom")

        self._populate_modules()

    def _path_row(self, frm, row, key, var, pad, picker):
        lbl = ttk.Label(frm)
        lbl.grid(row=row, column=0, sticky="w", **pad)
        self._reg(lbl, key)
        ttk.Entry(frm, textvariable=var).grid(row=row, column=1, sticky="ew", **pad)
        btn = ttk.Button(frm, command=lambda: picker(var))
        btn.grid(row=row, column=2, **pad)
        self._reg(btn, "browse")
        return row + 1

    def _chk(self, parent, var, r, c):
        w = ttk.Checkbutton(parent, variable=var)
        w.grid(row=r, column=c, sticky="w", padx=6)
        return w

    def _pick_dir(self, var):
        d = filedialog.askdirectory(initialdir=var.get() or str(PROJECT_ROOT))
        if d:
            var.set(d)

    def _pick_file(self, var):
        f = filedialog.askopenfilename(
            initialdir=os.path.dirname(var.get()) or "C:/",
            filetypes=[("accoreconsole", "accoreconsole.exe"), ("Executable", "*.exe")],
        )
        if f:
            var.set(f)

    # -------------------------------------------------------------- language
    def _on_lang(self):
        display = self.lang_var.get()
        for code, name in LANGS:
            if name == display:
                self.lang = code
                break
        self._apply_language()
        self._save_state()

    def _apply_language(self):
        self.root.title(self._t("title"))
        for widget, key in self._labeled:
            try:
                widget.config(text=self._t(key))
            except tk.TclError:
                pass
        self._populate_modules()
        self._update_desc()
        self.status.set(self._t(self._status_key))

    def _populate_modules(self):
        cur = self._module_id() if self.module_var.get() else None
        items = [f"{m.id} - {self._t('mod_' + m.id)}" for m in modules.list_modules()]
        self.module_cb.config(values=items)
        idx = 0
        if cur:
            for i, m in enumerate(modules.list_modules()):
                if m.id == cur:
                    idx = i
                    break
        self.module_cb.current(idx)

    def _module_id(self) -> str:
        return self.module_var.get().split(" - ", 1)[0].strip()

    def _update_desc(self):
        m = modules.get(self._module_id())
        self.desc_var.set(f"[{self._t('mode_' + m.mode)}] {self._t('mod_' + m.id)}")

    def _set_status(self, key: str):
        self._status_key = key
        self.status.set(self._t(key))

    # -------------------------------------------------------------- run
    def _overrides(self) -> dict:
        return {
            "input_dir": self.input_var.get().strip(),
            "output_dir": self.output_var.get().strip(),
            "backup_dir": self.backup_var.get().strip(),
            "accoreconsole_path": self.exe_var.get().strip(),
            "backup_enabled": self.backup_on.get(),
            "recursive": self.recursive.get(),
            "resume": self.resume.get(),
            "overwrite_source": self.overwrite.get(),
            "max_workers": int(self.workers.get()),
            "timeout_seconds": int(self.timeout.get()),
        }

    def _on_run(self):
        if self.worker and self.worker.is_alive():
            return
        if not self.input_var.get().strip():
            messagebox.showwarning(self._t("title"), self._t("warn_input"))
            return
        if not Path(self.input_var.get().strip()).exists():
            messagebox.showerror(self._t("title"), self._t("err_input_missing"))
            return
        self._save_state()
        self.cancel_event.clear()
        self.log.delete("1.0", "end")
        self.run_btn.config(state="disabled")
        self.stop_btn.config(state="normal")
        self._set_status("st_running")

        module_id = self._module_id()
        overrides = self._overrides()
        dry = self.dry_run.get()

        def work():
            try:
                cfg = load_config(None, overrides)
                module = modules.get(module_id)
                handler = _QueueHandler(self.queue)
                orch = Orchestrator(cfg, module, log_handlers=[handler], cancel_event=self.cancel_event)
                orch.run(dry_run=dry)
            except Exception as e:  # noqa: BLE001
                self.queue.put(f"[ERROR] {e}")
            finally:
                self.queue.put(_DONE)

        self.worker = threading.Thread(target=work, daemon=True)
        self.worker.start()

    def _on_stop(self):
        self.cancel_event.set()
        self._set_status("st_stopping")
        self.stop_btn.config(state="disabled")

    def _on_doctor(self):
        exe = accore.find_accoreconsole(self.exe_var.get().strip() or None)
        self._append(self._t("doctor_head"))
        if exe:
            self._append(self._t("doctor_exe", exe=exe))
            self._append(self._t("doctor_ver", ver=accore.detect_version(exe)))
        else:
            self._append(self._t("doctor_notfound"))
        for dkey, var in (("d_input", self.input_var), ("d_output", self.output_var), ("d_backup", self.backup_var)):
            v = var.get().strip()
            ok = "✓" if (v and Path(v).exists()) else "×"
            self._append(self._t("doctor_dir", name=self._t(dkey), path=v or "-", ok=ok))

    def _on_reset(self):
        mid = self._module_id()
        cfg = load_config(None, self._overrides())
        ResumeState(cfg.log_path, mid).clear()
        self._append(self._t("reset_done", mid=mid))

    def _on_edit_config(self):
        m = modules.get(self._module_id())
        if not m.config_name:
            messagebox.showinfo(self._t("title"), self._t("info_no_config"))
            return
        path = PROJECT_ROOT / "config" / f"{m.config_name}.json"
        try:
            os.startfile(str(path))  # type: ignore[attr-defined]
        except Exception as e:  # noqa: BLE001
            messagebox.showerror(self._t("title"), self._t("err_open", path=path, err=e))

    def _on_open_output(self):
        d = self.output_var.get().strip()
        if d and Path(d).exists():
            os.startfile(d)  # type: ignore[attr-defined]
        else:
            messagebox.showinfo(self._t("title"), self._t("info_no_output"))

    def _on_help(self):
        win = tk.Toplevel(self.root)
        win.title(self._t("help"))
        win.geometry("640x460")
        txt = tk.Text(win, wrap="word", padx=10, pady=10)
        txt.pack(fill="both", expand=True)
        txt.insert("1.0", HELP_TEXT.get(self.lang, HELP_TEXT["en"]))
        txt.config(state="disabled")

    # -------------------------------------------------------------- poll
    def _poll(self):
        try:
            while True:
                item = self.queue.get_nowait()
                if item is _DONE:
                    self._on_done()
                else:
                    self._append(item)
        except queue.Empty:
            pass
        self.root.after(120, self._poll)

    def _append(self, line: str):
        self.log.insert("end", line + "\n")
        self.log.see("end")

    def _on_done(self):
        self.run_btn.config(state="normal")
        self.stop_btn.config(state="disabled")
        self._set_status("st_done")

    # -------------------------------------------------------------- state
    def _load_state(self):
        cfg = load_config()
        # Defaults from config; the UI can override per run.
        self.input_var.set(str(cfg.input_path))
        self.output_var.set(str(cfg.output_path))
        self.backup_var.set(str(cfg.backup_path))
        self.exe_var.set(cfg.accoreconsole_path)
        if _STATE_FILE.exists():
            try:
                st = json.loads(_STATE_FILE.read_text(encoding="utf-8"))
            except Exception:  # noqa: BLE001
                return
            lang = st.get("lang", "en")
            if lang in TR:
                self.lang = lang
                for code, name in LANGS:
                    if code == lang:
                        self.lang_var.set(name)
            self.input_var.set(st.get("input", self.input_var.get()))
            self.output_var.set(st.get("output", self.output_var.get()))
            self.backup_var.set(st.get("backup", self.backup_var.get()))
            self.exe_var.set(st.get("exe", self.exe_var.get()))
            mid = st.get("module")
            if mid:
                self.module_var.set(f"{mid} - x")  # _populate_modules reselects by id
            self.backup_on.set(st.get("backup_on", True))
            self.recursive.set(st.get("recursive", True))
            self.resume.set(st.get("resume", True))
            self.overwrite.set(st.get("overwrite", False))
            self.workers.set(st.get("workers", 1))
            self.timeout.set(st.get("timeout", 600))

    def _save_state(self):
        st = {
            "lang": self.lang,
            "module": self._module_id(),
            "input": self.input_var.get().strip(),
            "output": self.output_var.get().strip(),
            "backup": self.backup_var.get().strip(),
            "exe": self.exe_var.get().strip(),
            "backup_on": self.backup_on.get(),
            "recursive": self.recursive.get(),
            "resume": self.resume.get(),
            "overwrite": self.overwrite.get(),
            "workers": int(self.workers.get()),
            "timeout": int(self.timeout.get()),
        }
        try:
            _STATE_FILE.write_text(json.dumps(st, ensure_ascii=False, indent=2), encoding="utf-8")
        except Exception:  # noqa: BLE001
            pass

    def _on_close(self):
        self._save_state()
        self.root.destroy()


def main():
    root = tk.Tk()
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
