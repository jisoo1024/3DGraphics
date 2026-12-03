# 참고 이미지 기반 모델 수정

제공된 세 장의 이미지를 게임의 입체 복셀 모델로 해석해 적용했다.

- 이미지 1: 원숭이의 큰 둥근 귀, 넓은 크림색 주둥이와 얼굴, 밝은 배, 짧은 팔다리, 뒤로 말린 꼬리를 재구성했다. 손에 든 바나나는 팔 관절을 따라 움직이며 던진 직후에는 숨긴다.
- 이미지 2: 검정 가르마 머리, 파란 눈, 큰 머리와 짧은 팔다리, 연하늘색 상의, 갈색 반바지, 베이지 신발을 기본 외형으로 적용했다.
- 이미지 3: 흰 상의와 보라 스카프·짧은 창을 `보라 스카프와 창` 상의 선택으로 추가했다. 파란 반바지와 보라색 장화를 함께 선택하면 참고 복장이 된다. 창은 장식 모델이다.

웹과 Python은 동일한 GLB/얼굴 텍스처/의상 매니페스트를 사용한다. 저장된 외형 선택 ID는 유지했다. 캐릭터 몸체는 1,172 삼각형, 스카프와 창 상의는 644 삼각형, 원숭이는 6,664 삼각형이다. 캐릭터 컨트롤러의 충돌 크기(너비 .64, 높이 1.4), 관절·소켓, 원숭이의 투사체 발사 기준점은 유지했다. 원숭이 GLB·OBJ와 모델 메타데이터 경계는 함께 갱신했다.

## 결과 화면

- [정면 비교](front.png)
- [입체 각도 비교](three-quarter.png)
- [스테이지 1 실제 렌더링](../stage-validation/stage1.png)
- [스테이지 2 실제 렌더링](../stage-validation/stage2.png)

## 검증

- Python `test_player_base`, `test_starter_appearance`, `test_forest_assets`, `test_precision`: 통과. 의상의 5종 애니메이션 관절 추종, 창의 손 소켓 부착, 원숭이 손 소품 변환, 공용 모델 캐시, 충돌 크기, 내보낸 GLB/OBJ 경계와 삼각형 수 확인.
- 웹 `npm test`: 31개 통과.
- `node tests/reference-models.mjs`: 두 복장과 원숭이 렌더링, 장식 창·바나나의 연결, 브라우저 오류 없음. [상세 결과](report.json)
- `node tests/stage-browser.mjs`: 입력 자동화로 두 스테이지 완료. 스테이지 1 피격 0회, 스테이지 2 필수 가시 반동 3회, 양쪽 재생성 0회. [상세 결과](../stage-validation/browser-report.json)
- `npm run build`: 성공. 기존 폰트 경로 및 번들 크기 경고는 남아 있다.

모델 원본: `assets/blender/player_base.blend`, `assets/blender/character_items/*.blend`, `assets/blender/lupin_reference.blend`.
재생성 스크립트: `tools/build_player_base.py` → `tools/build_starter_appearance.py`; 원숭이는 `tools/build_reference_lupin.py`.
수정 전 모델 백업: `assets/backups/reference-models-before/`.
