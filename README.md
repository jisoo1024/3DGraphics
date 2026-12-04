# P3 Starter Pack

2스테이지의 Python·웹 공통 5구간 구현, 배치표와 검증 결과: [인내의 숲 2단계](docs/patience-stage2/README.md).

P3에서 3D 작품을 만들 때 출발점으로 쓰는 팩입니다. 들어 있는 것:

- **에셋:** Kenney 키트 7개(모델 622개), HDRI 3장, PBR 텍스처 4세트, 효과음 22개(게임에 사용)와 효과음 라이브러리 489개(`assets/sounds/library/SOUNDS.md`)
- **실행되는 예제 장면:** 도로로 둘러싸인 공원, 양옆 주택가, 동서쪽 상점가가 있는 작은 마을입니다. 캐릭터를 움직이면 강아지가 다가와 반갑게 인사하고, 공을 던지면 물어 옵니다. 마우스로 물체를 고르거나 땅을 눌러 걸어갈 수 있고, 집과 나무에 부딪힙니다. 오른쪽 위에는 미니맵이 있습니다
- **두 가지 구현:** Python + OpenGL 트랙과 three.js(WebGL) 트랙. 둘 중 프로젝트에 맞는 쪽을 고르세요

| Python + PyOpenGL | three.js |
|---|---|
| ![python](docs/python.png) | ![web](docs/web.png) |

## 1. 트랙 고르기

두 트랙은 같은 `scene.json`을 읽고, 같은 기능과 같은 강아지 행동을 구현합니다. 중간에 트랙을 바꿔도 장면은 그대로 옮겨집니다.

| | Python + PyOpenGL (`python/`) | three.js (`web/`) |
|---|---|---|
| 렌더링 | 직접 작성한 GLSL 셰이더 (Blinn-Phong, shadow map, skinning) | three.js가 처리 (PBR, HDRI 환경광, 그림자) |
| 장점 | 파이프라인 전체가 내 코드. 수업에서 배운 알고리즘을 직접 구현하기 좋음 | 적은 코드로 보기 좋은 결과. 브라우저 링크로 바로 시연 |
| 이런 프로젝트에 | 셰이더 효과, 직접 만든 shadow/texture/BVH/CSG, 렌더링 기법 비교 | 상호작용이 많은 작품, 게임, 웹 전시, 많은 에셋과 애니메이션 |
| 필요한 것 | Python 3.10 이상, uv | 웹 브라우저, 로컬 서버(Python 하나면 됨), 인터넷(three.js를 CDN에서 받음) |

## 2. 실행

### Python 트랙

```bash
cd python
uv sync          # 처음 한 번: pygame-ce, PyOpenGL, numpy 설치
uv run python -m platformer
```

### 3D 인내의 숲 (플랫폼 게임)

실행 → 캐릭터 선택 → 게임 시작 → 모드 선택 → 별빛나무 마을 → 두 스테이지 도전 → 결과 → 마을로 이어집니다.
캐릭터를 여러 명 생성할 수 있으며, 생성 후 선택 화면으로 돌아와 새 캐릭터가 선택됩니다. 게임 메뉴의 **캐릭터 선택**으로 돌아올 수 있습니다.
기존 **pygame-ce + PyOpenGL + NumPy** 엔진을 유지하며, Python 트랙의 공통 렌더러와
GLB 로더를 재사용합니다. 외부 모델·텍스처·음원 없이 기본 도형과 생성 효과음으로 실행됩니다.
기존 `main.py`의 마을 예제와 `web/` 트랙은 별도로 유지됩니다.

```powershell
cd python
uv sync
uv run python -m platformer
# 자동 테스트
uv run python -m unittest discover -s platformer -t . -v
```

Python 3.10 이상, OpenGL 3.3 지원 그래픽 환경이 필요합니다. 의존성은
`python/pyproject.toml`의 `pygame-ce>=2.5`, `PyOpenGL>=3.1.7`, `numpy>=1.26`입니다.
uv 없이 설치한다면 `python -m pip install pygame-ce PyOpenGL numpy` 후
`python -m platformer`로 실행할 수 있습니다 (`python/` 폴더 기준).

| 조작 | 동작 |
|---|---|
| WASD | 카메라 수평 방향 기준 이동, 대각선 속도 정규화 |
| Space | 새 입력에 한 번 점프 / 로프에서 놓고 점프 |
| 마우스·휠 | 3인칭 시점 회전·거리 조절, 지형에 맞춰 카메라 거리 보정 |
| E | 가장 가까운 유효 시설·NPC 이용 / 로프 잡기 (한 번 누르면 한 번 실행) |
| 로프에서 Shift / Ctrl | 상승 / 하강, 동시에 누르거나 놓으면 정지 |
| 지상에서 Ctrl | 엎드리기, 놓으면 일어서기 (낮은 천장에서는 유지) |
| 발판 위에서 Ctrl + Space 새 입력 | 현재 발판 한 층 내려가기 (최하단 바닥 제외) |
| 내려갈 수 있는 발판 아래에서 점프 | 위로 통과하고, 떨어질 때 윗면에 착지 |
| Esc | 일시정지·커서 해제 / 일시정지에서 재개 |
| Tab·왼쪽 클릭 | 플레이 중 커서 해제·고정 / 다시 고정 |
| F3 | FPS·접지·수직 속도·상태·충돌체 디버그 표시 |

마을에는 이끼바늘 상점·숲의 기록판·이름의 샘이 있고, 숲 입구에서 기존 도전을 시작합니다.
도움말·설정·사운드·종료는 하단 HUD와 Esc 메뉴에서 이용합니다. 시설 창을 열면 이동과
다른 상호작용을 멈추며, 닫기 또는 Esc로 돌아옵니다. 다른 창으로 전환하면 자동으로 일시정지합니다.

**캐릭터와 마을 데이터**

- 무료 생성: 얼굴·헤어·상의·하의·신발을 선택하고 한글·영문·숫자 2~12자의 닉네임을 입력합니다.
  SDL 한글 조합 입력을 지원하며 앞뒤 공백을 제거합니다. 색상은 기존 모델에 반영하고,
  모델 준비중 옵션은 이름과 선택값으로 확인합니다. 서버가 없어 중복 이름 검사는 하지 않습니다.
- 저장 버전 3은 닉네임·외형·메소·구매·장착·최고 기록을 캐릭터별로 보관하고 환경 설정을 공통으로 유지합니다.
  버전 1·2의 기존 캐릭터는 첫 슬롯으로 이전하며 이전 전 원본을 백업합니다. 새 캐릭터의 메소는 **0**이며 시작 지급은 없습니다.
  웹의 기존 저장 키와 Python의 `save.json` 경로는 그대로 사용합니다. [선택 화면·저장 이전 검증](docs/character-selection-validation/README.md)
