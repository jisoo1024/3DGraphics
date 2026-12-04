# 인내의 숲 2단계 — 구간 확장·가시 복원

Python/Pygame/OpenGL과 Three.js 싱글·멀티플레이에 동일하게 적용했다. 1스테이지 구조, 이동·점프 물리, 모델, 상점·장비, 서버 권위 검증과 보상 저장 경로는 유지한다.

## 이번 변경

| 구간 | 이전 주 동선 발판 | 확장 후 | 구성 |
|---|---:|---:|---|
| 1 · 투사체와 로프 | 3 | 7 | 두 번의 등반과 상단 연결 점프, 원숭이 추가 |
| 2 · 주기 함정·숙이기 | 3 | 5 | 바닥 가시·수평 창살을 각각 2세트 배치 |
| 3 · 가시 도약 | 4 | 7 | 예전 가시 로직을 사용하는 6연속 도약 |
| 4 · 세 줄 로프 | 5 | 9 | 접근로·등반 길이·상단 연결로 확장, 달리기 점프 지름길 유지 |
| 5 · 정상 꽃 | 2 | 6 | 정상까지 지그재그 연속 발판, 넓은 꽃 착지면 |

주 동선은 17 → 34개, 로프 아래 회복 발판을 포함하면 **35개**다. 전체 로프는 4 → 5개, 주기 함정은 2 → 4개, 원숭이는 3 → 4마리, 최상단 높이는 15.6 → **31.85m**로 늘었다. 회복 발판은 체크포인트가 아니며 낙하와 재등반을 실제 물리로 처리한다.

## 가시 로직 복원

- 이번 작업 전 추가했던 ‘접촉 즉시 다음 발판 방향으로 자동 발사’는 실제 스테이지에서 사용하지 않는다.
- 작은 고정 가시는 계속 노출된다. **점프 상승 중에 닿았을 때만 현재 수평 이동 방향**으로 추가 도약한다. 반대 방향으로 점프하면 그 방향으로 튕기며, 제자리 점프에는 수평 추진을 만들지 않는다.
- 서 있거나 떨어지는 중 접촉하면 수평 피격만 적용하고, 기존 수직 속도를 유지한다.
- 추가 도약은 예전 공통 설정인 수평 **3m/s**, 수직 **9.6m/s**를 사용한다. 자동 방향 반동에 쓰던 3.7/10.6 값은 배치 데이터에서 제거했다.
- 일반 바나나 피격의 위쪽 반동, 1.5초 무적과 깜빡임, 숙이기·천장 검사, Shift 새 입력 로프 잡기, E 전용 꽃 클리어는 유지한다. 수평 창살도 기존 일반 피격을 사용한다.

가시 도약의 최대 상승량은 약 1.58m이며, 연속 발판의 높이 차는 1.25m다. 가시를 진행 방향 쪽으로 0.32m 옮겨 안전한 착지·대기 공간을 남겼다. 달리기·점프 기본 수치는 변경하지 않았다.

## 구현 위치

- 배치 원본: `assets/platformer/stage2.json`. 주 동선과 별도 회복 발판, `rope_landings`, 가시 발판 연결을 설정으로 관리한다.
- `python/platformer/stages.py`의 `patience_stage()`가 발판·로프·함정·꽃과 도약 연결을 생성한다.
- Python `controller.py::_take_hit`, 웹 `shared/physics.js::hitSpike`에서 예전 가시 판정을 사용한다. 웹 서버도 이 공용 물리를 실행한다.
- `web/scripts/export_course.py`로 Python 설정을 `web/shared/course.json`에 내보낸다.
- 검증 파일럿은 발판 번호를 고정하지 않고 설정의 로프 연결과 가시 도약 연결을 따른다.
- 장식 모델, 나무 시야 가림 시 20% 불투명도, 착지면 렌더러와 콜라이더, 기존 결과 UI·저장·보상 영수증을 재사용한다.

## 검증과 재현

기본 경로는 활성 함정·원숭이를 포함해 **3,795틱 / 31.625초 / 낙하 리셋 0회**로 완료한다. 웹과 Python의 위치·속도·로프·무적·바나나 궤적을 `1e-7` 허용 오차로 비교한다. 지름길 성공·이른 도약 실패, 모든 로프의 상승·하강·이탈, 숙이기 창살 회피, 천장 아래 일어서기 방지, 점프 상승 중 가시 반동과 이동 방향, E 전용 클리어, 서버 2인 완료·중복 보상 방지를 검사한다.

