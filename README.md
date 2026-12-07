# 국내 섹터·테마 ETF 성과 모니터

국내 섹터·테마 ETF 40개와 KOSPI·KOSDAQ의 5일·10일·20일·3개월·6개월·1년 수익률, 누적 수익률 추이, ATR 대비 성과를 보여주는 정적 웹페이지입니다. GitHub Pages로 누구나 로그인 없이 볼 수 있고, GitHub Actions가 평일 하루 세 번 데이터를 갱신합니다.

## 구성

| 파일 | 역할 |
|---|---|
| `index.html` | 페이지 (d3로 차트를 그림, `data/*.json`을 읽음) |
| `etfs.json` | 종목 목록: 구분(섹터/테마/BM), 카테고리, 이름, 유형, 종목코드 |
| `scripts/build.py` | 네이버 금융 일봉을 받아 수익률을 계산하고 `data/`를 다시 씀 (표준 라이브러리만 사용) |
| `.github/workflows/update.yml` | 평일 한국시간 10:00·14:00·15:30에 `build.py` 실행 후 바뀐 데이터를 커밋 |
| `data/` | `returns.json`(기간별 수익률), `prices.json`(일별 종가), `hl.json`(일별 고가·저가), `meta.json`(갱신 시각) |

## 처음 설정

1. GitHub에서 새 저장소를 만들고(공개 저장소여야 무료 GitHub Pages 사용 가능) 이 폴더 내용을 그대로 올립니다.
2. 저장소 **Settings → Pages**에서 Source를 **Deploy from a branch**, Branch를 **main / (root)**로 저장합니다. 1~2분 뒤 `https://<계정>.github.io/<저장소>/`에서 열립니다.
3. **Settings → Actions → General → Workflow permissions**를 **Read and write permissions**로 바꿉니다(데이터 커밋에 필요).
4. **Actions** 탭 → *Update ETF data* → **Run workflow**로 한 번 수동 실행해 데이터가 갱신되는지 확인합니다.

## 계산 규칙

- 5·10·20일: 거래일 기준. 3·6개월·1년: 91·182·365일 전 이전 마지막 종가 기준.
- ATR%: True Range(고가−저가, |고가−전일종가|, |저가−전일종가| 중 최대) ÷ 전일 종가. 기간 ATR%는 기간 평균, ATR14는 와일더 14일 평활.
- 수익/ATR = 기간 수익률 ÷ (기간 ATR% × √거래일수).
- 장중 실행 때는 그 시점 현재가가 당일 값으로 들어가고, 다음 실행 때 확정 종가로 바뀝니다.

## 종목 바꾸기

`etfs.json`에 항목을 추가·삭제한 뒤 커밋하고 Actions를 수동 실행하면 됩니다.

## 주의

- GitHub Actions 예약 실행은 몇 분에서 수십 분 늦어질 수 있고, 60일간 저장소 활동이 없으면 예약이 멈출 수 있습니다(데이터 커밋이 활동으로 잡히므로 보통은 계속 돕니다).
- 받지 못한 종목은 직전 값을 그대로 두고 `meta.json`의 `failed`에 기록합니다. 20% 넘게 실패하면 그 회차는 아무것도 바꾸지 않습니다.
- 투자 권유가 아닌 참고용 자료입니다.
