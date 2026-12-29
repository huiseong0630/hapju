# 합주언제

밴드 합주 일정, 곡, 셋리스트 앱. https://hapjuwhen.web.app

## 같이 만드는 순서

1. `main`에서 새 브랜치를 만들어 고친다. `main`에 바로 올리지 않는다.
2. PR을 보낸다. 테스트가 저절로 돌고, 그 PR만 볼 수 있는 테스트 주소가 댓글로 달린다.
3. 테스트가 초록색이고 테스트 주소에서 괜찮으면 다른 사람이 보고 합친다.

| | 주소 | 언제 바뀌나 | 데이터 |
|---|---|---|---|
| 진짜 앱 | https://hapjuwhen.web.app | `main`에 합쳐질 때 | 진짜 |
| PR 테스트 | https://huiseong0630.github.io/hapju/pr-번호/ | PR에 올릴 때마다 | 가짜 |
| 같이 보는 테스트 | https://huiseong0630.github.io/hapju/test/ | `test` 브랜치에 올릴 때 | 가짜 |

테스트 주소는 브라우저 안에서만 돈다. 가짜 계정으로 들어가고, 적은 건 그 기기에만 남는다. 다른 사람 역할은 위쪽 "사람 바꾸기"로 해 본다. `db/`의 새 SQL도 여기서는 저절로 적용된다. 실시간 반영, 사진 올리기, 진짜 로그인은 여기서 확인할 수 없다.

`main`에 합쳐지면 1분쯤 뒤에 진짜 앱이 바뀐다. 시작 전에 최신 `main`을 받고, 무엇을 고칠지 Issues에 적어서 겹치지 않게 한다.

## 어디에 뭐가 있나

| 파일 | 내용 |
|---|---|
| `index.html` | 앱 전체. 모양(CSS), 화면(`V`), 입력 창(`X`), 버튼(`A`)이 다 여기 있다 |
| `db/` | 서버(Supabase) 변경 기록. 번호 순서대로 |
| `functions/kakao/` | 카카오 로그인 서버 함수 |
| `tests/` | 테스트. 가짜 서버라서 진짜 데이터는 안 건드린다 |
| `tests/site/` | 테스트 주소용 앱 만드는 코드 |
| `.github/workflows/deploy.yml` | 진짜 앱 배포 |
| `.github/workflows/test.yml` | 테스트와 테스트 주소 |

테스트 준비(처음 한 번):

    cd tests && npm install && pip install playwright && playwright install chromium

하나만 돌리기: `bash tests/run.sh kind`. 눈으로 보기: `cd tests && node server.mjs`를 켜고 http://localhost:8123 (먼저 구경하기). 화면 캡처는 `tests/shots/`에 생긴다.

## 지킬 것

- 이 저장소는 전체 공개다. 비밀 키, 멤버 이름이나 이메일, 초대 링크를 올리지 않는다. 앱 안의 `sb_publishable_` 키는 공개해도 되는 키다.
- 서버를 바꿔야 하면 `db/`에 다음 번호로 SQL 파일을 추가하고 `tests/server.mjs`에도 넣는다. 진짜 서버에는 희성이 적용한다. 적용한 다음에 합친다.
- 하위 팀이 없는 밴드 전체의 id는 `all`, 두 팀이 같이 하면 `팀1+팀2`다.
- 화면 글은 짧은 해요체로 쓴다. 다크 모드와 320px 폭에서도 본다.

## 안드로이드 앱

`android/`는 https://hapjuwhen.web.app 을 크롬으로 전체 화면에 띄우는 껍데기다(TWA). `main`에 합치면 앱 안 화면도 같이 바뀌어서, 아이콘이나 앱 이름을 바꿀 때만 APK를 다시 만든다.

- 서명 키와 비밀번호는 저장소에 올리지 않는다. 희성이 갖고 있다. `android/key.properties`에 `file`, `storePassword`, `alias`를 적고 `cd android && gradle assembleRelease`로 빌드한다. 다시 만들 때는 `versionCode`를 1 올린다.
- `assetlinks.json`은 이 앱이 우리 앱이라는 확인이다. 지우면 앱 위에 주소창이 생긴다.

## 알림 (웹 푸시)

일정이나 공지가 바뀌면 DB 트리거가 `push_out`에 담고, 1분마다 서버 함수 `push`가 꺼내 보낸다. 공개 열쇠가 없으면(`hj_push_pub`이 비어 있으면) 앱은 알림 메뉴를 숨긴다.

처음 켜는 순서: `db/012_push.sql` 적용, `functions/push` 배포(JWT 확인 끔), 함수를 한 번 불러 열쇠 만들기, `db/013_push_cron.sql`과 `db/014_board_more.sql`, `db/015_fixes.sql`, `db/016_gig_guests.sql` 적용, 앱 배포.

## 글꼴

`paperlogy-*-a`는 화면 문구와 흔한 이름에 쓰는 글자, `-b`는 나머지다. `-b`는 그 글자가 화면에 나올 때만 받는다. 문구를 많이 바꿨으면 `python3 tests/fonts/split.py`로 다시 나눈다.