- 상점은 치장만 판매하며 부위·가격·보유·장착 상태와 모델 준비 여부를 표시합니다.
  메소 차감과 지급, 장착은 저장 성공 시에만 함께 반영합니다. 준비중 치장도 구매·장착 데이터가 유지됩니다.
- 랭킹 창은 빈 상태 또는 **이 기기의 실제 개인 최고 기록**만 표시합니다. 공용 서버 순위가 아닙니다.
  `ranking.LocalRanking`을 교체해 추후 서버 조회를 연결할 수 있습니다.
- 이름의 샘은 새 이름과 **1,500 메소** 비용을 최종 확인한 뒤 변경합니다. 같은 이름·잘못된 형식·잔액 부족은
  거절하고, 저장 실패 시 이름과 메소를 바꾸지 않습니다. 확인 요청은 한 번만 처리합니다.
  변경된 이름은 머리 위 이름표·하단 프로필·기록판에 즉시 반영됩니다.
- `character.py`: 외형 옵션/모델 바인딩·닉네임 규칙, `inventory.py`: 치장 상품,
  `village.py`: 시설·NPC·나무집·다리·로프·충돌 배치, `village_visual.py`: 교체 가능한 기본 도형/기존 에셋 조립,
  `town_ui.py`: 생성/입력/시설 UI, `session.py`·`economy.py`: 저장 성공 후 거래 반영을 담당합니다.
  기존 연결부는 `game.py`·`input.py`·`ui.py`·`hud.py`·`progress.py`·`save.py`,
  모델 색상 연결은 `visuals.py`·공통 `renderer.py`, 마을 구분은 `stages.py`·`world.py`입니다.
  검증은 `test_village.py`·`verify_village.py`에 추가하고 기존 게임·UI·정밀 이동 테스트와
  `verify_hud.py`·`verify_posture.py`를 캐릭터 생성 이후의 흐름에 맞췄습니다.
- 마을의 바닥은 단단한 단일 충돌체, 가지·다리는 내려갈 수 있는 발판입니다. 기존 이동·점프·로프·엎드림·
  Ctrl+Space를 유지합니다. 마을 로프는 발판 옆으로 배치해 밑면에 막히지 않고 올라갈 수 있습니다.
- Blender 작업은 필요하지 않았습니다. 나무집·NPC 모자·다리·빛 장식은 기본 도형과 기존 나무/캐릭터 에셋이며,
  정식 건물·외형 모델과 공용 랭킹·닉네임 중복 검사 서버는 추후 연결 대상입니다.

검증 (`python` 폴더): `python -B -m unittest platformer.test_village` 및
`python -B -m platformer.verify_village`. 후자는 별도 임시 저장으로 신규 생성과 재접속,
실제 키 입력 이동·세 시설 접근·구매·입력 차단·닉네임 변경을 실행하며 결과는
`docs/village-validation/report.json`과 같은 폴더의 스크린샷에 저장합니다.
검증의 두 번째 접속에서만 쓰는 메소/개인 기록은 명시적인 테스트 데이터이며 실제 시작 보상이 아닙니다.

**코스와 게임 규칙**

- 1스테이지는 0.704 × 0.704의 좁은 발판을 밟아 12.4m 정상까지 오르는 정밀 점프 탑입니다.
- 2스테이지는 같은 크기의 발판에 원숭이·예고 후 돌출되는 가시/창·옆쪽 로프를 조합하고
  13.05m 정상까지 올라갑니다. 두 코스 모두 기본 점프만으로 통과할 수 있습니다.
- 1스테이지 정상의 하늘색 포털, 2스테이지 정상의 분홍 꽃에 도착하면 전환·완료됩니다.
- 원숭이 머리 위의 노란 표시는 공격 예고입니다. 바나나는 발사 시점의 목표를 향한 탄도로
  움직이고, 지형 충돌·피격·수명 종료 시 제거됩니다. 동시에 최대 24개만 유지합니다.
- 피격은 0.18초 경직과 1초 무적을 적용하며, 캐릭터 빛·깜박이는 외곽선으로 표시합니다.
  가시는 위·옆으로 튕기고 공중 관성이 유지됩니다. 바나나는 수평 넉백만 적용합니다.
- 낙하는 중력으로 계속 진행하며 실제로 닿은 하단 발판 또는 최하단 바닥에서 이어집니다.
  마지막 발판·가까운 발판으로 이동시키는 보정은 없습니다. 맵 밖으로 완전히 이탈할 때만
  현재 스테이지의 하단 시작점으로 복귀합니다. 이전 스테이지로 돌아가지 않습니다.
  일시정지 중에는 시간·물리·투사체·음악을 함께 정지합니다.
- 2스테이지 완료 시 기본 100메소에 시간 보너스를 더합니다. 보너스는
  `max(0, 240 - 클리어 초) × 2`, 최대 총 보상은 600메소입니다. 도전 포기에는 보상이 없고
  한 도전에는 한 번만 지급합니다. 빠른 기록은 최고 기록으로 저장합니다.
- 상점의 모자 2개·색상 3개·등 장식 1개를 구매·장착·해제할 수 있습니다.
  잔액 부족·중복 구매를 막으며 같은 슬롯에는 하나만 장착합니다. 능력치는 바뀌지 않습니다.

**설정과 데이터 수정 위치**

| 파일 | 책임 |
|---|---|
| `platformer/game.py` | 창·메인 루프·입력·장면 연결 |
| `platformer/controller.py` | 이동·점프·고정 120Hz 물리·충돌·넉백·로프 상태 |
| `platformer/stages.py` | 두 코스, 도착 구역, 원숭이 주기·속도·사거리·방향, 가시·로프 |
| `platformer/level.py` | 과거 이동 데모·컨트롤러 회귀 테스트 데이터 (현재 코스는 stages.py) |
| `platformer/world.py`, `hazards.py` | 원숭이·투사체·가시·로프·연속 충돌 검사 |
| `platformer/config.py` | 보상·투사체·가시 충격·로프 속도·기본 설정 |
| `platformer/progress.py`, `session.py` | 화면·도전 시간·보상·장면 수명 관리 |
| `platformer/inventory.py`, `save.py` | 치장·구매·장착·저장 검증 |
| `platformer/visuals.py`, `geometry.py` | 충돌과 분리된 모델·치장·기본 도형 |
| `platformer/resources.py`, `audio.py` | 모델·음원 로딩 및 대체 처리 |
| `platformer/ui.py`, `camera.py`, `input.py` | 한글 UI·카메라 충돌·마우스 |

