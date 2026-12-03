> 현재 맵은 [최신 점프·비율 조정](compact-tuning.md)을 따릅니다. [연속 로프·가시 구현](stage-mechanics.md), [일반 점프 재조정](platformer-physics.md)과 아래 좌표·스크린샷은 이전 변경 기록입니다.

# 넓어진 분기형 숲 코스

두 도전 스테이지에 적용했다. 마을과 캐릭터 외형, 이동·점프·충돌 알고리즘은 유지한다.

- 바닥: 52×52m. 이전 두 갈래 맵의 28×48m에서 네 방향을 담는 정사각형으로 확장했다.
- 시작 → 중앙 갈림길 → 동·서·남·북 네 경로 → 위쪽 합류 지점 → 정상.
- 각 경로는 중앙에서 정확히 90도 간격의 방향으로 출발한다. 갈림길과 첫 분기 발판 중심 거리는 5.4m이며, 출발 직후 옆 경로로 바로 점프할 수 없도록 간격을 검증했다.
- 중앙 갈림길은 높이 2.55m, 같은 XZ 위치의 상단 합류 지점은 14.95m다. 네 경로는 높이를 올리며 돌아온다. 2스테이지 높이는 1.05배다.
- 각 경로 중간에 양끝만 남은 나무 다리가 있다. 끝부분 중심 거리는 4.2m, 가장자리 사이 실제 빈 폭은 2.4m다.
- 빈 곳에 숨은 충돌면을 두지 않았다. 걸어가면 추락하며 기존 점프로 건널 수 있다. 아래의 바닥으로 떨어지면 재등반한다.
- 일반 착지면은 1.408×1.408m, 중앙 갈림길·합류 지점은 2×2m, 다리 양끝은 각각 1.6×1.8m다. 동·서 방향 다리는 메시와 충돌 상자의 긴 축도 함께 회전한다.
- 이전 복구 발판 3곳과 2스테이지 로프·가시·원숭이는 새 경로에 맞춰 옮겼다. 숲 배경도 맵의 바깥 가장자리로 이동했다.

[전체 경로도](course-routes-validation/route-plan.png) · [실제 3D 전체 모습](course-routes-validation/python-overview.png) · [끊어진 다리](course-routes-validation/python-stage1-gap.png) · [웹 갈림길](course-routes-validation/web-stage1-fork.png) · [웹 다리 횡단](course-routes-validation/web-stage1-gap-crossed.png)

## 구현 위치

`python/platformer/stages.py`가 유일한 맵 정의다. `Stage.route`는 기존 검증·진행 코드가 사용하는 기본 경로이며, `Stage.routes`에는 선택 가능한 네 경로, `Stage.route_names`에는 방향 ID가 들어 있다. `Stage.gaps`는 실제 끊어진 다리의 양끝과 빈 폭을 기록한다. 어느 필드도 플레이어 위치를 보정하거나 입력을 제한하지 않는다. 경로 제한은 발판의 실제 거리·높이로 만든다.

`python -B web/scripts/export_course.py`로 `web/shared/course.json`을 갱신한다. Python/Web 렌더러는 같은 충돌 발판에 나무 판자 표현을 덧붙이며, 빈 구간에는 렌더 메시나 충돌 상자를 생성하지 않는다. 일반 점프의 최대 속도·체공 시간을 사용해 경로의 중간 발판을 건너뛰는 정상 방향 점프가 불가능한지도 검사한다. 아래로 떨어져 복구 발판이나 바닥에 착지하는 기존 동작은 허용한다.

검증용 입력 파일럿은 같은 높이의 다리 양끝을 구별하도록 수정했다. 높이만 같다고 도착으로 판정하지 않고, 목표 발판의 실제 지지 상자에 착지했는지 확인한다.

## 검증 결과

- Python 경로·기존 정밀 충돌·게임·자세·마을·데이터 일치 검사 97개 통과.
- 두 스테이지 × 네 경로를 30·60·120fps WASD 누름·뗌 입력으로 완주했다. 4방향 전환·다리의 축 회전·중간 발판 건너뛰기 제한 검사도 통과했다.
- 여덟 끊어진 다리에 대해 걷기 추락, 점프 도달, 구멍 가운데 충돌면 없음 검사를 통과했다.
- 웹 단위 테스트 22개와 Vite 프로덕션 빌드 통과. 서버의 두 플레이어 동시 클리어·스테이지 전환·보상 검증도 포함한다.
- 실제 브라우저에서 생성 후 두 스테이지의 동·서·남·북 모든 경로를 완주했고 이탈 리셋은 모두 0회다. 각 갈림길·다리 진입·횡단·정상 화면을 렌더링했다. 검증은 고정 스텝 입력으로 진행하며 플레이어의 위치나 속도를 옮기지 않는다. [웹 보고서](course-routes-validation/web-report.json).
- Python의 실제 OpenGL 렌더러도 키보드 입력으로 다리까지 도달한 상태를 캡처했다. [Python 보고서](course-routes-validation/python-report.json).
- 기존 단위 테스트의 좌표 기대값은 바뀐 맵에 맞췄다. 물리 상수는 바꾸지 않았다.

방향별 캡처는 `python-stage1-{west,east,north,south}-gap.png`, `web-stage1-{west,east,north,south}-{fork,gap,gap-crossed,goal}.png` 형식이며 2스테이지도 동일하다. 경로도에서 중앙 갈림길과 상단 합류 지점은 같은 평면 좌표에 겹쳐 표시하되 높이를 따로 표기한다.

모든 카메라 각도나 여러 GPU에서 성능을 전수 측정하지는 않았다. 의도적인 가시 넉백 점프나 위에서 아래로 떨어지는 모든 지름길을 금지하는 맵은 아니다. 복구 발판을 이용한 재합류는 기존 기능으로 남긴다.

## 재검증

프로젝트 루트:

```powershell
python -B web/scripts/export_course.py
```

`python/`:

```powershell
python -B -m unittest platformer.test_routes platformer.test_precision platformer.test_game platformer.test_posture platformer.test_village
python -B -m platformer.preview_routes
```

웹 개발 서버 실행 후 `web/`:

```powershell
npm test
node tests/routes.mjs
npm run build
```
