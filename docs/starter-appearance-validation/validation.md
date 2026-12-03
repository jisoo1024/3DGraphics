# Voxel 캐릭터 검증 — 2026-12-03

0.02 단위 격자, 신체 1.4 / 두상 0.64 = 2.1875등신. 큰 두상은 볼·턱·정수리를 단계적으로 줄이며, 헤어 포함 시각 높이는 1.47이다. 충돌은 기존 높이 1.4, 폭·깊이 0.64로 유지한다. 얼굴·헤어 없는 독립 기본 신체와 모든 기존 외형 ID를 유지했다.

## 결과물과 비교

- [기본 신체 비교](../player-base-validation/comparison.png): 위가 수정 전, 아래가 수정 후. 같은 카메라·조명·게임 렌더러.
- [외형 비교](comparison.png): 위가 수정 전, 아래가 수정 후. 같은 카메라·조명, 같은 옵션 ID.
- [기본 신체 4방향](../player-base-validation/turnaround.png), [기본 신체 애니메이션](../player-base-validation/animations.png).
- 장착 상태 정면·측면·후면·게임 시점: [밤색](turnaround-0.png), [은빛 단발](turnaround-1.png), [웨이브](turnaround-2.png).
- 장착 애니메이션 5종: [밤색](animations-0.png), [은빛](animations-1.png), [웨이브](animations-2.png).
- Python 실제 앱: [생성 화면](python-creation.png), [마을](python-town.png), 실제 PlayerVisual 어댑터의 [웅크리기](python-crouch.png), [로프](python-rope.png).
- 웹 실제 앱: [생성 화면](web-0.png), [마을](web-town.png), [웅크리기](../player-base-validation/integration/web-crouch.png), [점프](../player-base-validation/integration/web-jump.png).

## 메시·호출 수

| 에셋 | 삼각형 | 컬러 패스 draw calls |
|---|---:|---:|
| 기본 신체 | 1,140 | 6 |
| 짧은 머리 | 814 | 1 |
| 단발 | 862 | 1 |
| 웨이브 | 892 | 1 |
| 상의 | 400 | 3 |
| 하의 | 104 | 2 |
| 신발 / 장화 | 각각 136 | 각각 2 |
| 기본 장착 전체 | 2,594 | 14 |

은빛 조합은 2,642, 웨이브·장화 조합은 2,672삼각형이다. OpenGL `glDrawElements`를 직접 계측했다. 그림자 사용 시 캐릭터만 총 28회, 기본 조합은 총 5,188삼각형을 제출한다. 배경·UI·NPC 호출은 이 수치에서 제외한다. [계측 JSON](python-report.json), [GLB 검사](geometry-report.json), [저장된 Blender 원본 재열기 검사](blender-source-report.json)를 함께 보관한다.

voxel 내부 면은 점유 셀 이웃 검사로 제거하며, 같은 평면의 면을 큰 직사각형으로 합친다. 부위별 닫힌 끝면은 남긴다. 격자 표면의 signed volume과 셀 부피 합이 일치함을 검사했다. 기본 신체의 대칭 정점, GLB의 축 방향 flat normal·퇴화 삼각형·UV 범위·Nearest 샘플러도 검사했다. 모델·텍스처 공유와 충돌 독립성은 기존 런타임 테스트에서 확인했다.

## 실제 수행한 검사

- 수정 전 git HEAD GLB와 관절·부모 계층·rest TRS·9개 소켓·루트·AABB 노드 변환이 정확히 일치한다.
- 저장된 `.blend` 8개를 다시 열어 메시 수, 삼각형 수, Flat Shading, modifier 없음, 내장 텍스처와 Closest 설정을 확인했다.
- Python 캐릭터·외형·자세·마을·UI 관련 61개 테스트 통과. 전체 170개 중 169개 통과.
- 전체 테스트의 유일한 실패는 `test_old_assets_unchanged_and_source_qa`. `platform_single.mtl`의 기존 SHA256 기록 불일치에서 실패하며 배경 OBJ/MTL 기록도 불일치한다. 이 파일들은 이번 작업에서 수정하지 않았다. 이 검사를 완화하거나 과거 기록을 덮어쓰지 않았다.
- 웹 단위 테스트 20개, Vite 프로덕션 빌드 통과. `starter-appearance.mjs`, `player-base.mjs`, `creation-check.mjs` 통과. 브라우저 pageerror 없음.
- 두 실제 앱의 생성·마을 화면을 렌더링했다. 웹은 입력을 통한 외형 순환, 저장·복원, 이동·웅크리기·점프와 8개 상태 매핑을 검사했다. Python은 컨트롤러·PlayerVisual을 통해 웅크리기와 로프의 Idle/Walk 매핑을 확인했다.
- 대표 외형 3조합의 4방향·5상태 캡처를 시각 확인했다. 눈과 앞머리의 여백을 확보했고 허리·뒤꿈치·두상과 헤어 사이의 겹친 면을 수정했다. 본래 존재하던 그림자 맵의 줄무늬·계단 aliasing은 일부 확대 캡처에 남는다.

## 확인하지 않은 범위

108개 외형 조합의 모든 애니메이션 프레임·카메라 각도를 전수 검사하지 않았다. 모든 자세에서 관통이 전혀 없다는 보장은 하지 않는다. 실제 로프 구간 전체를 수동 플레이하거나 모바일·여러 GPU에서 성능을 측정하지 않았다. 웹 호출 수는 에셋 primitive 기준이며 직접 계측한 draw calls는 Python OpenGL 결과다. 이번 검증에서 멀티플레이 전체 코스 브라우저 재완주는 수행하지 않았다.

## 재생성

프로젝트 루트에서 순서대로 실행한다.

```powershell
& 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe' --background --python tools/build_player_base.py
& 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe' --background --python tools/build_starter_appearance.py
& 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe' --background --python tools/audit_voxel_sources.py
python -B tools/validate_voxel_player.py
```

`python/`에서 `python -B -m platformer.preview_player_base`, 이어서 `python -B -m platformer.preview_starter`로 캡처·실제 호출 계측·비교 이미지를 갱신한다. before 이미지는 수정 전 보관본이다. 웹 개발 서버 실행 후 `web/`에서 위 3개 `.mjs`를 실행한다. 실제 앱 화면 캡처는 `python -B -m platformer --hidden --frames 4 --save <별도 검증 저장 파일> --screenshot <PNG>`를 사용했다.
