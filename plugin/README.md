# On 문서 (on-munseo)

한글(HWP·HWPX)·PDF·워드·엑셀·파워포인트 문서에서 글과 표를 꺼내고, 자료를 보고서·계획서·보도자료 같은 공문서 꼴 한글(HWPX) 파일로 만들고, 기존 한글 문서를 서식 그대로 고치고, 서식·신청서를 채우고, 두 판을 견줘 신구대조표를 만들고, 결재 전에 맞춤법·날짜·금액·예산 셈을 점검하고, 개인정보를 찾아 가리고, 현행 법령 조문 원문을 확인합니다. 만든 한글 파일은 쪽 그림으로 한글에서 어떻게 보이는지 확인하고, 다시 읽어 원고와 숫자를 견줍니다. On 문서 서버에 붙이는 플러그인이며, Claude 커넥터 목록(커뮤니티)에도 「On 문서」로 올라 있습니다.

서식 채우기 도구 on_fill 은 원래 파일이 예전 한글(HWP)이면 기본으로 HWPX 와 HWP 를 함께 줍니다. 바뀐 문단만 갈아 끼우고 나머지 기록(문서 정보·그림)은 원본 그대로 둡니다. 다시 읽은 글이 채운 글과 같을 때만 HWP 를 주며, 배포용·암호·큰 파일처럼 맞출 수 없으면 HWPX 만 주고 까닭을 알립니다. 다른 도구는 HWPX 만 줍니다. 법령 서식 80개 중 채울 칸이 있는 48개는 모두 HWP 로 냈고 다시 읽은 글이 같았습니다(2026-11-28).

## 쓰는 법

플러그인을 더한 뒤 Claude 에게 평소처럼 말하면 됩니다.

- 「첨부한 ○○시 계획 한글 파일에서 표만 뽑아 보여 줘.」
- 「아래 메모로 ○○시 공문서 꼴 추진계획을 한글 파일로 만들어 줘.」
- 「이 보고서 초안을 결재 전에 점검해 줘 — 맞춤법, 날짜, 예산 합계.」
- 「이 글에서 주민등록번호·전화번호 같은 개인정보를 찾아 가려 줘.」
- 「이 글에 인용한 법 조항이 현행 법령과 맞는지 확인해 줘.」

로그인 없이 모든 도구를 하루 몫 안에서 씁니다(쪽 그림·PDF 만들기·스캔 글자 인식·정밀 읽기 포함 — 글자 인식은 하루 30쪽). 열쇠는 기관처럼 여럿이 한 인터넷 주소를 함께 쓸 때 사람마다 하루 몫을 따로 받는 용도입니다. 도구 목록·한도는 On 문서 홈페이지의 MCP 안내에 있습니다.

## 무엇을 보내고 어디에 남나

- 이 플러그인에는 프로그램 코드가 없습니다. On 문서 서버 주소 하나만 담겨 있습니다.
- On 문서 도구에 넘긴 문서와 글만 On 문서 서버(국내 데이터센터)로 갑니다. 서버는 메모리에서만 처리하고 디스크에 쓰지 않으며, 처리가 끝나면 버립니다. 만든 파일은 15분 동안만 둡니다.
- 서버는 문서를 AI 회사나 그 밖의 제3자에게 보내지 않습니다. 대화 기록·Claude 메모리·다른 파일은 받지 않습니다.
- 서버 기록에는 시각·요청 꼴·결과 코드·걸린 시간·날짜별 이용 수 같은 운영 정보만 남고, 문서 내용·파일 이름은 남기지 않습니다. 자세한 것은 On 문서 홈페이지의 개인정보 처리방침과 이용약관에 있습니다.
- 공개 문서와 본인 문서만 보내 주세요. 기관 내부 문서는 On 문서 웹 편집기의 브라우저 안 기능이나 On 문서 내 PC 판으로 다루세요.

## 문의

고장·질문은 On 문서 깃허브 저장소의 이슈에, 보안 문제는 홈페이지에 적힌 보안 연락처로 알려 주세요.

---

## English

This plugin connects Claude to the hosted On Document (On 문서) MCP server. It extracts text and tables from Korean HWP/HWPX, PDF, Word, Excel and PowerPoint files, turns notes into Korean government-style HWPX documents (reports, plans, press releases), checks drafts before approval (spelling, dates, amounts, budget arithmetic), finds and masks personal data, and looks up the current text of Korean statutes.

**Form filling.** For an original HWP form, the on_fill tool returns both HWPX and HWP by default. It replaces only changed paragraphs and keeps the other records, including document information and images, unchanged. The HWP is returned only if reading it back matches the filled text; otherwise, for example with distribution-protected, encrypted or large files, it returns HWPX only with a reason. Other tools return HWPX only. Of 80 public statutory forms tested, 48 had fillable fields; all 48 produced HWP files whose read-back text matched (2026-11-28).

**Data.** The plugin contains no code, only the On Document server address. Only the documents and text you pass to On Document tools are sent to the On Document server (a data center in South Korea). They are processed in memory, never written to disk, and discarded after processing; generated files are kept for 15 minutes. Nothing is sent to AI companies or other third parties, and the server does not read conversation history, Claude's memory or other files. Server logs keep only operational data (time, request pattern, status, duration, daily usage counts), never document content or file names. See the privacy policy and terms on the On Document homepage.

**Limits.** All tools work without sign-in within a daily quota, including page images, PDF output, scanned-document OCR and precise reading (OCR up to 30 pages a day). A key from the operator only gives a separate per-person quota, for offices where many people share one internet address. Please send only public documents or your own documents.

**Support.** Use the issues page of the On Document GitHub repository. For security reports, use the security contact listed on the homepage.

**License.** The plugin configuration files are MIT-licensed. The On 문서 name and logo are not covered by the license.
