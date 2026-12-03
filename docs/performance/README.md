# 웹·Python 성능 진단 및 검증 (2026-12-03)

현재 작업 트리의 확대된 4방향 맵과 voxel 캐릭터를 기준으로 실제 코드를 수정하고 측정했다. 기존 캐릭터·맵 변경을 보존했으며, 물리 상수, 충돌체, 고정 120Hz 시뮬레이션, 조작, 모델 해상도, 그림자 해상도, 텍스처 필터를 낮추지 않았다. 의존성이나 스레드를 추가하지 않았다.

## 측정 조건과 결과

Windows, Intel Arc 130V, 1280×720. Python 3.13.15 / pygame-ce 2.5.8 / OpenGL 3.3, 웹은 Chrome / Three.js 0.180 / ANGLE D3D11 실제 Intel GPU를 사용했다. 비교 장면은 두 번째 스테이지의 동일 스폰과 같은 맵이다. `course.json` 및 Python 컨트롤러 SHA가 전후 동일하다.

| 지표 | Python 이전 | Python 이후 | 웹 이전 | 웹 이후 |
|---|---:|---:|---:|---:|
| 평균 FPS | 3.59 | 46.11 | 48.27 | 60.00 |
| 평균 프레임 ms | 278.54 | 21.69 | 20.72 | 16.67 |
| p95 프레임 ms | 622.77 | 23.85 | 33.40 | 16.90 |
| p99 프레임 ms | 910.60 | 25.67 | 33.80 | 17.00 |
| 최악 프레임 ms | 1297.44 | 27.22 | 283.60 | 17.00 |
| 평균 렌더 제출 ms | 217.16 | 8.41 | 4.45 | 1.74 |
| 입력 지연 대용 지표 평균 ms | 310.54 | 21.86 | 17.50 | 15.27 |

원본: [Python 이전](python-before-stage2.json), [Python 이후](python-after-release-stage2.json), [웹 이전](web-before-hardware.json), [웹 이후](web-final-clean.json). PNG와 CPU 프로파일도 같은 접두 이름으로 저장했다.

Python은 워밍업 20프레임, 측정 180프레임, 별도 프로파일 30프레임이다. 시뮬레이션 dt를 1/60으로 맞추고 매 프레임 `glFinish`로 GPU 완료까지 포함했다. 따라서 실제 게임의 프레임 제한을 적용한 FPS나 웹 RAF FPS와 직접 비교할 수 없다. 느린 이전 버전은 같은 프레임 수에 더 긴 실제 시간이 걸린다.

웹은 실제 RAF, 워밍업 30프레임, 생성·마을 각각 90프레임 이상, 스테이지 180프레임과 세 번의 키 입력 구간을 측정했다. CDP 왕복 중에도 RAF가 계속되어 실제 표본 수는 JSON에 기록된 283프레임 등으로 조금 다르다. 렌더 제출은 CPU 호출 시간이며 GPU 전용 타이머 결과가 아니다. RAF 간격은 GPU 대기와 표시 주기를 포함한다. Python/웹의 입력 지표는 각각 이벤트 큐→GPU 완료, 키 이벤트→이동이 반영된 렌더 제출이다. 각 3표본이므로 실제 키보드→모니터 지연이나 지연의 p99를 보장하지 않는다.

반복 측정 편차도 남겼다. 같은 최종 웹 코드의 [첫 측정](web-after-prewarm.json)은 60FPS / p99 16.8ms였고, [다른 반복](web-final.json)은 49.96FPS / p99 66.3ms였다. 마지막 측정 `final-clean`은 다른 검사와 겹치지 않게 실행했다. 이 숫자를 모든 장치·백그라운드 부하에서의 60FPS 보장으로 해석하면 안 된다. 강제 SwiftShader 결과 `web-before.json`은 소프트웨어 렌더러 진단용이며 위 표에 섞지 않았다.

## 확인한 병목과 수정

### Python

