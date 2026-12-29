# devel 미리보기 운영

Issue: [#8](https://github.com/postmelee/rhwp-preview-lab/issues/8). 현재 상태: GitHub Pages 운영 중(2026-09-17 활성화). [실행 증적과 검증 범위](VALIDATION.md)를 참고한다.

## 사용

공개 URL은 https://postmelee.github.io/rhwp-preview-lab/ 이다. 배너의 소스 SHA와 빌드 시각이 실제 실행 버전을 나타낸다. 최신 여부는 페이지를 열거나 새로고침했을 때 공개 GitHub API로 한 번 조회하여 `최신 devel 반영됨` 또는 `최신 devel 미반영`을 표시한다. 상태에 마우스를 올리면 확인 시각(KST)과 조회한 최신 devel의 전체 SHA가 보인다. 주기적 조회나 탭 복귀 시 재조회는 하지 않으며, 다시 확인하려면 페이지를 새로고침한다. API 한도/네트워크 오류면 `최신 devel 확인 불가`를 표시한다. 갱신 상태 링크는 Actions의 실행·실패 로그를 연다. 최신 devel이라는 표시는 upstream의 전체 CI 또는 모든 기능이 통과했다는 뜻이 아니다.

배너 시간은 `build.json`의 UTC `built_at`을 KST로 변환한 빌드 시각이다(배포 완료 시각이 아님). `Built … ago`는 30초마다/탭 복귀 시 로컬에서 갱신되며, 문서를 새로고침하거나 추가 API 호출을 하지 않는다. PC 시계가 빌드 시각보다 이르면 `Built just now`로 표시한다.

PR 링크는 실행 중인 source SHA에 실제 반영된 devel 병합 PR이다. 직접 커밋이면 최대 20개 first-parent 후보에서 찾고 `+N commits`를 덧붙인다. API 제한/오류 또는 확정할 수 없는 이력은 `PR 미확인`이다. 이 부가 정보 실패는 배포를 중단하지 않으며, SHA가 실제 버전의 기준이다. [구현·검증 기록](FOOTER.md).

수동 갱신: Actions → Devel Pages → Run workflow → main. `force=false`는 즉시 변경을 조회하며 동일 버전과 실패 재시도 간격을 존중한다. `force=true`는 현재 upstream devel로 사이트를 다시 빌드한다. `fresh_wasm=true`는 사이트 갱신과 함께 WASM을 새로 컴파일한다. 진행 중 빌드가 있으면 기다린다. GitHub의 단일 대기 슬롯은 후속 예약 실행에 의해 교체될 수 있으므로, 수동 실행이 cancelled가 되었다면 진행 중 빌드 종료 후 다시 요청한다.

## 비용·사용량

- 공개 저장소의 표준 Linux GitHub-hosted runner를 쓴다. 유료 larger runner나 Cloudflare API는 사용하지 않는다.
- 예약 목표는 매시 2,7,…,57분이다. 하루 288회/30일 8,640회 조회지만 빌드와 배포는 변경 또는 재시도 시에만 한다.
- SHA가 같으면 작은 Python gate job만 실행한다. 운영 Pages artifact는 처리 종료 후 현재 run의 해당 artifact만 삭제한다. PR artifact와 정리 실패 시 남은 artifact는 1일, 브라우저 검증 증적은 3일 보관한다.
- `main`의 운영 빌드에서만 Cargo 레지스트리 인덱스와 압축 파일, Git 의존성 DB와 `source/target/devel-pages`를 캐시한다. 실행 환경의 OS·아키텍처, Rust 버전, WASM 빌드 프로필, 루트 `Cargo.lock`과 `Cargo.toml`을 키에 반영한다. 캐시가 없으면 새로 빌드하고 성공 시 저장한다.
- `force=true`로 사이트를 갱신할 때도 WASM 재사용을 허용한다. 운영 빌드는 rhwp의 `scripts/ci_render_build_cache.py`가 계산한 WASM 입력과 미리보기 빌드 설정이 모두 일치해야 패키지를 재사용한다. Rust 도구, wasm-pack 바이너리, 실행 이미지와 추적 파일을 대조한다. 현재 upstream이 제외하는 `rhwp-studio/`, `mydocs/pr/`, `mydocs/orders/`, `mydocs/plans/`가 Cargo 의존성에 있으면 패키지를 저장하지 않는다.
- 운영 `main`에서 만든 패키지만 브라우저 검사 통과 후 저장한다. 복원 시 생성 출처, 파일 목록과 해시, 표준 release 설정과 wasm-opt 실행 기록을 검사한다. 불일치·누락·PR 검증·`fresh_wasm=true`일 때는 Cargo로 빌드한다. 기존 Cargo 캐시는 계속 사용할 수 있다.
- Studio와 브라우저 검사는 매번 새로 실행한다. 공개 `build.json`에서 `sha`와 `run_id`는 현재 사이트를 가리킨다. `wasm`의 `producer_sha`, `producer_run_id`, `reused`, `sha256`으로 원본과 재사용 여부를 확인한다. 복원 오류가 반복되면 워크플로의 WASM 저장·복원 키 접두사 버전을 함께 올린다.
- 동일 SHA 실패는 한 시간 후 재시도한다. 새 SHA와 수동 force는 즉시 시도할 수 있다.
- 실제 갱신 시간은 예약 지연 + runner 대기 + release 빌드 + 배포 시간이다. GitHub schedule은 정확한 5분 SLA가 아니며, 공개 저장소에 60일 동안 활동이 없으면 비활성화될 수 있다.
- Pages 및 artifact 저장량은 GitHub 정책을 따른다. 정적 산출물은 100MiB로 제한하며, 사용자 파일은 사이트 배포물에 넣지 않는다.

## 상태와 복구

폰트 라이선스 PDF는 `fonts/licenses/Cafe24Ssurround-LICENSE.pdf`,
`fonts/licenses/Cafe24Supermagic-LICENSE.pdf`, `fonts/licenses/HappinessSans-LICENSE.pdf`
세 경로만 허용한다([#16](https://github.com/postmelee/rhwp-preview-lab/issues/16)). 원문은 그대로
배포하며 `%PDF-` 헤더를 확인한다. 이 검사는 PDF 형식의 식별자 확인이며 내용의 안전성까지
보증하지 않는다. 다른 경로의 PDF는 거부하며 기존 심볼릭 링크·개별 50MiB·전체 100MiB 제한은
동일하게 적용한다. upstream에 새 라이선스 PDF가 추가되면 출처를 확인하고 허용 목록과 검사를 갱신한다.

조회부터 배포 종료까지 workflow-level concurrency로 직렬화한다. 대기 실행은 합쳐지고 잠금 취득 후 최신 SHA를 고른다. 오래된 workflow revision의 rerun은 gate/publish guard에서 차단한다. 빌드 중 새로운 upstream 커밋이 들어와도 이미 시작한 빌드를 계속하며 다음 조회에서 최신 커밋을 처리한다.

`devel-preview-build` deployment environment의 payload가 재시도 상태다. 이 저장소의 harness ref, upstream SHA, recipe, run/attempt를 기록한다. 마지막 성공 배포 여부는 공개 `build.json`과 함께 확인한다. GitHub API 오류는 무조건 재빌드를 시작하지 않고 조회 실패로 종료한다. 비정상 종료로 finish가 실행되지 않아도 1시간 후 미완료 기록을 재시도할 수 있다.

빌드나 브라우저 검증 실패는 publish를 실행하지 않으므로 기존 사이트를 보존한다. Pages API의 성공 응답만으로 게시 완료를 판단하지 않는다. 공개 `build.json`의 SHA/recipe/run/attempt와 `index_sha256`에 대응하는 실제 `index.html`의 SHA-256이 모두 일치해야 성공으로 기록한다. 조회마다 고유 쿼리와 `Cache-Control: no-cache`를 사용하며, 불일치 로그에 기대값과 관측값을 남긴다. 이 헤더가 모든 CDN 계층의 캐시 우회를 보장하는 것은 아니다.

최대 12회(조회 사이 10초) 확인해도 파일이 맞지 않으면 현재 harness인지 다시 확인하고 **같은 run의 검증된 Pages artifact를 한 번만 재게시**한다. 빌드와 브라우저 검증을 반복하거나 게시 권한을 확대하지 않는다. 재게시 후 동일한 공개 검증을 통과해야 publish가 성공한다. 재확인·재게시·최종 검증 실패는 전체 실패로 유지한다. 각 Pages 배포는 기존 action의 기본 대기 한도(10분)를 유지하며, 최초 게시·공개 검증·복구 전체는 publish job의 20분 한도를 공유한다. 이 한도가 먼저 끝나면 실패로 종료하며 무한 재시도하지 않는다. 이미 게시된 사이트를 자동 롤백하지는 않는다.

이 복구는 [#18](https://github.com/postmelee/rhwp-preview-lab/issues/18)의 Pages 성공 응답/공개 파일 불일치를 다룬다. 당시 빌드와 브라우저 검증은 최신 SHA로 통과했으나 공개 파일은 이전 run을 제공했다. GitHub 내부 원인은 확정되지 않았으며, 동일 harness SHA의 배포 ID 재사용을 원인으로 단정하지 않는다. 최종 실패 시 공개 파일과 로그를 확인하고 수동 실행으로 재시도한다.

일시 중단:

```sh
gh workflow disable devel-pages.yml -R postmelee/rhwp-preview-lab
```

기존 사이트는 유지된다. 다시 활성화 후 수동 실행으로 복구한다. 이전 Cloudflare 실험 workflow/배포/Secret은 별개로 보존되어 있으므로 신규 서비스 중단이 이를 정리하지 않는다.

## 최초 활성화·재설정 절차

1. 구현 PR의 계약 테스트, 실제 release 빌드, Pages 하위 경로 브라우저 검증을 확인한다.
2. 저장소 Settings → Pages → Source를 GitHub Actions로 설정한다.
3. `github-pages` environment는 main만 배포하도록 설정한다.
4. 검증된 PR을 main에 통합한다. 변경된 workflow/script의 main push가 첫 빌드를 시작한다.
5. 실제 공개 URL/metadata/브라우저를 확인하고, 수동 no-force 실행이 같은 SHA를 생략하는지 확인한다. 예약 실행은 별도로 관찰한다.

새 토큰은 필요 없다. 저장소 GITHUB_TOKEN의 job별 최소 권한과 Pages OIDC를 사용한다. build job에는 게시 권한이나 Secret이 없다. PR 검증에는 배포를 허용하지 않는다.

## 로컬 검증

```sh
python3 -m unittest discover -s devel/tests -v
node --test devel/tests/status.test.mjs
actionlint -ignore 'unexpected key "cache-mode" for "job" section' .github/workflows/devel-pages.yml
node --check devel/smoke.mjs
node --check devel/smoke-ui.mjs
# source/rhwp-studio 에 npm ci를 마친 후 (CHROME_PATH로 Chrome 경로 지정 가능):
RHWP_SOURCE=source node --test devel/tests/smoke.test.mjs
node devel/smoke.mjs source
```

설치된 actionlint는 최신 GitHub `cache-mode` 문법을 아직 모르므로 그 진단만 제외한다. GitHub가 실제 workflow를 받아 실행하는지 PR CI에서 확인한다.

브라우저 smoke는 파일 제목뿐 아니라 문서 초기화 완료·대기 커서 해제·깨끗한 편집 상태를 확인한다.
로컬 글꼴 안내가 뜨면 `대체 글꼴로 보기`만 선택하며 로컬 글꼴 접근 권한은 요청하지 않는다.
저장 대화상자 내부의 입력과 확인 버튼을 사용하고, 재열기 후 새 문자열을 입력하여 두 번째 HWPX에
원문과 새 문자열이 모두 있는지 검사한다. 종료 시 모달이 남아 있으면 실패한다.
수정 전후 증거와 검증 범위는 [브라우저 smoke 회귀 검증](SMOKE.md)을 참고한다.