HUD는 빈 미니맵 창·목표 알림·시스템 메시지·HP/MP/레벨 임시 표시·메뉴 키캡으로 구성됩니다.
HP/MP/레벨은 아직 게임 로직에 연결되지 않은 UI 전용 값입니다.
창 크기 변경, 실제 정보 연결, 설정 위치와 결과 스크린샷은 [HUD 문서](docs/platformer-hud.md)를 참고하세요.

UI는 고전 MMORPG풍의 이중 입체 테두리·은색 제목 레일·주황색 이름 탭·광택 버튼을 공유합니다.
상점은 작은 아이템 슬롯과 상인 초상화가 있는 목록 창이며, NPC 대화는 픽셀 초상화와 짧은 대화창을 사용합니다.
아이콘·초상화는 프로젝트용 도형으로 직접 그려 캐시하고, 색상·테두리는 `hud.py`의 `Theme`에서 조절합니다.
`python -B -m platformer.verify_ui_style`로 실제 게임의 UI 조작과 작은 창을 검증할 수 있습니다.
새 결과 화면은 `docs/maple-ui-validation/`에 저장하며 게임 로직·저장 형식은 변경하지 않았습니다.

기존 이동 테스트 장면은 `platformer/demo.py`에 보존했습니다.
이동 속도·점프 높이·최고점 시간·공중 조작·복귀 높이·넉백은 `MovementSettings`에서 조절합니다.
현재 가시의 예고·돌출·정지·복귀 시간은 `hazards.py`의 `PulseSpike`에서 조절합니다.
가시 속도·가속·마찰·경직·무적은 모두 `MovementSettings`에 있습니다. [물리 설정과 검증](docs/platformer-physics.md)을 참고하세요.
로프는 `rope_speed`, 보상은 같은 파일의 `GameSettings`에서 조절합니다.
발판의 최소·최대 좌표는 X=좌우, Y=높이, Z=앞뒤이며, 발판 윗면은 최대 Y입니다.
기본 진행 방향은 -Z입니다. 코스를 수정하면 `stages.py`의 검증 경로 `route`도 함께 갱신하세요.

**저장과 폰트**

Windows 기본 저장 위치는 `%LOCALAPPDATA%/ForestOfPatience/save.json`, 그 밖의 환경은
`~/.local/share/ForestOfPatience/save.json`입니다. 리소스 폴더와 분리되어 있습니다.
버전·메소·보유·장착·최고 기록·BGM/SFX 볼륨·마우스 감도·그림자 설정을 저장합니다.
임시 파일에 기록·flush/fsync 후 교체하며, 손상된 파일은 가능한 경우
`save.corrupt-<시간>.json`으로 백업하고 기본값으로 시작합니다. UI에 복구·저장 실패 안내를 표시합니다.
테스트용 저장은 `--save 경로`로 분리할 수 있습니다.

한글은 `assets/font/Maplestory Light.ttf`를 본문에,
`assets/font/Maplestory Bold.ttf`를 제목과 큰 글씨에 우선 사용합니다.
메이플스토리 폰트가 없으면 Windows 맑은 고딕 또는 설치된 한글 시스템 폰트를 사용합니다.
`assets/fonts/NotoSansKR-Regular.ttf`를 제공해도 됩니다. 한글 폰트를 찾지 못하면
기본 폰트와 영문 메뉴·조작 안내로 전환합니다.

**GLB 모델·재질 교체**

`assets/platformer/models.example.json`을 `assets/platformer/models.json`으로 복사하면
포함된 캐릭터·절벽·나무 모델을 연결할 수 있습니다. JSON의 경로는 `assets/models/` 기준입니다.
사용 가능한 주요 역할은 `character`, `platform`, `monkey`, `banana`, `spike`, `rope`,
`obstacle`, `tree`, `hat`, `back`입니다. 예:

```json
{
  "character": "forest/character.glb",
  "platform": "forest/platform.glb",
  "monkey": "forest/monkey.glb",
  "banana": "forest/banana.glb"
}
```

Blender에서는 미터 단위, 적용된 회전·스케일, 캐릭터 발바닥 중앙 원점을 권장합니다.
Blender의 Z-up 장면을 glTF 내보내기로 변환하고 게임 좌표는 Y-up, 캐릭터 전방은 +Z로 맞춥니다.
glTF 2.0의 **GLB 형식**으로 내보내고 기본 색상용 PNG/JPEG를 포함하면 별도 변환 없이 읽습니다.
외부 텍스처를 쓰면 GLB가 참조하는 상대 경로를 유지하세요. 모델은 지정한 시각 크기에 맞춰
축별로 스케일하므로 원형 비율을 유지하려면 `visuals.py`의 지정 크기도 모델에 맞추세요.
캐릭터의 `idle`, `walk`, `jump` 클립이 있으면 상태에 맞춰 재생합니다.

기본 색상·텍스처와 금속성·거칠기 **상수 값**을 읽어 기존 Blinn–Phong 조명에 근사 적용합니다.
방향광·환경광·그림자를 사용합니다. 완전한 PBR, 노멀맵·금속성/거칠기 텍스처,
투명 재질, 압축 GLB 확장, morph target은 구현 범위에 포함하지 않습니다.
스킨은 최대 32관절입니다. 모델 로딩 실패는 기본 도형으로, 누락된 텍스처는 흰 텍스처와
기본 색상으로 대체하고 원인을 로그에 남깁니다. 시각 모델과 충돌체는 별개입니다.

**음원 교체**

아래 파일을 제공하면 사용합니다. 제공되지 않은 음원은 다운로드하지 않습니다.

```text
assets/audio/platformer/
  lobby.ogg          # 생성 화면·마을 (기존 파일명 유지, .wav/.mp3도 검색)
  stage1.ogg         # 1스테이지
  stage2.ogg         # 2스테이지
  jump.wav          # 점프
  land.wav          # 착지
  hit.wav           # 피격
  purchase.wav      # 구매
  clear.wav         # 클리어
  throw.wav         # 던지기
  respawn.wav       # 낙하 복귀
```

