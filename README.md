# Dual Gyulman AR Demo

웹캠으로 사람의 포즈를 인식해서 `귤맨` 외형을 실시간으로 씌우는 개발톤용 데모 프로젝트입니다.

## 핵심 기능

- MediaPipe Pose 기반 사람 포즈 추적
- `IDLE -> TRANSFORMING -> GYULMAN` 상태 머신
- 한 손 제스처로 `오렌지 귤맨` / `민트 귤맨` 슈트 선택
- 양손 들기 제스처로 선택한 슈트의 변신 트리거
- 머리, 몸통, 팔, 다리, 망토 파츠 오버레이
- 간단한 변신 이펙트(링, 플래시, 파티클)
- 표정 전환과 액션 포즈 강조
- 슈트를 입은 상태에서 양손으로 플레이하는 30초 귤 수집 게임
- 7콤보 피버타임, 황금귤, 시간귤, 단계별 난이도
- 귤 코인, 최고 콤보, 결과 등급과 영구 기록 저장
- 한 판 3회 피버 달성 시 마법소녀 스타일의 `HIDDEN SUIT` 해금
- 오렌지·민트·히든 슈트별 고유 게임 능력
- Windows 기준 `python main.py` 또는 `py -3 main.py` 실행 구조

## 폴더 구조

```text
gyulman-ar-demo/
├─ assets/
│  ├─ generated/
│  │  ├─ head_shell.png
│  │  ├─ face_happy.png
│  │  ├─ face_power.png
│  │  ├─ torso.png
│  │  ├─ left_arm.png
│  │  ├─ right_arm.png
│  │  ├─ left_leg.png
│  │  ├─ right_leg.png
│  │  ├─ cape.png
│  │  └─ action_star.png
│  └─ README_ASSETS.md
├─ src/
│  ├─ app.py
│  ├─ assets.py
│  ├─ config.py
│  ├─ effects.py
│  ├─ game.py
│  ├─ game_ui.py
│  ├─ pose_tracker.py
│  ├─ renderer.py
│  ├─ save_data.py
│  ├─ sound.py
│  └─ state_machine.py
├─ tests/
│  └─ test_game.py
├─ GAME_DESIGN.md
├─ generate_assets.ps1
├─ main.py
├─ requirements.txt
├─ run_demo.bat
└─ README.md
```

## 빠른 실행

1. Python 3.12 설치
2. 패키지 설치

```bash
pip install -r requirements.txt
```

3. 실행

```bash
python main.py
```

또는

```bash
py -3 main.py
```

## 조작 방법

- 카메라 앞에 선다
- 화면 왼쪽에 보이는 손 하나만 들면 `ORANGE GYULMAN` 선택
- 화면 오른쪽에 보이는 손 하나만 들면 `MINT GYULMAN` 선택
- 선택된 슈트 이름과 하단 카드 테두리를 확인한다
- 양손 손목을 코보다 충분히 위로 들면 선택한 슈트로 변신 시작
- 변신 중 약 1.5초 동안 이펙트 재생
- 변신 완료 후 `GYULMAN` 상태에서 오버레이 유지
- 변신 완료 후 `G` 키를 누르면 30초 귤 수집 게임 시작
- 양팔을 어깨 높이로 펼쳐 1초 유지해도 게임 시작
- 손을 움직여 일반 귤을 받으면 코인과 콤보 증가
- 7콤보 달성 시 7초 동안 피버타임 발동
- 15코인부터 황금귤, 20코인부터 시간귤 등장
- 폭탄은 코인을 감소시키고 콤보를 초기화
- 결과 화면에서 양손을 들면 같은 슈트로 재도전
- 결과 화면에서 팔을 X자로 교차하면 슈트 선택으로 복귀
- 결과 화면에서 `S` 키를 누르면 `outputs/results`에 인증 이미지 저장
- 제한 시간이 끝난 뒤 `G` 키를 누르면 게임 재시작
- 한 손을 크게 흔들거나 팔을 높이 들면 `power` 표정과 액션 스타 표시
- `R` 키: 상태 초기화
- `1`, `2`: 오렌지/민트 슈트 선택
- 히든 슈트 해금 후 `3` 또는 가슴 앞 팔 X자: 히든 슈트 선택
- `Q` 또는 `ESC`: 종료