웹 테스트 67개, Python 관련 회귀 테스트 28개와 프로덕션 빌드를 통과했다. Python의 WASD 누름·놓기 파일럿은 30/60/120fps에서 모두 완료했다. 코스가 길어진 만큼 회귀 검사의 시뮬레이션 시간 한도도 늘렸다. Python과 웹의 실제 렌더러에서 5구간·숙이기 회피·결과 화면을 확인했다. 전체 Python 검사에 이미 있던 `Fallen_Log` 필수 메타데이터 누락은 모델 변경 없이 별도 항목으로 남겨 두었다. 최신 실행 결과는 `python-tests.log`와 `web-tests.log`를 참조한다. `python-full-intermediate.log`는 수정 도중의 전체 실행 기록이며 최종 결과가 아니다.

```powershell
# 저장소 루트
python/.venv/Scripts/python.exe -B web/scripts/export_course.py
# web 폴더
npm.cmd test
npm.cmd run build
node tests/patience-validation.mjs
# python 폴더
.venv/Scripts/python.exe -B -m unittest platformer.test_patience platformer.test_spike_timing platformer.test_stage_mechanics -v
.venv/Scripts/python.exe -B -m platformer.verify_patience
# 개발 서버 5174가 실행 중인 web 폴더
node tests/patience-browser.mjs
```

`trace.json`은 전체 입력 기록, `*-report.json`은 물리·렌더링 결과, `web-tests.log`와 `python-tests.log`는 테스트 결과다. `web-*.png`와 `python-*.png`는 실제 화면이며 `*-crouch-spear.png`는 돌출 중인 창살 아래 숙이기를 확인하는 별도 fixture다.

아래 좌표는 미터 단위 **X 좌우 / Y 높이 / Z 앞뒤**이며, 발판은 착지면 중심이다. 발판 두께는 0.2m이고 표의 폭·깊이가 보이는 착지면과 물리 콜라이더의 크기다.

## Platform coordinates

| Section | Name | X, Y, Z | Width x depth |
|---|---|---|---|
| 1 | Entry | (0, 0.65, 0.6) | 1.4 x 1.4 |
| 1 | First rope foot | (0, 1.2, -0.8) | 1.4 x 1.4 |
| 1 | Section 1 safe | (0.7, 4, -0.8) | 2.2 x 2 |
| 1 | Upper grove 1 | (0.7, 4.65, -2.4) | 1.7 x 1.7 |
| 1 | Upper grove 2 | (-0.6, 5.3, -3.6) | 1.7 x 1.7 |
| 1 | Second rope foot | (-0.6, 5.95, -5.1) | 1.7 x 1.7 |
| 1 | Section 1 upper safe | (0.1, 8, -5.1) | 2.2 x 2 |
| 2 | Floor trap deck | (2.3, 8.65, -5.1) | 1.8 x 1.8 |
| 2 | Crouch corridor | (3.9, 9.3, -6.1) | 2 x 3.6 |
| 2 | Floor trap deck 2 | (3.9, 9.95, -8.9) | 1.8 x 1.8 |
| 2 | Crouch corridor 2 | (2.3, 10.6, -10) | 2 x 3.6 |
| 2 | Section 2 safe | (2.3, 11.25, -12.7) | 2 x 2 |
| 3 | Boost landing 1 | (0.4, 12.5, -12.7) | 1.7 x 1.7 |
| 3 | Boost landing 2 | (-1.5, 13.75, -12.7) | 1.7 x 1.7 |
| 3 | Boost landing 3 | (-3.4, 15.0, -12.7) | 1.7 x 1.7 |
| 3 | Boost landing 4 | (-5.3, 16.25, -12.7) | 1.7 x 1.7 |
| 3 | Boost landing 5 | (-7.2, 17.5, -12.7) | 1.7 x 1.7 |
| 3 | Boost landing 6 | (-9.1, 18.75, -12.7) | 1.7 x 1.7 |
| 3 | Section 3 safe | (-9.1, 19.4, -14.4) | 2 x 2 |
| 4 | Rope approach 1 | (-7.1, 20.05, -15.7) | 1.7 x 1.7 |
| 4 | Rope approach 2 | (-7.1, 20.7, -17.4) | 1.7 x 1.7 |
| 4 | Right rope foot | (-5.1, 20.7, -17.4) | 1.4 x 1.8 |
| 4 | Right upper | (-5.4, 25.35, -17.4) | 1.6 x 2 |
| 4 | Middle upper | (-6.95, 26.6, -17.4) | 1.4 x 2 |
| 4 | Left upper | (-8.8, 26, -17.4) | 1.6 x 2 |
| 4 | Section 4 safe | (-8.8, 26.65, -19.1) | 2 x 1.6 |
| 4 | Canopy step 1 | (-7.4, 27.3, -20.4) | 1.7 x 1.7 |
| 4 | Canopy step 2 | (-8.8, 27.95, -21.7) | 1.7 x 1.7 |
| 5 | Summit approach | (-8.8, 28.6, -23.4) | 1.6 x 1.6 |
| 5 | Flower path 1 | (-7.4, 29.25, -24.6) | 1.7 x 1.7 |
| 5 | Flower path 2 | (-6, 29.9, -25.8) | 1.7 x 1.7 |
| 5 | Flower path 3 | (-4.6, 30.55, -27) | 1.7 x 1.7 |
| 5 | Flower path 4 | (-3.2, 31.2, -28.2) | 1.7 x 1.7 |
| 5 | Summit | (-4.6, 31.85, -29.4) | 4 x 3 |
| 4 | Rope retry deck | (-6.95, 19.5, -17.2) | 6.4 x 4 |

