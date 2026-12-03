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

기본 신체는 1,140삼각형이다. 기본 장착 조합은 헤어 814 + 상의 400 + 하의 104 + 신발 136을 더해 총 2,594삼각형이다. 실제 OpenGL 호출을 계측한 결과 캐릭터당 컬러 패스 14회, 그림자 패스 14회로 총 28 draw calls였다. 각각의 voxel은 오브젝트가 아니며 관절별 표면 메시로 병합한다. 모델·텍스처 캐시는 기존 런타임을 유지하고 인스턴스의 변환과 재질 선택만 분리한다. Flat Shading, Nearest 필터, 작은 아틀라스를 사용하며 PBR 맵이나 Subdivision은 사용하지 않는다.

신체·헤어·의상은 모두 0.02 간격으로 제작한다. 두상과 얼굴은 약 2.19등신에 맞춰 큰 눈·두 개의 작은 하이라이트·작은 입·볼 색을 사용한다. 코는 생략했다. 정면 UV는 두상의 ±0.38을 얼굴 패널에 정투영하므로 계단형 두상에서도 늘어나지 않는다. 밤색은 짧은 머리, 은빛은 단발, 물결은 긴 옆머리와 비대칭 앞머리로 구분한다. `brown`, `silver`, `wave` 등 저장 ID는 바꾸지 않았고 `silver`만 새 `hair_bob` 메시를 사용한다. 기본 신체에는 얼굴·헤어·옷을 합치지 않는다.

## 파일

- 게임용 독립 GLB·관절 매핑 JSON·얼굴 PNG·공통 아틀라스: `assets/models/character_items/starter/`
- 옵션과 색상 매핑: 같은 폴더의 `manifest.json`
- 카테고리별 Blender 원본: `assets/blender/character_items/`의 `hair_short.blend`, `hair_bob.blend`, `hair_wave.blend`, `top.blend`, `bottom.blend`, `shoes.blend`, `boots.blend`
- 생성 스크립트: `tools/build_starter_appearance.py`
- 파이썬 런타임: `python/platformer/starter_appearance.py`
- 웹 런타임: `web/src/starter-appearance.js`
- 적용 이미지·보고서: `docs/starter-appearance-validation/`

메시는 관절·소켓 로컬 좌표로 저장한다. 각 모델 JSON의 `bindings`가 메시 이름을 기본 캐릭터의 노드 이름에 연결한다. 소매는 ArmJoint, 바지는 LegJoint, 신발은 FootSocket, 헤어는 HairSocket에 연결한다. 기존 런타임이 소켓을 포함한 노드 행렬을 처리하므로 별도 변환 코드가 필요하지 않다. 얼굴 PNG는 전체 피부 아틀라스를 복제하여 얼굴 영역에만 픽셀을 추가한 파일이다.

## 검증

최신 결과와 미확인 범위는 [검증 보고서](starter-appearance-validation/validation.md)를 참고한다. Python 관련 테스트 61개와 웹 단위 테스트 20개, 브라우저 외형·기본 신체·생성 화면 검증, 프로덕션 빌드는 통과했다. Python 전체 테스트는 169/170 통과이며, 기존 보호 에셋 해시 검사 1개 실패를 별도 기록했다. 실제 OpenGL 렌더링에서 세 가지 외형 조합, 방향별 실루엣, 다섯 애니메이션, 웅크리기·로프 상태를 확인했다. 브라우저에서는 외형 교체, 소켓 연결, Nearest 필터, 생성 후 마을 적용, 저장 복원과 이동·웅크리기·점프를 확인했다.

`python/`에서 `python -B -m platformer.preview_starter`로 조합 미리보기를 다시 렌더링할 수 있다. 웹 개발 서버를 실행한 뒤 `web/`에서 `node tests/starter-appearance.mjs`를 실행하면 브라우저 적용을 검증한다.
