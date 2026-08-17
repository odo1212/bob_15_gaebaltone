# Gyulman AR Demo

웹캠으로 사람의 포즈를 인식해서 `귤맨` 외형을 실시간으로 씌우는 개발톤용 데모 프로젝트입니다.

## 핵심 기능

- MediaPipe Pose 기반 사람 포즈 추적
- `IDLE -> TRANSFORMING -> GYULMAN` 상태 머신
- 양손 들기 제스처로 변신 트리거
- 머리, 몸통, 팔, 다리, 망토 파츠 오버레이
- 간단한 변신 이펙트(링, 플래시, 파티클)
- 표정 전환과 액션 포즈 강조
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
│  ├─ pose_tracker.py
│  ├─ renderer.py
│  └─ state_machine.py
├─ generate_assets.ps1
├─ main.py
├─ requirements.txt
├─ run_demo.bat
└─ README.md
```

## 빠른 실행

1. Python 3.10 이상 설치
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
- 양손 손목이 코보다 충분히 위로 올라가면 변신 시작
- 변신 중 약 1.5초 동안 이펙트 재생
- 변신 완료 후 `GYULMAN` 상태에서 오버레이 유지
- 한 손을 크게 흔들거나 팔을 높이 들면 `power` 표정과 액션 스타 표시
- `R` 키: 상태 초기화
- `Q` 또는 `ESC`: 종료

## 실제 사용자 스프라이트로 교체하는 법

현재 `assets/generated`에는 바로 실행 가능한 기본 귤맨 파츠가 들어 있습니다. 사용자가 만든 최종 시트를 적용하려면 아래 파일만 같은 이름으로 교체하면 됩니다.

- `head_shell.png`
- `face_happy.png`
- `face_power.png`
- `torso.png`
- `left_arm.png`
- `right_arm.png`
- `left_leg.png`
- `right_leg.png`
- `cape.png`
- `action_star.png`

권장 규칙:

- 배경은 투명 PNG
- 파츠는 세로 방향 기준으로 정렬
- 팔/다리는 길쭉한 단일 파츠
- 얼굴은 머리 쉘 위에 얹는 별도 PNG

## 발표용 설명

이 프로젝트는 웹캠으로 사람의 골격을 추적한 뒤, 각 관절 위치에 맞춰 캐릭터 파츠를 회전·확대해 합성하는 실시간 AR 캐릭터 변신 데모입니다. 사용자가 양손을 들어 변신 제스처를 만들면 상태 머신이 `TRANSFORMING`으로 바뀌고, 짧은 이펙트가 재생된 뒤 `GYULMAN` 상태에서 귤맨 외형이 사용자 몸 위에 실시간으로 입혀집니다.

## 시연 시나리오

1. 실행 후 카메라 앞에 선다
2. 기본 골격 가이드가 잡히는지 확인한다
3. 양손을 머리 위로 올려 변신을 시작한다
4. 변신 이펙트 후 귤맨 외형이 몸에 맞춰 따라오는 것을 보여준다
5. 한쪽 팔을 크게 들거나 흔들어 표정/액션 강조를 보여준다

## 참고

- 첫 실행 전 `assets/generated`가 비어 있으면 `generate_assets.ps1`를 한 번 실행해 PNG를 생성할 수 있습니다.
- 이 환경에서는 Python 런타임이 설치되어 있지 않아 실제 실행 테스트는 못 했습니다. 대신 바로 실행 가능한 코드 구조와 에셋, 패키징 파일까지 같이 구성했습니다.
