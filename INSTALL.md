# On 문서 설치

길은 셋입니다 — ① 내 PC 판(npm 꾸러미 `on-munseo-local` — 문서가 이 컴퓨터 밖으로 안 감) · ② 법령 짝 주소(도구에 넣은 낱말·글만 서버로) · ③ 서버 판(설치할 프로그램 없이 주소 하나 — 공개 문서용). 길마다 한 줄은 [README 의 설치 안내](README.md#설치-안내사람ai-공통)에 있습니다.

**가장 쉬운 길:** 쓰는 AI 도구(Claude Code 등)에 이렇게 말하세요.

> https://github.com/on-munseo/on-munseo.github.io 의 On 문서를 설치해 줘

AI 는 이 저장소의 [llms-install.md](llms-install.md)를 읽고 순서대로 붙입니다.

1. **등록은 AI 가 한 번** — 사용자 범위로 등록해 두면 그 뒤 모든 새 대화에서 계속 씁니다.
2. **활성화는 내가 한 번** — 등록한 그 대화에는 도구가 아직 붙지 않습니다. Claude Code 터미널은 `/exit` 뒤 `claude` 를 다시, VS Code 는 새 대화를 열거나 창을 다시 불러오고(명령 팔레트 「Developer: Reload Window」), Claude 데스크톱·웹·챗GPT 는 커넥터에서 「연결」을 누릅니다.
3. **열쇠가 없으면 로그인은 건너뛰고 손님으로 바로** 씁니다. 손님도 한글 공문서 만들기·글 꺼내기·결재 전 점검을 바로 씁니다.

한글 보고서·계획서·결과보고서·보도자료는 **공문서 쓰기(`on_write_gov`)** 가 만듭니다. `on_write` 는 꾸밈 없는 일반 한글 문서를 만들고, 원고가 공문서처럼 보이면 같은 공문서 꼴로 만듭니다(꾸밈 없는 꼴은 `plain: true`).

**0.4.0 묶음(2026-12-16)** — On 문서(웹)·내 PC 판의 엔진은 On 한글엔진 2.2.8 입니다. npm 최신은 0.4.0 이고, 설치·판 고정·꾸러미 확인 예시는 0.4.0 을 가리킵니다.

**내 PC 판 0.3.3:** `on_edit` 으로 기존 `.hwp`·`.hwpx` 의 문단·표 칸 글을 원래 서식 그대로 고쳐 새 파일로 만듭니다. `setup` 은 Claude Code 에 On 문서 스킬도 설치합니다(`--no-skill` 로 끔, `--undo` 로 되돌림). 서식 채우기의 「제    호」 빈자리 채우기를 고치고, 안내·도구 설명을 정리했습니다.

**내 PC 판 0.3.4:** `setup --update` 로 올릴 때도 스킬을 설치합니다. 사람이 만든 같은 이름 파일은 그대로 두고, 설치한 스킬은 `--undo` 로 지웁니다. 스킬 2판에는 보고서·계획서 한글 파일 만들기·두 판 비교·HWP→HWPX 안내가 들어 있습니다.

**내 PC 판 0.3.5:** AI 프로그램에 붙는 이름이 `hangul-hwpx-on` 으로 바뀌었습니다(전 `on-local` — `setup`·`setup --update` 가 백업 뒤 옮기고 `--undo` 로 되돌림). 같은 프로그램에 원격 On 문서가 함께 붙어 있으면 알리고 원하면 뺍니다(`--remote-off`). 공문서 만들기에서 소제목과 같은 말인 첫 □ 줄은 한 번만 찍습니다. [바뀐 점](https://github.com/on-munseo/on-local/blob/main/CHANGELOG.md)

**내 PC 판 0.3.6:** 서식 채우기(`on_fill`) 결과에 원본 .hwp 의 문서 정보(제목·지은이·만든 날·인쇄 설정)를 그대로 둡니다(전에는 비거나 엔진 이름). 서식 709개 재현에서 655개 중 638개가 원래 서식 그대로입니다.

**내 PC 판 0.4.0:** 읽기(`on_read`)가 원문 짜임 그대로 냅니다 — 한글 개요·워드 제목 스타일을 단계대로 `#` 제목으로, 표는 표 제목·단위 줄·합친 칸·머리 칸을 원문대로. 개인정보 가리기(`on_mask_hwpx`)는 미리보기·문서 정보·메모·끼운 개체 같은 곁 자리까지 가리고, 엑셀은 가린 사본 대신 어디에 무엇이 있는지 알립니다. [비교 측정](docs/compare/benchmark_2026-12.md)을 보고 고친 판입니다. 0.3.8 부터 폴더 통째로 마크다운(`convert <폴더>` — 폴더 안 한글·PDF·워드·엑셀·파워포인트를 .md 로, 읽기 도구와 같은 개인정보 가림)과 Claude 데스크톱 한 번 눌러 설치 묶음(.mcpb)을 더했습니다. 0.3.7 부터 도장(직인) 찍기(`on_stamp`)가 있습니다.

서식 채우기 `on_fill`(`replace`·`cells` 포함)은 원래 서식이 `.hwp` 이면 HWPX 와 함께 `.hwp` 로도 줍니다(`as` 기본 `both`, `as: "hwpx"` 면 HWPX 만). 낸 `.hwp` 를 다시 읽어 채운 글과 같을 때만 주며, 못 맞추면 HWPX 만 주고 까닭을 알립니다. 원래 `.hwpx` 와 `on_write`·`on_to_hwpx` 등 다른 만들기·바꾸기 도구는 HWPX 만 줍니다. 자세한 보존 방식과 측정은 [MCP 안내](MCP.md#서식-채우기의-hwp-결과032)에 있습니다.

서버 판 주소(`/mcp`)에는 법령 원문 도구 **On 근거**(`law_article`·`med_article`·`law_check_citations` 등)도 들어 있어, 문서에 쓴 법령 조문과 인용을 법제처 원문으로 확인합니다.

## 손으로 붙이기

<!-- ai-install -->
**먼저 — 내 PC 판(문서를 이 컴퓨터 밖으로 보내지 않음, 인터넷 안 씀):** Claude Code 는 `claude mcp add -s user hangul-hwpx-on -- npx -y on-munseo-local@0.4.0`, Codex 는 `codex mcp add hangul-hwpx-on -- npx -y on-munseo-local@0.4.0`(사람이 이 PC 의 여러 AI 도구에 한 번에: `npx -y on-munseo-local@0.4.0 setup --pair` — 법령 짝 주소까지) · 판 고정 — 자동으로 새 판을 받지 않음, 새 판으로 올리기: `npx -y on-munseo-local@latest setup --update`(등록된 줄의 판 번호만 새 판으로 · 바꾸기 전 백업 · 미리 보기 `--dry-run`). Node.js 20 이상(띄울 때 npx 가 npm 저장소에 새 판을 묻는 것까지 없애려면 `npm install -g on-munseo-local` 뒤 명령을 `on-munseo-local` 로). 법령은 짝 주소 `https://onmunseo.kr/mcp/law`(도구에 넣은 낱말·글만 서버로). 아래 표는 ③ 서버 판(Node 없이 바로 — 공개 문서용) 붙이는 법입니다. 확인할 거리(꾸러미·지문·만든 이·이용 조건)는 [README 의 설치 안내](README.md#설치-안내사람ai-공통)에 있습니다.
<!-- ai-install -->

주소: `https://onmunseo.kr/mcp`

| 도구 | 하는 법 |
|---|---|
| Claude Code | 터미널에서 `claude mcp add --transport http -s user on-document https://onmunseo.kr/mcp` 한 줄. `claude` 명령이 없는 곳(VS Code 확장 등)은 `~/.claude.json` 의 `mcpServers` 에 `"on-document": { "type": "http", "url": "https://onmunseo.kr/mcp" }` 를 더함. 그다음 Claude Code 를 다시 켬(`/exit` 뒤 `claude`, VS Code 는 새 대화). 열쇠가 있으면 `/mcp` → `on-document` → 로그인 |
| Claude Code 플러그인 | `/plugin marketplace add on-munseo/on-munseo.github.io` → `/plugin install on-munseo@on-munseo` → `/mcp` 에서 로그인 |
| Claude 데스크톱·claude.ai | 설정 → 커넥터 → 「커넥터 둘러보기」에서 `On 문서` 찾아 「연결」(커넥터 목록) · 열쇠로 쓰려면 맞춤 커넥터 추가 → 이름 `On 문서`, 주소 붙여 넣기 → 「연결」 |
| 챗GPT | 설정 → 앱·커넥터 → 고급 설정에서 개발자 모드 켜기 → 만들기 → 주소, 인증 「OAuth」 |
| Cursor 등 | `mcp.json` 의 `mcpServers` 에 `"on-document": { "url": "https://onmunseo.kr/mcp" }` |
| Codex | 설정 파일 `~/.codex/config.toml` 에 두 줄 `[mcp_servers.on-document]`·`url = "https://onmunseo.kr/mcp"` 를 더하고 새 세션을 엶(`codex mcp add --url` 은 곧바로 로그인 창을 띄움). 열쇠가 있으면 그 뒤 `codex mcp login on-document` |
| VS Code | 터미널에서 `code --add-mcp '{"name":"on-document","type":"http","url":"https://onmunseo.kr/mcp"}'` 한 줄 |

- **열쇠가 있으면:** 연결할 때 뜨는 On 문서 로그인 창에 넣습니다. 주소 뒤나 설정 파일에 적지 마세요.
- **열쇠가 없으면(손님):** 로그인 없이 열쇠가 있을 때와 같은 도구 44개(문서 도구 28개 + 법령 원문 On 근거 16개)를 씁니다. 한 주소에서 하루 100번·1분에 12번(법령 도구는 따로 하루 200번·1분에 30번), 요청 하나 6MB까지입니다. 스캔 글자 인식·정밀 읽기는 한 주소(Claude 앱은 연결)마다 하루 30쪽입니다. 기관처럼 여럿이 한 인터넷 주소로 나가 하루 몫을 사람마다 따로 받고 싶으면 열쇠를 받습니다. 열쇠 신청: `onmunseo.key [at] gmail.com`(제목에 「On 문서 열쇠 신청」).
- 설치 없이 웹에서 바로 쓰려면 [onmunseo.kr/app/](https://onmunseo.kr/app/) 을 엽니다.

주소는 `/mcp` 하나를 권장합니다. 고급용 묶음별 주소·도구 목록·Claude 데스크톱 설정 파일·curl 예시는 [MCP.md](MCP.md)에 있습니다.
