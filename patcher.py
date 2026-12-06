"""Build or install the Windows Vita3K Korean localization."""

import argparse
import csv
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from zipfile import ZipFile

from localize import rebuild


VERSION = "0.1.0"
TITLE_ID = "PCSE00003"
ORIGINAL_SHA256 = "71d73358d81e61707085d54c5e0a8bbd462f01855856ad5dcfd67789f923d5ec"
REFERENCE_SHA256 = "55feb2e84739dfd997d55e44998a71b7d1b247bb4fe3081f02b30e9614fffd58"
KNOWN_PATCHES = {
    "a5f67c1ea316affd2bc622b75e049a301937db62670b612f9d30500cdabb9351",
    "b8d262b1e1de2006d6b77f133ed7a71185e3d7e80637914dda7b3fc63eadb89",
    "9a032298b3a49b2898576adf03710c38dd39226f03acabe1cf625b6e813bb33d",
    "4f1f4f7ad516e42e1924d82e2736c1c73e9d203d0a7bc1eabbfb71bd3ee31092",
}
REFERENCE_PAGE = "https://zxcv3428.tistory.com/476"
DATA_DIR = Path(__file__).resolve().parent


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def checked_file(path):
    path = Path(path).resolve(strict=True)
    if not path.is_file():
        raise ValueError(f"파일을 선택하세요. {path}")
    return path


def check_reference(path):
    path = checked_file(path)
    if sha256(path) != REFERENCE_SHA256:
        raise ValueError(
            "PC판 한글 패치 v1.0 ZIP이 필요합니다. 안내 페이지에서 받은 ZIP을 선택하세요."
        )
    return path


def render_archive(source, reference, target):
    with (DATA_DIR / "translations.tsv").open(encoding="utf-8", newline="") as stream:
        overrides = {
            row["source_sha256"]: row["korean"].encode("utf-8")
            for row in csv.DictReader(stream, delimiter="\t")
        }
    with ZipFile(reference) as archive:
        rebuild(source, target, archive, overrides)
    return sha256(target)


def vita_is_running():
    if sys.platform != "win32":
        return False
    tasklist = (
        Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32" / "tasklist.exe"
    )
    result = subprocess.run(
        [str(tasklist), "/FI", "IMAGENAME eq Vita3K.exe", "/FO", "CSV", "/NH"],
        capture_output=True,
        check=True,
        creationflags=subprocess.CREATE_NO_WINDOW,
    )
    return b'"vita3k.exe"' in result.stdout.lower()


def install(resource, reference, *, report=None):
    """Atomically install the generated archive and preserve the original."""
    resource = checked_file(resource)
    if resource.name.casefold() != "resource.bin":
        raise ValueError("Vita3K에 설치된 게임의 resource.bin을 선택하세요.")
    if vita_is_running():
        raise ValueError("게임을 저장하고 Vita3K를 종료한 뒤 다시 시도하세요.")
    reference = check_reference(reference)
    backup = resource.with_name("resource.bin.pre-korean")
    live_hash = sha256(resource)
    original = resource if live_hash == ORIGINAL_SHA256 else backup
    if original == backup:
        if live_hash not in KNOWN_PATCHES or not backup.is_file():
            raise ValueError("지원 버전은 미국판 PCSE00003 1.00 원본입니다.")
    if backup.exists() and (not backup.is_file() or sha256(backup) != ORIGINAL_SHA256):
        raise ValueError("기존 원본 백업의 내용이 다릅니다. 백업 파일을 확인하세요.")
    if report:
        report("한국어 리소스를 생성하고 있습니다…")
    with tempfile.TemporaryDirectory(
        prefix=".vt4-patch-", dir=resource.parent
    ) as workspace:
        workspace = Path(workspace)
        staged = workspace / "resource.bin"
        result_hash = render_archive(original, reference, staged)
        if result_hash == live_hash:
            return result_hash
        if vita_is_running() or sha256(resource) != live_hash:
            raise ValueError(
                "작업 중 Vita3K 또는 리소스 파일이 변경됐습니다. 종료 후 다시 시도하세요."
            )
        if not backup.exists():
            # Keep a complete copy ready before changing the live path.
            safe_copy = workspace / backup.name
            shutil.copyfile(resource, safe_copy)
            if sha256(safe_copy) != ORIGINAL_SHA256:
                raise ValueError("작업 중 원본 리소스 파일이 변경됐습니다.")
            if sys.platform == "win32":
                safe_copy.rename(backup)
            else:
                os.link(safe_copy, backup)
        os.replace(staged, resource)
    return result_hash


def build_to(resource, reference, output):
    source = checked_file(resource)
    if sha256(source) != ORIGINAL_SHA256:
        raise ValueError("미국판 PCSE00003 1.00의 원본 resource.bin이 필요합니다.")
    reference = check_reference(reference)
    output = Path(output).resolve()
    if output.exists():
        raise FileExistsError(output)
    with tempfile.TemporaryDirectory(
        prefix=".vt4-build-", dir=output.parent
    ) as workspace:
        staged = Path(workspace) / "resource.bin"
        digest = render_archive(source, reference, staged)
        if sys.platform == "win32":
            staged.rename(output)
        else:
            os.link(staged, output)
    return digest


def cli(argv):
    parser = argparse.ArgumentParser(description="Virtua Tennis 4 Vita 한국어 패처")
    parser.add_argument("--resource", type=Path, required=True)
    parser.add_argument("--reference", type=Path, required=True)
    parser.add_argument("--build-to", type=Path)
    parser.add_argument("--report", type=Path)
    args = parser.parse_args(argv)
    try:
        digest = (
            build_to(args.resource, args.reference, args.build_to)
            if args.build_to
            else install(args.resource, args.reference)
        )
        result = {"ok": True, "sha256": digest}
    except (
        OSError,
        ValueError,
        AssertionError,
        subprocess.CalledProcessError,
    ) as error:
        result = {"ok": False, "error": str(error) or type(error).__name__}
    message = json.dumps(result, ensure_ascii=False)
    if args.report:
        args.report.write_text(message + "\n", encoding="utf-8")
    if sys.stdout is not None:
        print(message)
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    if len(sys.argv) > 1:
        raise SystemExit(cli(sys.argv[1:]))
    from window import open_window

    open_window(install, VERSION, REFERENCE_PAGE)