- 이전 cProfile 30프레임 9.438초 중 `_draw_instances` 8.018초. 약 80,906회의 `glDrawElements`와 반복 uniform 설정, PyOpenGL 인덱스 변환 래퍼가 지배했다. 업데이트·충돌·적 AI는 주 병목이 아니었다.
- `platformer/static_batch.py`, `resources.py`, `visuals.py`, `village_visual.py`: 움직이지 않는 원래 삼각형을 8m 공간 영역과 물리 재질별로 합친다. 색상은 선형 vertex color로 보존해 색마다 별도 draw를 하지 않는다. UV·법선·텍스처·삼각형을 보존하고 애니메이션 캐릭터·장애물은 따로 둔다. 같은 장면은 재시작해도 모델과 GPU 업로드를 재사용한다.
- `renderer.py`: 영역과 애니메이션 경계의 화면 밖 렌더링을 제외한다. 그림자 카메라는 별도로 판단하므로 화면 밖 그림자 투사체를 잘못 제거하지 않는다. EBO를 사용하는 indexed draw에 raw OpenGL 함수를 사용하고 반복 기본 배열 생성을 없앴다.
- 그림자+컬러 indexed draw 평균 **2691.6→198.3회/프레임**. HUD의 `glDrawArrays`는 이 수에 포함하지 않았다. JSON의 `indexed_draws_per_frame`에 붙은 기존 통계 키 `_ms`는 여기서는 시간이 아니라 횟수이다.
- `platformer/ui.py`: 매번 전체 화면 RGBA 변환·업로드하던 경로를 native BGRA 전송으로 바꾸고, 같은 픽셀은 업로드하지 않으며 변경 영역만 전송한다. HUD 평균 **34.93→7.23ms**. 기존 폰트·텍스트·패널 캐시는 유지했다.
- `platformer/game.py`: 일반 플레이에서도 과거 모든 월드를 `run_worlds`에 계속 보관하던 참조를 캡처 모드에만 한정했다. 카메라 충돌 목록은 월드가 바뀔 때만 만든다.
- 비용: RSS **214.05→314.51MiB**, private **423.79→524.97MiB**. 변환된 메시를 CPU/GPU에 보관하는 메모리 교환이다. 측정 구간 RSS는 313.88→314.51MiB로 안정적이었고, 첫 장면 준비는 **1.58→1.84초**였다. 캐시를 무한히 늘리는 방식은 아니며 두 실제 스테이지를 반복 생성해 같은 모델·업로드를 재사용하는 테스트를 추가했다.

### 웹

- CPU 프로파일에서 플레이 도중 약 130ms 긴 작업의 대부분이 Three.js `WebGLProgram.onFirstUse → getProgramInfoLog`였다. 진단 프로파일의 해당 구간 약 121ms가 이 호출에 잡혔다. 숨겨진 장애물이 처음 보일 때 드라이버의 셰이더 컴파일 완료를 기다렸다. 기존 계측 API만 보면 이 조회가 빠져 있었으므로 CPU 프로파일로 원인을 확인했다.
- `src/render.js`, `src/main.js`: 로딩 단계에서 숨겨진 모델 원형과 실제 장면을 `compileAsync`로 미리 컴파일하고 완료 후 게임 루프를 시작한다. 셰이더 오류 검사는 끄지 않았다. 초기 로딩 비용으로 옮겼으며 첫 투사체 등장 시 긴 동기 대기를 줄였다. 최종 측정의 50ms 이상 긴 작업 **2건(51/280ms)→0건**.
- 장면 전체를 한 덩어리로 instancing한 바닥은 일부만 보이더라도 모든 타일이 제출되었다. **바닥만 16m 영역**으로 나눠 컬링하고 정적 배치의 행렬 자동 갱신을 끈다. 카메라 밖 CPU 업데이트를 전부 중단하거나 애니메이션을 생략하지 않는다.
- 컬러 패스 제출 삼각형 **245,562→207,418**, draw **51→131**. 영역 분할은 draw 수와 화면 밖 삼각형 사이의 교환이다. 모든 나무까지 8m 영역으로 나눈 실험은 실제 GPU에서 더 느려 폐기했다(`web-after-hardware.json`). 모든 draw 수를 무조건 줄이는 접근은 유지하지 않았다.
- `src/ui.js`, `src/render.js`: 같은 HUD·이름표 텍스트/스타일을 다시 DOM에 쓰지 않는다. 측정 구간 DOM 변경 **761→361건**. 실제 높이·타이머·위치 변경은 계속 표시한다. React 같은 미사용 기술에 대한 변경은 없다.
- `src/main.js`: 탭 숨김/복귀 때 이전 시각과 누적 dt를 초기화한다. RAF가 정지한 수십 초를 복귀 프레임에서 수천 번 물리 업데이트로 처리하는 경로를 제거했다. 활성 플레이의 고정 dt와 게임 속도는 유지했다. 리스너는 dispose에서 해제한다.
- 측정 중 리소스 네트워크 요청은 전후 모두 **0건**. 기존 모델·텍스처·재질 캐시를 유지했다. GC 후 JS heap **8.38→8.75MiB**. 최종 동일 스테이지 4회 재시작의 heap은 약 9.01~9.04MiB, geometry 72 / texture 7 / DOM 173 / listener 51로 안정적이었다. 이 측정에서 웹의 지속적 GPU 리소스 누수는 발견하지 못했다.

