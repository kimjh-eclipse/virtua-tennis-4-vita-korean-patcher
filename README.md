# Virtua Tennis 4 Vita 한국어 패처

**PS Vita 미국판 PCSE00003 1.00**을 Vita3K에서 한국어로 즐길 수 있도록 리소스를 생성하는 Windows용 패처입니다. 0.1.0은 미리보기 릴리스입니다. 메인 메뉴, 월드 투어, 대회와 시즌 지도, 일부 미니게임과 안내 문구에 한국어가 적용됩니다. 일부 문구와 이미지에는 영어가 남아 있습니다.

## 적용

1. [GitHub 릴리스](https://github.com/kimjh-eclipse/virtua-tennis-4-vita-korean-patcher/releases/tag/v0.1.0)에서 Windows용 ZIP을 받아 압축을 풉니다.
2. [PC판 한글 패치 자료실](https://zxcv3428.tistory.com/476)에서 Virtua Tennis 4 **한글패치 v1.0 ZIP**을 받습니다. 이 파일은 압축된 상태로 사용합니다.
3. 게임을 저장하고 Vita3K를 종료합니다. `VT4-Vita-Korean-Patcher.exe`를 실행합니다.
4. Vita3K에 설치된 `ux0/app/PCSE00003/resource/resource.bin`과 2단계에서 받은 ZIP을 선택한 뒤 **한국어 적용**을 누릅니다.
5. 적용 완료 메시지가 뜨면 Vita3K에서 게임을 실행합니다. Vita3K 시스템 언어를 영어로 설정하면 한국어를 표시합니다.

기본 데이터 폴더는 Windows의 `%APPDATA%\Vita3K\Vita3K`입니다. Vita3K에서 데이터 폴더를 따로 지정했다면 해당 폴더에서 `ux0`를 찾으세요. 작업 공간과 원본 백업에 약 2.5 GB 이상의 여유 공간이 필요합니다.

## 원본 복구

Vita3K를 종료합니다. 게임의 `resource` 폴더에서 `resource.bin.pre-korean`을 복사하고, 복사본을 `resource.bin`으로 바꾸어 덮어씁니다.

## 소스에서 빌드

Windows 및 Python 3.11 이상에서 실행합니다.

```powershell
python -m pip install -r requirements-build.txt
python -m PyInstaller --clean --onefile --windowed --name VT4-Vita-Korean-Patcher --add-data "translations.tsv:." patcher.py
```

명령줄에서 별도 리소스를 생성하려면 다음처럼 사용합니다.

```powershell
python patcher.py --resource "원본 resource.bin" --reference "PC판 한글패치v1.0.zip" --build-to "resource.ko.bin"
```

패처는 SHA-256으로 입력 파일을 검증한 뒤, 원본 Vita 리소스와 참조 ZIP을 읽어 사용자의 컴퓨터에서 새 리소스를 생성합니다. `translations.tsv`에는 이 프로젝트에서 추가로 고친 문구와 원문 식별용 SHA-256이 들어 있습니다.

## 출처

- 이식에 사용한 번역 자료와 Noto Sans KR은 PC판 한글패치 v1.0 ZIP에서 읽습니다. 글꼴 고지와 SIL Open Font License는 참조 ZIP 안의 `VT4_KoreanFont_LICENSE.txt`에 있습니다. [PC판 한글 패치 자료실](https://zxcv3428.tistory.com/476)
- 설치와 테스트는 Vita3K Windows에서 진행했습니다. [Vita3K](https://vita3k.org/)
