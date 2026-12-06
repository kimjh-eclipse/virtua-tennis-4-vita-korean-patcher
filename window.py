"""Windows patcher interface."""

import os
import queue
import threading
import tkinter as tk
import webbrowser
from pathlib import Path
from tkinter import filedialog, ttk


def open_window(install, version, reference_page):
    root = tk.Tk()
    root.title(f"Virtua Tennis 4 Vita 한국어 패처 {version}")
    root.option_add("*Font", ("맑은 고딕", 10))
    root.minsize(640, 320)
    root.geometry("720x340")
    root.columnconfigure(0, weight=1)
    main = ttk.Frame(root, padding=(24, 20))
    main.grid(sticky="nsew")
    main.columnconfigure(0, weight=1)

    resource = tk.StringVar()
    ref = tk.StringVar()
    status = tk.StringVar(value="Vita3K를 종료한 뒤 적용하세요.")
    running = False
    events = queue.Queue()

    appdata = os.environ.get("APPDATA")
    if appdata:
        default = (
            Path(appdata) / "Vita3K/Vita3K/ux0/app/PCSE00003/resource/resource.bin"
        )
        if default.is_file():
            resource.set(str(default))

    def choose(target, title, patterns):
        file = filedialog.askopenfilename(parent=root, title=title, filetypes=patterns)
        if file:
            target.set(file)

    def field(row, label, value, patterns):
        ttk.Label(main, text=label).grid(row=row, column=0, sticky="w", pady=(14, 4))
        ttk.Entry(main, textvariable=value).grid(row=row + 1, column=0, sticky="ew")
        ttk.Button(
            main, text="찾아보기", command=lambda: choose(value, label, patterns)
        ).grid(row=row + 1, column=1, padx=(8, 0), sticky="ew")

    def update_status():
        nonlocal running
        try:
            while True:
                event, message = events.get_nowait()
                status.set(message)
                if event != "progress":
                    running = False
                    apply_button.state(["!disabled"])
        except queue.Empty:
            pass
        root.after(100, update_status)

    def apply():
        nonlocal running
        if not resource.get().strip() or not ref.get().strip():
            status.set("게임의 리소스 파일과 PC판 참조 ZIP을 모두 선택하세요.")
            return
        game, reference = resource.get().strip(), ref.get().strip()
        running = True
        apply_button.state(["disabled"])
        status.set("원본 파일과 참조 ZIP을 확인하고 있습니다…")

        def worker():
            try:
                install(game, reference, report=lambda s: events.put(("progress", s)))
            except FileNotFoundError:
                events.put(
                    ("error", "선택한 파일을 찾을 수 없습니다. 경로를 확인하세요.")
                )
            except Exception as error:
                events.put(("error", str(error) or "패치 생성에 실패했습니다."))
            else:
                events.put(
                    (
                        "complete",
                        "한국어 패치를 적용했습니다. Vita3K에서 게임을 실행하세요.",
                    )
                )

        threading.Thread(target=worker, name="vt4-patch-worker", daemon=True).start()

    def close():
        if running:
            status.set("파일 적용이 끝난 뒤 창을 닫을 수 있습니다.")
        else:
            root.destroy()

    ttk.Label(main, text="Virtua Tennis 4", font=("맑은 고딕", 19, "bold")).grid(
        row=0, column=0, sticky="w"
    )
    ttk.Label(main, text="PS Vita 미국판 PCSE00003 · 1.00").grid(
        row=1, column=0, sticky="w", pady=(2, 0)
    )
    field(
        2, "Vita3K에 설치된 resource.bin", resource, [("게임 리소스", "resource.bin")]
    )
    field(4, "PC판 한글 패치 v1.0 참조 ZIP", ref, [("ZIP 파일", "*.zip")])
    ttk.Button(
        main,
        text="참조 ZIP 안내 페이지",
        command=lambda: webbrowser.open(reference_page),
    ).grid(row=6, column=0, sticky="w", pady=(12, 0))
    apply_button = ttk.Button(main, text="한국어 적용", command=apply)
    apply_button.grid(row=6, column=1, sticky="ew", pady=(12, 0))
    ttk.Label(main, textvariable=status, wraplength=660, justify="left").grid(
        row=7, column=0, columnspan=2, sticky="w", pady=(14, 8)
    )
    root.protocol("WM_DELETE_WINDOW", close)
    root.after(100, update_status)
    root.mainloop()