`assets/sounds/login.wav`를 로그인·캐릭터 생성 화면에서,
`assets/sounds/map.wav`를 마을·스테이지에서 반복 재생합니다.
마을·스테이지 전환 시 같은 곡은 처음부터 다시 시작하지 않으며 일시정지·볼륨 설정을 따릅니다.
Python에서는 기본 BGM 파일이 없으면 위 경로의 장면별 음원을 사용합니다.
사용자가 제공한 다른 음원도 위 이름으로 배치할 수 있습니다. BGM이 없으면 무음,
효과음이 없으면 짧은 생성음을 사용합니다. 오디오 장치가 없어도 게임은 계속 실행됩니다.
볼륨은 설정에서 BGM·효과음을 따로 조절하고 저장합니다.

**검증과 웹 실행 범위**

자동 테스트 61개로 기존 이동·점프·착지·옆면/머리 충돌·저프레임·낙하 복귀에 더해
원숭이 예고·탄도·투사체 제한/제거·피격/무적·가시 도약·로프·카메라 충돌·두 코스 도달,
일시정지·보상 중복 방지·구매·슬롯 교체·저장 복원/손상 복구·리소스 대체·오디오 전환을 검증했습니다.
30FPS 입력 시뮬레이션으로 실제 장애물을 포함한 두 코스를 연속 클리어하는 통합 테스트도 통과합니다.
실제 OpenGL 숨김 창에서 외부 아트 없이 **439프레임, 14.62초 클리어, 550메소 지급·저장**을 확인했고,
로비·상점·설정·플레이·결과 화면 및 실제 GLB 교체·누락 모델 대체의 화면을 확인했습니다.
사람의 키보드·마우스 직접 플레이 감각과 음원 청음은 검증하지 않았습니다.

```powershell
# python/에서 실행: 별도 저장 파일을 사용하는 재현 가능한 자동 클리어
uv run python -m platformer --hidden --autoplay --fps 0 --frames 1500 --save platformer/test-output/check.json --screenshot platformer/test-output/results.png
# 낮은 실제 렌더 FPS로 플레이 / 외부 리소스 없는 대체 경로
uv run python -m platformer --play --fps 5
uv run python -m platformer --resources platformer/test-output/empty-assets
```

이 게임의 **웹 버전은 구현·검증하지 않았습니다.** 현재 데스크톱 pygame/OpenGL 루프를
브라우저에서 실행하는 경로는 없습니다. 저장소의 기존 `web/`는 마을 예제입니다.
웹 게임으로 제공하려면 기존 three.js 트랙에 스테이지 데이터를 JSON으로 공유하고,
고정 물리·게임 상태·원숭이/투사체·로프·상점/UI를 이식하며, 저장은 localStorage,
입력은 Pointer Lock, 오디오는 브라우저 재생 허용 흐름으로 연결해야 합니다.
별도 웹 포팅·브라우저 검증 작업이 필요합니다.

### three.js 트랙

브라우저는 보안 때문에 `file://`로 연 페이지에서 모델 파일을 읽지 못합니다. 그래서 로컬 서버가 필요합니다.

```bash
# P3-Starter-Pack 폴더(이 README가 있는 곳)에서
python -m http.server 8000
```

브라우저에서 http://localhost:8000/web/ 을 엽니다. VS Code Live Server를 써도 됩니다. 이때도 서버의 루트는 `P3-Starter-Pack` 폴더여야 합니다(`web/`은 `../assets`, `../scene.json`을 읽습니다).

### 조작 (두 트랙 같음)

| 키 | 동작 |
|---|---|
| W A S D | 이동 (카메라 기준 방향) |
| Shift | 달리기 |
| F | 공 던지기 (카메라가 보는 쪽으로) |
| E | 손 흔들기 |
| 마우스 왼쪽 클릭 | 물체 선택(노랗게 빛남), 땅이나 미니맵을 누르면 그곳으로 걸어감 |
| 마우스 왼쪽 드래그 | 카메라 회전 |
| 휠 | 확대, 축소 |
| B | 충돌 영역(collider) 보기 |
| M | 소리 끄기, 켜기 |
| F12 | 스크린샷 |
| Esc | 종료 (Python) |

## 3. 기본으로 구현된 것

- **glTF(GLB) 불러오기:** 노드 계층, base color(색 값과 텍스처). Python 트랙은 `gltf.py`에 로더를 직접 구현했습니다(외부 라이브러리 없음).
- **애니메이션:** 노드 TRS keyframe 보간(위치, 크기는 선형, 회전은 slerp), 동작 사이 cross-fade
- **GPU skinning:** 사람 캐릭터는 skinned mesh입니다(관절 7개). 강아지는 부위별 rigid 애니메이션입니다.
- **조명:** 태양(directional light), 거리 안개, ACES tone mapping. 주변광은 Python 트랙이 하늘과 땅 색의 hemisphere ambient와 Blinn-Phong, three.js 트랙이 HDRI 환경광과 PBR(MeshStandardMaterial)
- **그림자:** 플레이어를 따라다니는 shadow map(2048²). Python 트랙은 3×3 PCF를 셰이더에 직접 구현, three.js 트랙은 PCFSoftShadowMap
- **3인칭 카메라:** 플레이어를 부드럽게 따라가는 orbit 카메라
- **충돌:** 집, 차, 울타리는 AABB를 바닥에 투영한 사각형, 나무는 줄기 크기의 원. 캐릭터(원)를 밀어내는 방식이라 벽을 따라 미끄러집니다(`physics.py` `push_out`, `physics.js` `pushOut`). 꽃, 풀, 길처럼 낮은 물체는 막지 않습니다.
- **공:** 중력과 semi-implicit Euler 적분, 땅과 벽에서 튀기(반발 계수), 굴러가며 느려지기(마찰)
- **마우스 picking:** 화면 좌표에서 카메라 ray를 만들고 모든 물체의 AABB와 slab 방법으로 교차 검사. 가장 가까운 물체를 고르고, 땅이 더 가까우면 그 점으로 걸어갑니다(클릭 이동). 벽에 막혀 0.6초 동안 못 가면 멈춥니다.
- **미니맵 HUD:** 위에서 내려다보는 직교 카메라로 장면을 한 번 더 그려 오른쪽 위 viewport(240×240 px, 가로세로 48 m)에 넣습니다. `glViewport`와 `glScissor`(three.js는 `setViewport`, `setScissor`)로 그리는 영역을 제한하고, 북쪽이 위입니다. 노란 화살표는 플레이어, 흰 선은 카메라 시야, 주황 점은 강아지, 빨간 점은 공, 초록 고리는 클릭 이동 목표입니다. Python 트랙은 지도 안에 걸치는 물체만 그리고(AABB culling), three.js는 frustum culling이 자동입니다.
- **효과음:** 발소리(잔디와 포장도로를 구별), 공 던지기, 공 튀기기(땅, 벽), 강아지 짖기, 선택과 이동 클릭. 소리마다 세계 좌표가 있어 거리에 따라 작아지고(inverse 거리 모델) 좌우로 나뉩니다(equal-power panning). 귀는 캐릭터 머리에 두고 카메라 방향으로 돌립니다. 소리 목록과 음량은 `assets/sounds/sounds.json`.
- **강아지 행동:** 아래 상태 기계