## Ropes

| # | X, Z | Bottom / top / anchor Y |
|---|---|---|
| 1 | 0, -0.8 | 1.2 / 4 / 6.8 |
| 2 | -0.6, -5.1 | 5.95 / 8 / 10.8 |
| 3 | -5.1, -17.4 | 20.7 / 25.35 / 29 |
| 4 | -6.95, -17.4 | 25.15 / 26.6 / 30 |
| 5 | -8.8, -17.4 | 25.35 / 26 / 29.6 |

## Trap configuration

| Name | Base X, Y, Z | Size X, Y, Z | Period / phase |
|---|---|---|---|
| 바닥 솟는 가시 | (2.3, 8.65, -5.1) | (0.28, 0.7, 0.28) | 4.8 / 0 |
| 숙이기 창살 | (2.9, 10.23, -6.1) | (2, 0.23, 0.3) | 5.6 / 1.2 |
| Floor spikes 2 | (3.9, 9.95, -8.9) | (0.28, 0.7, 0.28) | 5.2 / 0.7 |
| Crouch spears 2 | (1.3, 11.53, -10) | (2, 0.23, 0.3) | 6 / 2 |

Warning / extending / holding / retracting: 0.8 / 0.25 / 0.8 / 0.35 seconds; remaining time is safe.

## Monkeys and flowers

| Actor | Position | Phase |
|---|---|---|
| Monkey 1 | (-2.5, 3, -0.8) | 0.4 |
| Monkey 2 | (-3.1, 7, -5.1) | 1 |
| Monkey 3 | (-2.5, 24.35, -20) | 1.4 |
| Monkey 4 | (-11.1, 25.35, -20) | 2.4 |
| Flowers | (-4.6, 31.85, -29.4) | E interaction |

Monkeys: 4.2s interval, 0.65s warning, 3.6m/s straight bananas, 10s lifetime, 40m distance, 0.55 hitbox scale.

## Jump-boost connections

| Takeoff | Landing | Root offset |
|---|---|---|
| Section 2 safe | Boost landing 1 | 0.32m along outgoing direction |
| Boost landing 1 | Boost landing 2 | 0.32m along outgoing direction |
| Boost landing 2 | Boost landing 3 | 0.32m along outgoing direction |
| Boost landing 3 | Boost landing 4 | 0.32m along outgoing direction |
| Boost landing 4 | Boost landing 5 | 0.32m along outgoing direction |
| Boost landing 5 | Boost landing 6 | 0.32m along outgoing direction |

Root size: 0.364 x 0.392 x 0.364m; legacy rising-jump impulse: horizontal 3m/s, vertical 9.6m/s.

Shortcut: Right upper -> Left upper; 20 ticks of leftward run-up then jump succeeds, 10 ticks misses. Coordinates come from the named platforms above.