## 게임 규칙

- 일반 귤: `+1코인`, 피버 중 `+2코인`
- 황금귤: `+5코인`, 피버 중 `+10코인`
- 시간귤: 제한 시간 `+3초`
- 오렌지 슈트: 일반 귤이 20% 확률로 2코인, 폭탄 피해 3코인
- 민트 슈트: 한 판에 첫 폭탄 피해를 1회 방어
- 히든 슈트: 일반 귤 2코인, 황금귤 7코인, 6콤보 피버, 폭탄 피해 4코인
- 한 판에서 피버 3회 달성 시 히든 슈트가 영구 해금됨
- 누적 코인, 최고 기록, 해금 정보는 `save_data.json`에 자동 저장됨

상세 규칙과 밸런스는 `GAME_DESIGN.md`를 참고하세요.

## 테스트

```bash
python -m unittest discover -s tests -v
```

## 실제 사용자 스프라이트로 교체하는 법

현재 `assets/generated`에는 새 의상 PNG가 들어 있습니다. 1번 오렌지 슈트는 기본 파일을 사용하고, 2번 민트 슈트는 파일명에 `_stone`이 붙은 암석·푸른 결정 갑옷을 사용합니다. 3번 히든 슈트는 `hidden_` 파일의 머리띠, 드레스, 부츠와 지팡이를 사용합니다. 게임 아이템도 `item_` PNG를 사용합니다.

- `head_shell.png`
- `face_happy.png`
- `face_power.png`
- `torso.png`
- `left_arm.png`
- `right_arm.png`
- `left_leg.png`
- `right_leg.png`
- `head_shell_stone.png`
- `torso_stone.png`
- `left_arm_stone.png`
- `right_arm_stone.png`
- `left_leg_stone.png`
- `right_leg_stone.png`
- `hidden_headband.png`
- `hidden_torso.png`
- `hidden_left_leg.png`
- `hidden_right_leg.png`
- `hidden_staff.png`
- `item_normal.png`
- `item_golden.png`
- `item_time.png`
- `item_bomb.png`
- `cape.png`
- `action_star.png`

권장 규칙:

- 배경은 투명 PNG
- 파츠는 세로 방향 기준으로 정렬
- 팔/다리는 길쭉한 단일 파츠
- 새 헬멧에는 바이저가 포함되어 기존 얼굴 PNG를 별도로 겹치지 않음

## 발표용 설명

이 프로젝트는 웹캠으로 사람의 골격을 추적한 뒤, 각 관절 위치에 맞춰 캐릭터 파츠를 회전·확대해 합성하는 실시간 AR 캐릭터 변신 데모입니다. 사용자는 한 손을 들어 두 종류의 슈트 중 하나를 선택하고, 양손을 들면 상태 머신이 `TRANSFORMING`으로 바뀝니다. 이후 파츠가 순서대로 날아와 몸에 장착되고 `GYULMAN` 상태에서 선택한 외형이 실시간으로 유지됩니다.

## 시연 시나리오

1. 실행 후 카메라 앞에 선다
2. 기본 골격 가이드가 잡히는지 확인한다
3. 한 손만 들어 오렌지/민트 슈트가 바뀌는 것을 보여준다
4. 양손을 머리 위로 올려 선택한 슈트의 변신을 시작한다
5. 파츠가 하나씩 날아와 장착되고 몸을 따라오는 것을 보여준다
6. `G`를 누르고 양손으로 떨어지는 귤을 받는 게임을 시연한다
7. 귤과 폭탄의 점수 차이, 30초 제한 시간과 재시작을 보여준다

## 참고

- 첫 실행 전 `assets/generated`가 비어 있으면 `generate_assets.ps1`를 한 번 실행해 PNG를 생성할 수 있습니다.
- Windows에서는 Python 3.12 가상환경 사용을 권장합니다. `mediapipe==0.10.21`과 `opencv-contrib-python==4.11.0.86`을 사용하도록 버전을 고정했습니다.