### 강아지 상태 기계 (`python/actors.py`, `web/actors.js`)

```
WANDER ──플레이어가 6 m 안──▶ NOTICE ──0.5초──▶ APPROACH ──1.5 m까지 접근──▶ GREET ──2.6초──▶ FOLLOW
  ▲  (집 주변 산책)          (멈춰서 쳐다봄)      (달려옴)                (깡충 3번, 춤추며 한 바퀴)   (졸졸 따라옴)
  │                                                                                              │
  └────────────────────────── 플레이어가 11 m 넘게 멀어짐 (Shift로 달려 따돌리기) ───────────────────┘

공을 던지면 (어느 상태에서든, 플레이어가 11 m 안에 있으면)
  CHASE ──공이 멈추고 입이 닿음──▶ RETURN ──플레이어 앞 1.5 m──▶ DROP ──1초──▶ FOLLOW
  (공을 쫓아 달림)                 (입에 물고 달려옴)              (내려놓고 꼬리 흔들기)
```

- 반경과 속도는 `Dog` 클래스 맨 위 상수입니다. 바꿔 가며 느낌을 조절해 보세요.
- 이벤트는 observer 패턴으로 연결합니다. 강아지가 인사를 시작하면 `on_greet`(JS는 `onGreet`), 플레이어가 공을 던지면 `on_throw`(`onThrow`)에 등록된 함수가 불립니다. 예제는 이것으로 플레이어가 손을 흔들게 하고, 강아지가 공을 쫓게 합니다.
- 효과음도 같은 방식입니다. `on_step`, `on_hit`(공), `on_bark`에 소리를 내는 함수를 등록했을 뿐이라, 게임 코드는 소리를 모릅니다. 새 소리를 붙이려면 이벤트에 함수 하나를 더 등록하면 됩니다.
- 한 번 인사한 뒤에는 따라다니기만 합니다. 멀리 떠났다가 다시 오면 또 인사합니다.

## 4. 장면 바꾸기: `scene.json`

```jsonc
{
  "kitScale": { "mini-characters": 2.2, "cube-pets": 0.55, "city-kit-suburban": 6.0, "car-kit": 1.4,
                "nature-kit": 3.0, "city-kit-roads": 8.0, "city-kit-commercial": 8.0 },
  "ground": { "size": 160, "color": "#7cb85a" },          // 색은 sRGB hex
  "sun": { "direction": [-0.45, -1.0, -0.35], "color": [1.0, 0.95, 0.85], "intensity": 2.0 },
  "player": { "model": "mini-characters/character-female-b.glb", "pos": [0, 0, 6], "rotY": 0 },
  "dog": { "model": "cube-pets/animal-dog.glb", "pos": [10, 0, -6], "home": [10, 0, -6], "wanderRadius": 4 },
  "props": [
    { "model": "city-kit-roads/road-straight.glb", "pos": [-8, -0.08, -16], "rotY": 0 },
    { "model": "city-kit-suburban/building-type-a.glb", "pos": [-48, 0, -27], "rotY": 0 },
    { "model": "nature-kit/tree_oak.glb", "pos": [12, 0, 3], "rotY": 40, "scale": 1.1 }
  ]
}
```

- 단위는 미터, y가 위쪽입니다. `rotY`는 y축 회전(도), `scale`은 키트 배율에 곱해집니다.
- 모델 경로는 `assets/models/` 아래 상대 경로입니다. 각 키트의 `Preview.png`에서 모델을 고르세요.
- **마을 격자:** 도로 타일 한 장이 8 m입니다. 타일 중심을 8의 배수 좌표에 두면 이어집니다. 차도 높이를 땅과 맞추려고 도로 타일은 `y = -0.08`에 둡니다(인도는 8 cm 높게 올라옵니다). `road-straight`는 `rotY` 0이면 동서 방향, 90이면 남북 방향입니다.
- **충돌 규칙:** 길, 타일처럼 낮은 것은 막지 않고, 나무, 가로등, 표지판, 파라솔은 줄기나 기둥만 막습니다(`physics.py`의 `SKIP`, `POLES`).
- **다른 장면 파일:** `CG_SCENE=my_scene.json uv run main.py`, 웹은 `?scene=my_scene.json`. 팩 폴더 기준 경로입니다.
- 캐릭터는 `mini-characters/character-*.glb` 20명 중에서, 강아지 자리에는 `cube-pets/animal-*.glb` 24종 중 아무거나 넣을 수 있습니다(애니메이션 이름이 같습니다).

## 5. 코드 구조

### `python/`

| 파일 | 내용 |
|---|---|
| `main.py` | 창, 입력, 게임 루프 |
| `gltf.py` | GLB 파서, 노드 계층, skin, 애니메이션 샘플링과 cross-fade (GL 코드 없음) |
| `renderer.py` | OpenGL 3.3 core: VAO 업로드, 셰이더, shadow map, AABB 선 그리기 |
| `scene.py` | `scene.json` 읽기, `Instance`(위치, 회전, 크기, AABB), collider 만들기, 코드로 만든 바닥과 공 |
| `physics.py` | 충돌(원 밀어내기), 공 물리, 마우스 ray와 AABB, 땅 교차 |
| `minimap.py` | 미니맵: 두 번째 카메라, viewport와 scissor, 아이콘, 지도 클릭 |
| `sound.py` | 효과음: pygame.mixer, 거리 감쇠, 좌우 패닝, 녹화용 믹스 |
| `camera.py` | perspective, look-at, ortho 행렬과 3인칭 카메라 |
| `actors.py` | `Player`, `Dog` (상태 기계) |

### `web/`

| 파일 | 내용 |
|---|---|
| `index.html` | import map(three.js 0.170.0), 화면 안내 |
| `main.js` | 렌더러, 조명, HDRI, 모델 배치, 카메라, 입력, picking, 루프 |
| `actors.js` | `Animator`(AnimationMixer 감싸기), `Player`, `Dog` |
| `physics.js` | `physics.py`와 같은 충돌, 공, picking |
| `minimap.js` | `minimap.py`와 같은 미니맵. 아이콘은 layer 1에 두어 미니맵 카메라만 그림 |
| `sound.js` | `sound.py`와 같은 효과음. `THREE.AudioListener`, `THREE.PositionalAudio`. 브라우저는 첫 클릭이나 키 입력 뒤에 소리를 켭니다 |

