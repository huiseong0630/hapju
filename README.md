# 합주언제

밴드 합주 일정, 곡, 셋리스트 앱. https://hapjuwhen.web.app

## 같이 만드는 순서

1. `main`에서 새 브랜치를 만들어 고친다. `main`에 바로 올리지 않는다.
2. `bash tests/run.sh`로 테스트한다.
3. PR을 보낸다. 다른 사람이 보고 합친다.

`main`에 합쳐지면 1분쯤 뒤에 진짜 앱이 바뀐다. 시작 전에 최신 `main`을 받고, 무엇을 고칠지 Issues에 적어서 겹치지 않게 한다.

## 어디에 뭐가 있나

| 파일 | 내용 |
|---|---|
| `index.html` | 앱 전체. 모양(CSS), 화면(`V`), 입력 창(`X`), 버튼(`A`)이 다 여기 있다 |
| `db/` | 서버(Supabase) 변경 기록. 번호 순서대로 |
| `functions/kakao/` | 카카오 로그인 서버 함수 |
| `tests/` | 테스트. 가짜 서버라서 진짜 데이터는 안 건드린다 |
| `.github/workflows/deploy.yml` | 자동 배포 |

테스트 준비(처음 한 번):

    cd tests && npm install && pip install playwright && playwright install chromium

하나만 돌리기: `bash tests/run.sh kind`. 눈으로 보기: `cd tests && node server.mjs`를 켜고 http://localhost:8123 (먼저 구경하기). 화면 캡처는 `tests/shots/`에 생긴다.

## 지킬 것

- 이 저장소는 전체 공개다. 비밀 키, 멤버 이름이나 이메일, 초대 링크를 올리지 않는다. 앱 안의 `sb_publishable_` 키는 공개해도 되는 키다.
- 서버를 바꿔야 하면 `db/`에 다음 번호로 SQL 파일을 추가하고 `tests/server.mjs`에도 넣는다. 진짜 서버에는 희성이 적용한다. 적용한 다음에 합친다.
- 하위 팀이 없는 밴드 전체의 id는 `all`, 두 팀이 같이 하면 `팀1+팀2`다.
- 화면 글은 짧은 해요체로 쓴다. 다크 모드와 320px 폭에서도 본다.
