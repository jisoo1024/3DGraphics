# 모듈형 기본 캐릭터 v1

웹과 파이썬 게임의 플레이어 및 캐릭터 생성 미리보기에 적용했다. 기존 `player.glb`는 마을 NPC용으로 유지한다. 기본 신체는 민머리·무표정 상태로 독립 보존하고, 기본 헤어·얼굴·의상은 별도 에셋으로 장착한다. 제작한 옵션과 파일 경로는 [기본 외형 세트](starter-appearance.md)를 참고한다. 기존 임시 모자·등 장식 도형과 미제작 무기는 표시하지 않는다.

## 파일

- Blender 원본: `assets/blender/player_base.blend` (텍스처 내장)
- 게임 모델: `assets/models/characters/player_base/player_base.glb` (텍스처·5개 애니메이션 내장)
- 외부 편집용 텍스처: 같은 폴더의 `player_base_albedo.png`
- 장착·관절·충돌·애니메이션 규격: 같은 폴더의 `player_base.json`
- 재생성: `tools/build_player_base.py`
- 실제 게임 렌더러 미리보기: `docs/player-base-validation/turnaround.png`, `animations.png`

높이 1.4, 두상 높이 0.64인 약 2.19등신이다. 0.02 간격의 관절 로컬 격자로 두상·볼·턱·몸통·손·발을 계단형으로 제작했다. 기존 관절의 격자 밖 rest 위치는 이동하지 않는다. 좌우 대칭인 Head, Torso, LeftArm, RightArm, LeftLeg, RightLeg는 각각 독립 메시다. 원본은 570개 쿼드 / GLB는 1,140삼각형, 컬러 패스 6 draw calls이다. 공통 `tools/voxel_surface.py`에서 내부 면을 제거하고 같은 평면의 노출 면을 greedy 병합한다. 정점은 용접하며 관절 끝의 닫힘 면은 유지한다. Flat normals, 재질 1개, 무늬 없는 따뜻한 피부색의 256×256 Albedo 1장만 사용한다. Subdivision, 법선·금속·거칠기 텍스처는 없다.

## 좌표·충돌

기존 `python/gltf.py`, `platformer/controller.py`, 발판 GLB 규격을 확인했다. 게임은 오른손 Y-up, +Z 정면, 1단위=기존 게임 1단위이다. 캐릭터 자신의 왼쪽은 +X이다. Blender에서는 `(x, -z, y)`로 저장하며, GLB 내보내기에서 Y-up으로 변환한다. `PlayerRoot`의 원점은 발바닥 중앙 `(0,0,0)`이며 스케일은 1이다.

충돌은 `MovementSettings.half_width=.32`, `height=1.4`를 그대로 사용한다. 기본 AABB min `(-.32,0,-.32)`, max `(.32,1.4,.32)`이다. `AABB_Collider`는 메시 없는 Cube 표시 Empty이며 일반 렌더링과 그림자에 포함되지 않는다. `MotionRoot`와 형제이므로 관절 애니메이션을 상속하지 않는다. 모델 bounds로 충돌을 재계산하면 안 된다. 큰 두상은 AABB에서 좌우로 0.06씩 시각적으로 돌출한다.

`PlayerBaseInstance.collider()`는 위치와 컨트롤러 설정만 사용한다. 회전·시각 스케일·애니메이션·소켓에 영향을 받지 않는 월드 정렬 AABB를 반환한다. 기존 웅크리기 규칙(높이 .4 및 전환)은 컨트롤러 소유이며, 실제 연동 시 `body_height`를 복사한다. 새 에셋은 5개 상태를 제공한다. 웅크리기는 Idle 포즈를 실제 body_height에 맞춰 축소하고, 로프 이동은 Walk 포즈(정지 시 시간 정지), 공중 피격은 Fall 포즈를 사용한다. 두 버전의 기존 컨트롤러는 유지한다.

## 공통 관절 계층

```text
PlayerRoot
├─ AABB_Collider (비렌더링)
└─ MotionRoot
   ├─ TorsoJoint → Torso
   │  ├─ HeadJoint → Head / HairSocket / FaceSocket / HatSocket
   │  ├─ LeftArmJoint → LeftArm / LeftHandSocket
   │  ├─ RightArmJoint → RightArm / RightHandSocket
   │  └─ BodySocket / BackSocket
   ├─ LeftLegJoint → LeftLeg / LeftFootSocket
   └─ RightLegJoint → RightLeg / RightFootSocket
```

Idle/Walk/Jump/Fall/Land는 공통 rigid joint 계층을 사용한다. Blender NLA 트랙은 상태 이름으로 묶었으며 원본을 열면 rest pose로 보이도록 mute했다. 확인하려는 상태의 트랙만 각 관절에서 unmute하고 해당 타임라인을 재생한다. 게임 GLB에도 같은 이름의 표준 애니메이션을 내장했다. 프로젝트의 rigid animation evaluator는 JSON 클립을 사용한다. 이동·점프 궤적은 컨트롤러가 담당하며 모델 애니메이션이 물리 위치를 바꾸지 않는다.

## 장착 규격

모든 향후 아이템은 `player_base_v1` 규격과 스케일 1을 사용한다. 소켓의 축은 기본 자세에서 게임 축과 동일하다. 위치는 JSON의 `parent_local_position`에 기록되어 있다. 소켓에 붙이는 아이템의 원점은 해당 장착점이다.