### 시연 각본 `docs/demo.json`

시간별 동작 목록입니다. 두 트랙 모두 이 각본을 재생할 수 있습니다. 같은 입력에 대한 결과를 비교하거나 시연 영상을 만들 때 씁니다.

- Python: `CG_DEMO=../docs/demo.json uv run main.py` (Windows PowerShell은 `$env:CG_DEMO="../docs/demo.json"; uv run main.py`). `CG_REC=demo.mp4`를 더하면 ffmpeg로 영상을 저장합니다.
- three.js: http://localhost:8000/web/?demo=../docs/demo.json

## 6. 확장 아이디어 (수업 내용과 연결)

| 주제 | 해 볼 만한 것 |
|---|---|
| 텍스처 (W99 Texture Mapping) | `assets/textures`의 PBR 세트로 바닥에 albedo, normal, roughness 입히기. tangent space normal map 직접 구현 |
| 조명과 재질 (W12) | 낮과 밤 전환, 가로등 point light 여러 개, HDRI 바꾸기, cascaded shadow map |
| 가시성과 BVH (W10, W11) | AABB로 view frustum culling, 마우스 클릭 picking(ray와 AABB 교차), BVH로 가속 |
| 게임 패턴 (W13) | 강아지 여러 마리, 쓰다듬기(근접 트리거), 겁 많은 고양이(같은 상태 기계로 반대 행동), 꽃 모으기와 점수, 저장과 불러오기 |
| CSG와 SDF (W14) | SDF로 만든 오브젝트를 장면에 섞기, 레이마칭 하늘이나 물 |
| 애니메이션 | 발이 땅에 맞는 걸음(속도와 동작 재생 속도 맞추기), 점프와 중력, 자동차 운전(`drive` 동작, 바퀴 노드 회전) |
| 충돌과 길 찾기 | 회전된 물체의 OBB 충돌, 공과 캐릭터의 충돌, 클릭 이동에 A* 길 찾기(지금은 직선으로 가다 막히면 멈춤) |
| 소리 | 배경 소리(새, 바람, 차 소리)를 구역별로, 강아지 발소리, 소리가 벽에 가려지면 작아지기(ray로 가림 검사), 도플러 효과 |
| 미니맵 | 카메라 방향으로 돌아가는 지도, 원형 마스크, 확대와 축소, 지나간 길 표시, 안개 낀 미탐험 지역 |
| 선택 | AABB 대신 삼각형 단위 ray 교차(정확한 picking), 선택한 물체 드래그로 옮기기, 장면 편집기 |

## 7. 알아 둘 점

- **Python 트랙 성능:** 물체가 아주 많아지면 Python의 draw call 비용이 커집니다. 같은 모델을 많이 쓰면 instancing(`glDrawElementsInstanced`)을 해 보세요. GL 오류를 추적할 때는 `main.py` 위쪽의 `OpenGL.ERROR_CHECKING`을 `True`로 바꾸세요(대신 느려집니다).
- **Python 트랙 재질:** base color만 씁니다. normal, roughness 맵은 확장 과제로 남겨 두었습니다.
- **three.js 트랙:** 같은 skinned 캐릭터를 여러 번 배치할 때는 `SkeletonUtils.clone`을 써야 합니다(예제 `place()`가 이미 그렇게 합니다).
- **에셋 라이선스:** `ASSETS.md`를 보세요. 코드로 만든 던지기 소리 두 개(earshot, MIT)를 빼면 모두 CC0입니다.

## 8. 모듈형 배경 나무

Blender 원본은 `assets/blender/background_trees.blend`에 있습니다. 독립 메시 5종과
메시를 공유하는 5단 조립 예시를 포함하며, 기존 장면의 오브젝트도 보존합니다.
`assets/models/background/`에는 각 모듈의 OBJ·MTL·GLB·JSON과 `tree_kit.json`이 있습니다.
별도 텍스처 없이 재질 색상을 사용합니다.

| 모듈 | 파일 이름 앞부분 | 정점 | 삼각형 |
|---|---|---:|---:|
| Tree_Base | tree_base | 346 | 516 |
| Tree_Trunk_Mid | tree_trunk_mid | 303 | 438 |
| Tree_Top | tree_top | 230 | 364 |
| Tree_Branch_Attach | tree_branch_attach | 70 | 114 |
| Tree_Vine_Attach | tree_vine_attach | 100 | 180 |

현재 버전은 갈색 나무 형태를 굵은 초록색 덩굴 여러 가닥이 비틀려 올라가는 형태로 수정한
버전입니다. Mid의 최대 폭·깊이는 1.4 × 1.0이며 연결부는 기존 1.2 × 0.8을 유지합니다.
Top은 넓은 수관 대신 위로 뻗는 덩굴 끝과 작은 잎으로 마감합니다. 기존 모델 이름과 경로는
호환성을 위해 유지했습니다. 이전 나무 버전은 `assets/backups/background_trees_wood_v1/`에 있습니다.

게임은 Y-up, Blender는 Z-up입니다. Base 높이는 0.8, Mid는 1.5, Top은 1.4입니다.
Base를 Y=0에 놓으면 Mid i의 위치는 `Y=0.8+1.5*i`, Top은
`Y=0.8+1.5*mid_count`입니다. 전체 높이는 `2.2+1.5*mid_count`입니다.
연결부는 정확히 같은 단면·색상이며, 맞닿는 뚜껑 면은 제거했습니다.
Base/Mid/Top을 조립해서 사용하고 모든 줄기의 회전과 배율을 맞추세요.
가지는 +X로 뻗으며 Y축 180도 회전으로 좌우를 바꿀 수 있습니다.
덩굴은 상단 부착점을 원점으로 -Y 방향으로 늘어집니다.

기존 `renderer`를 생성한 뒤 다음과 같이 배치할 수 있습니다.
`BackgroundTrees`는 장면당 한 번 생성하고, 반환된 인스턴스도 한 번 만들어 재사용하세요.
각 GLB는 한 번만 GPU에 업로드하며 배경 나무에는 충돌체를 만들지 않습니다.
현재 게임 스테이지는 아래 헬퍼로 배경 덩굴을 자동 배치합니다. 별도 장면에서도 사용할 수 있습니다.

