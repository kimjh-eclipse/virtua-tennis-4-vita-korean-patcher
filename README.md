# Virtua Tennis 4 Vita 한국어 패처

**PS Vita 미국판 PCSE00003 1.00**을 위한 한국어 미리보기 패치입니다. v0.2.1에서는 월드 투어 이동권과 회복권, 코치 안내, 부상·휴식 결과, 시즌 결과를 손봤습니다. 로딩 팁, 플레이 스타일 안내, 네트워크 문구와 카드 이미지도 보완했습니다. 지도 배경의 지명과 일부 그래픽에는 영어가 남아 있습니다.

## Windows 단독 패처

1. [GitHub 릴리스](https://github.com/kimjh-eclipse/virtua-tennis-4-vita-korean-patcher/releases/tag/v0.2.1)에서 `VT4-Vita-Korean-Patcher-v0.2.1-Windows-x64.exe`를 받습니다.
2. 게임을 저장하고 Vita3K를 종료합니다.
3. 패처에서 설치된 `ux0/app/PCSE00003/resource/resource.bin`을 선택하고 **한국어 적용**을 누릅니다. 패처에 델타가 들어 있어 원본 파일만으로 오프라인 적용이 가능합니다.
4. 적용 완료 메시지가 뜨면 Vita3K에서 게임을 실행합니다. Vita3K 시스템 언어는 영어로 설정합니다.

기본 데이터 폴더는 Windows의 `%APPDATA%\Vita3K\Vita3K`입니다. Vita3K에서 데이터 폴더를 따로 지정했다면 해당 폴더에서 `ux0`를 찾으세요. 작업 공간과 원본 백업에 약 2.5 GB 이상의 여유 공간이 필요합니다.

## xdelta 파일

xdelta3이나 xdeltaUI로 직접 적용하려면 릴리스의 `PCSE00003-1.00-ko.xdelta`를 받습니다. 원본으로 설치된 미국판 1.00의 `resource.bin`을 선택하고, 출력 파일을 별도로 생성한 뒤 원본을 백업하고 교체하세요.

```powershell
xdelta3 -d -s resource.bin PCSE00003-1.00-ko.xdelta resource.ko.bin
```

배포용 델타에는 원본과 한글 적용본 사이의 변경분이 들어 있습니다. 패처는 원본, 내장 델타, 적용 결과를 SHA-256으로 검증합니다.

## 원본 복구

Vita3K를 종료합니다. 게임의 `resource` 폴더에서 `resource.bin.pre-korean`을 복사하고, 복사본을 `resource.bin`으로 바꾸어 덮어씁니다.

## 소스에서 빌드

Windows 및 Python 3.11 이상에서 실행합니다.

```powershell
python -m pip install -r requirements-build.txt
python -m PyInstaller --clean --onefile --windowed --name VT4-Vita-Korean-Patcher-v0.2.1-Windows-x64 --add-data "PCSE00003-1.00-ko.xdelta:." --add-data "OFL-NotoSansKR.txt:." --add-data "LICENSE:." patcher.py
```

명령줄에서 별도 리소스를 생성하려면 다음처럼 사용합니다.

```powershell
python patcher.py --resource "원본 resource.bin" --build-to "resource.ko.bin"
```

## 출처

- 번역 작업에는 PC판 한글패치 v1.0을 참고했습니다. [PC판 한글 패치 자료실](https://zxcv3428.tistory.com/476)
- 한글 글리프는 Noto Sans KR을 사용했습니다. 글꼴 고지는 `OFL-NotoSansKR.txt`에서 확인할 수 있습니다. [Noto Sans KR 원본](https://github.com/google/fonts/tree/4efc2774c63917927efe769ca845def6bd6debae/ofl/notosanskr)
- 변경분을 적용하는 코드는 VCDIFF 기본 형식을 사용합니다. [RFC 3284](https://datatracker.ietf.org/doc/html/rfc3284)
- 설치와 테스트는 Vita3K Windows에서 진행했습니다. [Vita3K](https://vita3k.org/)