두 버전 모두 자산 로딩은 초기화/캐시 경로이며 프레임마다 파일을 읽지 않는다. 런타임 적은 주기·표적 계산과 투사체 충돌을 사용하며 경로 탐색은 하지 않는다. Python의 제한된 충돌 목록 순회와 웹의 기존 공간 인덱스, 물리·네트워크 권위 로직은 그대로 두었다.

## 검증 결과

- 웹 `npm test`: **22/22 통과**. FPS 5/30/60/144에서 고정 step 이동, 점프, 로프, 웅크림, 위험물, 4방향 경로, 실제 WebSocket과 서버 저장 검증 포함.
- 웹 `npm run build`: 통과. 기존 폰트 URL 런타임 해석 경고와 650kB 번들 경고가 남았다. 번들 분할·의존성 추가는 이번 범위에서 하지 않았다.
- 웹 `node tests/performance-check.mjs`: 생성→마을 키 입력, 탭 복귀 시계 초기화, 스테이지 점프, 30초 위험물 실행, 마을/스테이지 8회 재시작 통과. [리소스 기록](web-lifetime.json). GPU 리소스·DOM·리스너의 누적 증가 없음, 같은 종류 장면 간 GC 후 heap 차이 2MiB 미만.
- Python 전체 unittest: **178개 중 177개 통과**, [로그](python-tests.log). 남은 `test_old_assets_unchanged_and_source_qa`는 이번 작업 전부터 있던 보호 원본 자산 SHA 불일치이며 자산이나 기대 해시를 덮어쓰지 않았다. 별도 추가 성능 테스트 4개도 통과했다. 기존 플랫폼 캐시 테스트의 입력은 현재 맵 배열 인덱스 대신 원래 numeric 플랫폼 fixture로 교정해 원래 API의 공유 모델 검증을 유지했다.
- Python 실제 `platformer --autoplay --fps 0`: **1,384프레임**, 두 스테이지 모두 완료, 결과 화면 진입, 시뮬레이션 46.1초, 각 피격/낙하 리셋 0. [실행 기록](python-play/run.json)과 주기별 화면 저장. 실제 게임 루프·BGM·HUD·그림자·애니메이션을 사용했다.
- Python `verify_performance`: 같은 GPU·카메라·조명에서 개별 원본 메시와 합친 메시를 정면/좌/우/후면 렌더링 비교. 세 방향은 완전히 같고 한 방향에서 2,764,800개 채널 중 1개가 1단계 달랐다. full/unchanged/부분 변경/resize HUD 텍스처를 GPU에서 읽어 원래 Surface RGBA 바이트와 정확히 일치함을 확인했다. [결과](python-quality.json).
- Python 기존 테스트는 30/60/120 FPS 클리어와 고정 물리 시간 처리를 포함한다. 물리 코드는 변경하지 않았다. 생성 화면도 실제 GL+HUD로 실행해 [캡처](python-after-release-creation.png)했다. 이 생성 화면 측정은 플레이 검증과 일부 겹쳐 성능 전후 비교 표에는 사용하지 않았다.

## 재현

프로젝트에 설치된 환경에서 실행한다. 개인 저장 데이터 대신 `.tmp/perf-*` 파일만 사용한다.

```powershell
# 프로젝트 루트에서
cd web
npm run dev
# 별도 터미널, web 폴더에서
node tests/performance.mjs repeat
node tests/performance-check.mjs
npm test
npm run build

# python 폴더에서
python -B -m platformer.benchmark --label repeat --scene stage2 --frames 180
python -B -m platformer.verify_performance
python -B -m unittest discover -s platformer -t .
python -B -m platformer --hidden --autoplay --fps 0 --save ../.tmp/perf-after-release-stage2.json --capture-dir ../docs/performance/python-play --frames 4000
```

벤치마크를 동시에 실행하지 말아야 한다. 웹 벤치마크는 로컬 Chrome 기본 경로를 사용하며 다른 경로는 `CHROME_PATH`, 서버는 `BASE_URL`로 지정할 수 있다. `PERF_SOFTWARE=1`은 SwiftShader 진단용이다. 원본 이전 수치는 보존된 JSON/프로파일로 검토할 수 있고 현재 코드를 실행하면 이후 수치를 재현한다.

확인하지 못한 범위: 장시간(수 시간) 메모리 soak, 다른 GPU·휴대전화·실제 저사양 장치, 실제 모니터까지의 입력 지연, 변경 후 다중 브라우저 전체 온라인 렌더링 흐름. 서버/네트워크 테스트는 통과했지만 이것을 변경 후 전체 온라인 GUI 검증으로 간주하지 않았다. Python은 크게 개선됐어도 이 측정 조건에서 60FPS에 도달하지 못했으며 HUD와 렌더 제출이 다음 병목이다. 추가 화질 변경이나 병렬화는 도입하지 않았다.