```python
from platformer.background_trees import BackgroundTrees

trees = BackgroundTrees(renderer)
background = trees.assemble((8, -1, -12), mid_count=8, scale=2)
# 매 프레임 기존 렌더링 대상에 포함
drawn = existing_instances + background
```

`python/`에서 `./.venv/Scripts/python -m platformer.preview_background_trees`로
기존 게임 렌더러를 통한 미리보기를 생성합니다. 결과는
`docs/background-trees-validation/`의 `stack.png`, `seam.png`, `modules.png`에 저장됩니다.
같은 폴더의 `verification.json`과 `blender-inspection.json`에 연결부·내보내기·검증 결과가 있습니다.
참고 이미지는 대화에 첨부되지 않아 텍스트 설명을 기준으로 제작했습니다.

## 9. 인내의 숲 신규 게임 오브젝트

`assets/blender/forest_gameplay_assets.blend`의 `Forest_Gameplay_Asset_Gallery` 장면에
신규 모델 8종을 모았습니다. 기존 발판과 배경 덩굴 파일은 변경하지 않았습니다.
공략의 스크린샷은 `docs/forest-assets-validation/reference/`에 확인용으로 저장했습니다.
공략에서 별도 발사구를 확인하지 못해 `Spear_Housing`은 생략했습니다. BTS 진은 제작하지 않았습니다.

| 모델 | `assets/models/` 아래 경로 | 정점 | 삼각형 |
|---|---|---:|---:|
| Rope_Segment | interactables/rope_segment | 86 | 122 |
| Banana | obstacles/banana | 56 | 88 |
| Spear | obstacles/spear | 41 | 62 |
| Fixed_Spike | obstacles/fixed_spike | 29 | 42 |
| Lupin | characters/lupin | 221 | 348 |
| Player | characters/player | 127 | 188 |
| Portal | interactables/portal | 80 | 132 |
| Goal_Flowers | interactables/goal_flowers | 96 | 162 |

각 경로에 `.glb`, `.obj`, `.mtl`, `.json`이 있습니다. 캐릭터의 OBJ는 조립된 기본 자세이고,
`characters/lupin_parts/`, `characters/player_parts/`에는 관절 원점 기준의 부위별 OBJ·MTL도 있습니다.
JSON에는 실제 크기와 메시 통계, 렌더링과 분리한 충돌 범위, 관절 위치와 동작 키가 있습니다.
불투명 무광 재질 색상을 사용하므로 별도 PNG 텍스처는 필요하지 않습니다.
정점 수는 원본/OBJ 기준입니다. GLB는 Flat Normal과 재질 경계에서 정점이 분리될 수 있습니다.

게임은 Y-up, 전방은 +Z입니다. Player 높이는 기존 컨트롤러와 같은 1.4입니다.
밧줄은 높이 1.0씩 반복하고 양끝의 뚜껑 면을 제거했습니다. 바나나는 전체 바운드 중앙이 원점입니다.
창은 +Y로 길이 2.0이며 하단 중앙이 원점입니다. 네 방향은 같은 메시를 회전해서 사용합니다.
가시는 높이 0.5의 독립 모델입니다. 포털과 꽃은 JSON의 trigger AABB를 사용합니다.

기존 GLB 로더와 렌더러를 그대로 사용합니다. `ForestAssets`는 장면당 한 번 생성하고,
인스턴스를 반복 생성하지 않고 렌더 루프 밖에서 보관하세요.

```python
from platformer.forest_assets import ForestAssets, SpearTrap

kit = ForestAssets(renderer)
lupin = kit.instance('Lupin', (0, 0, 0), heading=180)
player_art = kit.instance('Player', (2, 0, 0))
rope_parts = kit.rope((-2, 0, 0), segments=5)
player_art.play('Walk')
# 매 프레임
player_art.update(dt)
lupin.play('Attack_Throw', restart=False)
for event in lupin.update(dt):
    if event['name'] == 'spawn_banana':
        banana = kit.instance('Banana', lupin.attachment('banana_hand'))
```

GLB는 부위별 강체 노드 계층을 저장하며, 동작은 JSON에서 읽어 `ForestInstance.node_world()`로
평가합니다. GLB만 일반 뷰어에서 열면 기본 자세로 보입니다. `Lupin`의 네 동작과
`Player`의 Idle/Walk/Jump/Fall/Land/Climb/Hit/Crouch를 Python에서 전환할 수 있습니다.
게임 캐릭터의 실제 위치·점프·등반·피격 상태와 동작을 연결하는 일은 호출 코드의 역할입니다.
바나나는 별도 모델이며 공격의 손 부착점에서 생성합니다.

`assets/platformer/forest_assets_test.json`의 attack_interval, phase_offset,
extend_duration, hold_duration, retract_duration, projectile_speed, knockback_direction,
knockback_strength를 별도 조절할 수 있습니다. 공격 타이밍은 모델 내부에 고정하지 않았습니다.
`SpearTrap`은 Up/Down/Left/Right 방향과 네 상태를 지원하며 완전히 숨겨지면 그리지 않습니다.
이동 중 창의 들어간 부분은 충분히 두꺼운 불투명 발판/호스트 내부에 배치해야 합니다.
보조 발사구나 자동 메시 클리핑은 제공하지 않습니다.

별도 테스트 장면 실행 (`python/` 기준):

```powershell
.\.venv\Scripts\python.exe -m platformer.forest_asset_scene
# 자동 검증 및 캡처
.\.venv\Scripts\python.exe -m platformer.forest_asset_scene --hidden --frames 420
.\.venv\Scripts\python.exe -m unittest platformer.test_forest_assets -v
```

실행 결과와 캡처는 `docs/forest-assets-validation/`에 있습니다. `generation.json`은 생성 결과,
원본 메시 검사와 기존 파일의 SHA-256을, `runtime.json`은 실제 OpenGL 테스트 실행 결과를 기록합니다.
74개 전체 테스트 통과 및 420프레임 실행, 바나나 2회 발사·2회 충돌을 확인했습니다.
이 기록은 에셋 제작 당시의 별도 테스트 결과입니다. 현재 메인 게임 적용 상태는 아래 10절을 따릅니다.

재사용 가능한 일괄 생성 스크립트는 `scripts/model_generators/forest_assets.py`입니다.
Blender MCP의 `execute_blender_code`로 실행하며, 출력 경로나 이름이 이미 존재하면 덮어쓰지 않고 중단합니다.
`finalize_forest_assets.py`, `repair_banana_export.py`, `pointify_hazards.py`는 이번 제작 중 수정 내역을
재현하는 보조 스크립트이며, 현재 완성본에 다시 실행할 필요가 없습니다.

