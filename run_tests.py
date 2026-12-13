"""一键运行「发布商品」接口自动化测试。

流程：检查依赖 → 启动 Django 服务 → 等待端口就绪 → 执行 pytest → 关闭服务 → 打印报告路径。

用法（在工程根目录执行）：
    .venv\\Scripts\\python.exe run_tests.py
    .venv\\Scripts\\python.exe run_tests.py -k TC01
    .venv\\Scripts\\python.exe run_tests.py -q

真实业务数据对照套件（默认不进主套件）：
    .venv\\Scripts\\python.exe run_tests.py tests_realdata/ --html=reports/realdata-report.html

脚本退出码与 pytest 一致：0 为全部通过，1 为存在失败用例，2 为环境错误。
默认主套件预期 4 passed（退出码 0）；对照套件因业务数据缺失预期为失败，
两类结果的说明见 tests/README.md。
"""
from __future__ import annotations

import os
import socket
import subprocess
import sys
import time
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent
REPORT_DIR = ROOT / "reports"
VENV_PY = ROOT / ".venv" / "Scripts" / "python.exe"
PY = str(VENV_PY if VENV_PY.exists() else Path(sys.executable))
# 与 tests/conftest.py 保持一致：设置 PYTEST_BASE_URL 时按同一地址启动服务
_TARGET = urlparse(os.getenv("PYTEST_BASE_URL", "http://127.0.0.1:8000"))
HOST = _TARGET.hostname or "127.0.0.1"
PORT = _TARGET.port or 8000


def port_in_use() -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(0.5)
        return sock.connect_ex((HOST, PORT)) == 0


def report_path_from_args(args) -> Path:
    """支持通过命令行 --html 指定报告路径（对照套件会另写一份报告）。"""
    for i, arg in enumerate(args):
        if arg.startswith("--html="):
            raw = arg.split("=", 1)[1]
        elif arg == "--html" and i + 1 < len(args):
            raw = args[i + 1]
        else:
            continue
        path = Path(raw)
        return path if path.is_absolute() else ROOT / path
    return REPORT_DIR / "report.html"


def deps_ready() -> bool:
    return subprocess.call(
        [PY, "-c", "import pytest, requests, pytest_html"],
        cwd=str(ROOT),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    ) == 0


def wait_until_ready(proc, timeout: int = 30) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        if proc.poll() is not None:
            return False
        if port_in_use():
            return True
        time.sleep(0.5)
    return False


def main() -> int:
    # 子进程 pytest 会直接写同一终端，行缓冲可保证步骤提示按实际顺序显示
    try:
        sys.stdout.reconfigure(line_buffering=True)
    except (AttributeError, ValueError):
        pass
    REPORT_DIR.mkdir(exist_ok=True)

    if not deps_ready():
        print("缺少测试依赖，请先执行：")
        print(f'  "{PY}" -m pip install -r requirements-test.txt')
        return 2

    server = None
    server_log = None
    if port_in_use():
        print(f"[1/3] 检测到 {HOST}:{PORT} 已有服务，直接复用。")
        print("      该服务由你自行启动，本脚本不会关闭它。")
        print("      若它不是本项目，请先关闭后重新运行本脚本。")
    else:
        print(f"[1/3] 启动 Django 服务 {HOST}:{PORT} ...")
        server_log = open(REPORT_DIR / "server.log", "w", encoding="utf-8")
        server = subprocess.Popen(
            [PY, "manage.py", "runserver", f"{HOST}:{PORT}", "--noreload"],
            cwd=str(ROOT),
            stdout=server_log,
            stderr=subprocess.STDOUT,
        )
        if not wait_until_ready(server):
            print("      服务启动超时或提前退出，请查看 reports/server.log。")
            server.terminate()
            server_log.close()
            return 2
        print("      服务已就绪。")

    print("[2/3] 执行 pytest ...")
    try:
        rc = subprocess.call([PY, "-m", "pytest", *sys.argv[1:]], cwd=str(ROOT))
    finally:
        if server is not None:
            print("[3/3] 关闭 Django 服务 ...")
            server.terminate()
            try:
                server.wait(timeout=10)
            except subprocess.TimeoutExpired:
                server.kill()
            server_log.close()

    print()
    print(f"测试报告：{report_path_from_args(sys.argv[1:])}")
    if rc == 0:
        print("说明：本次用例全部通过，报告已生成。")
    elif rc == 1:
        print("说明：存在失败用例，报告明细附有请求与响应；归因见 tests/README.md。")
    else:
        print("说明：环境错误（退出码 2），请检查服务地址与 reports/server.log。")
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
