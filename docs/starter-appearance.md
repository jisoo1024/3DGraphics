# 기본 외형 세트

웹과 파이썬 버전의 캐릭터 생성 화면·마을·스테이지에 적용했다. 기존 외형 ID와 저장 형식을 유지하며, 옵션을 바꾸면 바로 미리보기에 반영된다.

| 분류 | 옵션 |
|---|---|
| 헤어 | 밤색 숲 머리, 은빛 숲 머리, 물결 머리 |
| 얼굴 | 맑은 얼굴, 온화한 얼굴 |
| 상의 | 숲빛·하늘빛·장미빛 셔츠 |
| 하의 | 남색·모래색 바지 |
| 신발 | 밤색·푸른 신발, 요정 장화 |

헤어는 독립 메시이고 얼굴은 기본 Head의 UV에 적용하는 256×256 Albedo 교체 방식이다. 상의 몸통·소매, 하의와 신발의 좌우 부위는 `player_base_v1` 공통 관절 행렬을 사용한다. 걷기·점프·착지·웅크리기·로프 이동을 따라가며 AABB는 기존 규격을 그대로 사용한다. 임시 모자·등 장식은 이번 세트에 포함하지 않았다.

기본 신체는 376삼각형으로 유지된다. 기본 장착 조합은 헤어 256 + 상의 204 + 하의 88 + 신발 144를 더해 총 1,068삼각형이다. 각 모델·텍스처는 캐시하고 인스턴스의 변환과 재질 선택만 분리한다. Flat Shading, Nearest 필터, 작은 픽셀 아틀라스를 사용하며 PBR 맵이나 Subdivision은 사용하지 않는다.

## 파일

- 게임용 독립 GLB·관절 매핑 JSON·얼굴 PNG·공통 아틀라스: `assets/models/character_items/starter/`
- 옵션과 색상 매핑: 같은 폴더의 `manifest.json`
- 카테고리별 Blender 원본: `assets/blender/character_items/`의 `hair_short.blend`, `hair_wave.blend`, `top.blend`, `bottom.blend`, `shoes.blend`, `boots.blend`
- 생성 스크립트: `tools/build_starter_appearance.py`
- 파이썬 런타임: `python/platformer/starter_appearance.py`
- 웹 런타임: `web/src/starter-appearance.js`
- 적용 이미지·보고서: `docs/starter-appearance-validation/`

메시는 관절 로컬 좌표로 저장한다. 각 모델 JSON의 `bindings`가 메시 이름을 기본 캐릭터의 관절 이름에 연결한다. 단일 모델을 통째로 몸통에 붙이지 않고, 소매는 ArmJoint, 바지·신발은 LegJoint를 따라간다. 기본 두상·신체 파일에는 옷이나 헤어를 합치지 않았다. 얼굴 PNG는 전체 피부 아틀라스를 복제하여 얼굴 영역에만 픽셀을 추가한 파일이다.

## 검증

파이썬 전체 테스트 170개, 웹 테스트 20개, 웹 프로덕션 빌드가 통과했다. 실제 OpenGL 렌더링에서 세 가지 외형 조합을 확인했고, 브라우저에서 헤어·얼굴·옷 변경, 관절 연결, Nearest 필터, 생성 후 마을 적용, 저장 후 복원을 확인했다. 기존 이동·웅크리기·점프 및 생성 화면의 IME·저장 실패 복구 검증도 통과했다.

`python/`에서 `python -B -m platformer.preview_starter`로 조합 미리보기를 다시 렌더링할 수 있다. 웹 개발 서버를 실행한 뒤 `web/`에서 `node tests/starter-appearance.mjs`를 실행하면 브라우저 적용을 검증한다.