## 10. 현재 메인 게임: 분기형 숲 점프맵

2026-12-03 맵 확장: [경로·검증 문서](docs/course-routes.md),
[전체 경로도](docs/course-routes-validation/route-plan.png),
[실제 게임의 끊어진 다리](docs/course-routes-validation/python-stage1-gap.png).

이제 `python -m platformer`로 실행하는 실제 게임에 Player, Lupin, Banana, Rope_Segment,
주기형 Spear/Fixed_Spike, Portal, Goal_Flowers와 배경 덩굴을 연결했습니다.
모델 파일은 변경하지 않고 기존 로더·렌더러와 메시 캐시를 재사용합니다.
발판은 기존 통나무 모델을 윗면 범위 안에 축소하고, 정확한 크기의 초록 사각 윗면을 추가합니다.
보이는 윗면과 물리 AABB의 X/Z 범위가 같으며, 장식 돌출부를 보고 착지 범위를 오판하지 않습니다.
Player의 대기 자세 가로 실루엣은 충돌 폭 0.64에 맞춰졌습니다.

두 코스 모두 52×52m 바닥 위 중앙 갈림길에서 동·서·남·북 네 경로로 출발합니다.
경로는 높이를 올리며 중앙의 상단 합류 지점으로 돌아온 뒤 정상으로 이어집니다.
각 방향에 끊어진 다리가 하나씩 있으며, 하단 재도전 발판 3개와 최하단 바닥도 유지합니다.
일반 발판 윗면은 캐릭터 발 충돌 폭·깊이의 2.2배인 1.408 × 1.408m입니다.
중앙 갈림길·상단 합류 지점은 2×2m입니다. 다리 양끝은 방향에 맞춰 회전한 1.6×1.8m이며
사이에 실제 충돌면이 없는 2.4m 구간을 둡니다.
걷기만 하면 아래 바닥으로 떨어지고 점프해야 건널 수 있습니다.
넓은 하단 발판에서는 일부 높이를 잃고 재도전하며, 다른 경로로 떨어지면 최하단까지 내려갑니다.
하단 발판에서 정상 경로로 돌아갈 수 있는 위치는 `Stage.rejoin_indices`에 기록했습니다.
이 값은 검증용 입력 파일럿이 사용하는 경로 정보이며 실제 플레이어 위치를 보정하지 않습니다.

점프 높이 2.2, 최고점 0.5초, 수평 최대 속도 4.5, 중력 17.6을 유지했습니다.
착지 높이에 따른 하강 시각은 `(jump_speed + sqrt(jump_speed**2 - 2*gravity*rise))/gravity`이며
`stages.jump_metrics()`는 지상 첫 틱·공중 가속을 반영하며 기본값은 정지 출발입니다.
달리기 출발은 `initial_speed=4.5`, 가장자리 이동 거리는 `takeoff_distance`로 명시합니다.
분기 구간의 발판 중심 간격은 약 3.4~5.4m입니다. 긴 점프는 가장자리에서 출발하고,
착지 전에는 반대 방향 입력으로 제동합니다. 중간 발판을 건너뛰는 정상 방향 지름길은
최대 이동 속도와 점프 체공 시간으로도 도달할 수 없는 간격으로 배치했습니다.
착지는 발 충돌 상자와 발판이 실제로 겹칠 때만
발생하며, X/Z를 발판 중앙으로 옮기지 않습니다. 120Hz swept 축 충돌이 먼저 닿는 윗면을 선택합니다.

2스테이지 원숭이는 5.2초·5.8초 주기로 바나나를 던지며 0.65초 전에 노란 표시와 준비 자세를 보입니다.
발사 위치는 루팡의 던지는 손 관절에서 계산합니다. 가시/창은 4.8·5.2·5.0초 주기이고,
예고 0.65초 → 돌출 0.2초 → 유지 0.55초 → 복귀 0.3초 → 안전 대기를 반복합니다.
가시는 들어간 상태와 예고 중에 피해를 주지 않습니다. 피격 넉백은 3.5m/s로 0.18초,
무적은 1초입니다. 이 동안 같은 장애물에 연속으로 밀리지 않습니다.

카메라는 낙하를 따라갑니다. 얇은 공중 발판 때문에 갑자기 확대되지 않도록,
실제 게임에서는 바닥과 큰 벽만 카메라 충돌 대상으로 사용합니다.
WASD·Space·마우스·E·Esc·Tab·F3 조작과 상점·저장·보상·스테이지 전환은 그대로 사용합니다.

```powershell
cd C:\Users\jisoo\project\3DGraphics\python
.\.venv\Scripts\python.exe -m platformer
# 바로 시작 / 2스테이지부터 연습
.\.venv\Scripts\python.exe -m platformer --play
.\.venv\Scripts\python.exe -m platformer --play --stage 2
# 실제 게임에서 WASD 누름·뗌 입력만으로 두 코스 자동 검증
.\.venv\Scripts\python.exe -m platformer --autoplay --hidden --fps 240 --save ../docs/precision-validation/save.json --capture-dir ../docs/precision-validation/game
.\.venv\Scripts\python.exe -m unittest discover -s platformer -t . -v
```

조정 위치:

- `stages.py`: `PLATFORM_RATIO`, `ROUTE_1`, `ROUTE_2`, 하단 발판, 원숭이 간격·속도·위상, 가시 주기.
- `controller.py`: `MovementSettings`의 점프·이동·공중 제동·넉백·무적.
- `hazards.py`: `PulseSpike`의 예고·돌출·유지·복귀·위험 영역.
- `camera.py`: 시야각·거리·피치, `game.py`: 카메라 충돌 대상 필터.
- `resources.py`, `visuals.py`: 정확한 착지 윗면과 에셋 배치·동작 연결.

`test_precision.py`는 가장자리 겹침/미스, 빠른 낙하의 첫 충돌, 같은 출발점에서 조종에 따른
주 경로 발판·재도전 발판·0m 바닥 착지, 피격 후 낙하, 바닥에서 재등반,
하단 발판 6곳의 경로 합류, 두 스테이지 전환과 30·60·120fps 키보드 입력 클리어를 검증합니다.
맵 확장 검증은 `test_routes.py`, 웹 `tests/routes.test.js`와 `tests/routes.mjs`를 사용합니다.
최신 캡처와 실행 결과는 `docs/course-routes-validation/`, 이전 정밀 맵 기록은 `docs/precision-validation/`에 있습니다.