| 슬롯 | 결합 방식 |
|---|---|
| Hair | HairSocket에 독립 메시 연결 |
| Face | Head의 기존 UV를 사용하는 Albedo 교체 |
| Hat | HatSocket |
| Top | TorsoJoint 및 필요하면 좌우 ArmJoint를 공유하는 별도 모델 |
| Bottom | TorsoJoint / 좌우 LegJoint를 공유하는 별도 모델 |
| Shoes | 좌우 FootSocket, 좌우 별도 메시 |
| Cape | BackSocket |
| Accessory | BodySocket (다른 위치는 별도 슬롯 규격 확장) |
| Weapon | LeftHandSocket 또는 RightHandSocket |

Top/Bottom처럼 여러 관절을 따라가는 아이템은 같은 이름·부모·rest transform의 관절을 사용하고 기본 캐릭터의 관절 행렬을 공유한다. 1개 소켓에만 전체 의상을 붙이면 팔·다리를 따라가지 않는다. 교체 아이템은 `assets/models/character_items/<slot>/<item_id>/` 아래 GLB·JSON·PNG, 원본은 `assets/blender/character_items/` 아래 별도 `.blend`로 관리한다. 슬롯 미장착은 빈 참조로 두고 draw list에 추가하지 않는다. 기본 신체는 모든 슬롯이 비어 있어도 자체 GLB만으로 표시된다. 이번에는 아이템 파일이나 임시 치장 메시를 만들지 않았다.

게임에서 강체 아이템의 월드 행렬은 `base.socket_matrix('HairSocket') @ item_local_matrix`로 얻는다. 이 행렬은 부모 관절 애니메이션과 캐릭터 위치·회전을 포함한다. 모델·텍스처는 캐시하고 인스턴스의 변환만 분리한다. 충돌 계산에 아이템 bounds를 합치지 않는다.

## 얼굴 텍스처 교체

정면 중앙의 연속 UV 패널은 PNG 좌상단 기준 x=8..120, y=8..120 영역이다. Blender UV에서는 u=8/256..120/256, v=136/256..248/256이며 glTF의 v축 변환은 exporter가 처리한다. 머리 정면 UV는 패널 안쪽으로 여백을 두고 배치했다. 실제 보이는 정면 높이는 두상의 평평한 중앙 구간이다.

기본 PNG를 복제하고 이 패널에만 성형 픽셀을 그린다. 다른 피부 영역은 유지한다. 교체본은 하나의 256×256 아틀라스이며 얼굴용 오버레이 메시나 별도 표정 오브젝트는 필요 없다. 다른 인스턴스 외형이 같이 바뀌지 않도록, 향후 외형 시스템에서 성형별 material/texture 참조를 캐시하고 인스턴스에 선택적으로 연결한다. 기본 파일은 패널 전체가 피부색이다.

Blender Image Texture는 Closest이고 GLB의 min/mag sampler는 모두 NEAREST(9728)이다. 기존 로더와 렌더러는 이 설정을 읽어 해당 아틀라스에만 min/mag GL_NEAREST를 적용하도록 확장했다.

## 실행·검증

프로젝트 루트에서 Blender 재생성:

```powershell
& 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe' --background --python tools/build_player_base.py
```

`python/`에서:

```powershell
python -B -m unittest platformer.test_player_base platformer.test_controller platformer.test_platform_asset -v
python -B -m platformer.preview_player_base
```

코드에서 에셋 생성:

```python
from platformer.player_base import PlayerBaseAssets
kit = PlayerBaseAssets(renderer)  # 한 번만 생성, GLB/텍스처 업로드 공유
base = kit.instance()
base.pos[:] = controller.pos
base.body_height = controller.body_height
base.play('Walk', restart=False)
base.update(dt)
drawn = [base]  # 미장착 아이템은 추가하지 않음
```

`source-mesh-qa.json`에는 원본 부위별 정점·쿼드·중복 정점·flat 상태가 기록된다. `render-report.json`은 실제 OpenGL 텍스처 필터 값과 렌더 캡처 목록을 기록한다. 자동 검증은 좌우 대칭, 발바닥 원점, GLB 예산·UV·5개 클립, 9개 소켓의 관절 상속, 모델 공유, 회전·시각 스케일·상태·웅크리기 높이에 따른 충돌 독립성을 확인한다.

## 웹·파이썬 적용 검증

파이썬 `Resources.base_player()`는 모델을 한 번 업로드하고 `PlayerVisual` 인스턴스 간에 공유한다. 웹은 `PlayerBase` 역할을 기본 `Actor`로 사용하고, 마을 NPC의 `Player` 역할은 유지한다. 플레이어의 생성·마을·스테이지 경로 모두 새 모델을 사용한다.

2026-12-03 voxel 개정의 검증 범위와 결과는 [검증 보고서](starter-appearance-validation/validation.md)를 따른다. 기본 모델의 6개 메시·1,140삼각형·9개 소켓·Nearest 필터·모델 공유·충돌 독립성, 기존 8개 게임 상태 대응과 키보드 이동·웅크리기·점프를 브라우저에서 확인했다. Python 관련 테스트 61개, 웹 단위 테스트 20개, 브라우저 검증 3종 및 Vite 프로덕션 빌드는 통과했다. Python 전체 170개 중 169개는 통과했고, 이번 수정에 포함되지 않은 배경·발판 에셋의 과거 SHA256 검사 1개는 실패했다.

적용 화면 및 검증 결과는 `docs/player-base-validation/integration/`에 저장했다. 웹 전용 적용 검증은 개발 서버 실행 후 `web/`에서 `node tests/player-base.mjs`, 생성 화면 검증은 `npm run test:creation`으로 다시 실행할 수 있다.
