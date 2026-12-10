# Real2Sim

실기 데모에서 만든 로봇 시뮬레이션 벤치마크입니다. 각 환경은 로봇 컨트롤러, 식별한 응답 모델, 시뮬 장면, 초기 상태, 평가 규칙을 버전별로 제공합니다.

[English](README.md) · [환경 계약](docs/environment-contract.md) · [새 환경 추가](docs/adding-environments.md)

## 환경

| 환경 | 최신 버전 | 가이드 |
| --- | --- | --- |
| [LGE Demo Padlock](environments/lge-demo-padlock/README.ko.md) | 0.1.1 (사내 프리뷰) | [설치와 실행](environments/lge-demo-padlock/README.ko.md#실행) · [데이터셋 생성과 평가](environments/lge-demo-padlock/docs/padlock-workflow.ko.md) |

## 저장소 구조

- `src/config_sim_bench/`에 공통 레지스트리, Python API, `simbench` CLI를 둡니다. 환경별 실행 어댑터는 그 아래 `environments/`에 둡니다.
- `environments/<환경 ID>/`에 환경별 설치 문서, 데이터 생성·평가 방법, 빌드 도구와 검증 결과를 둡니다. `versions/<버전>/`에서 릴리스 매니페스트와 번들 체크섬을 확인할 수 있습니다.
- 루트의 `docs/`와 `tools/`에는 공통 계약, 환경 추가 가이드, 패키징·검증 도구를 둡니다.

설치는 환경별 가이드를 따르고, 설치된 환경은 `simbench list`로 확인합니다. 같은 조건에서 결과를 비교하려면 환경 버전과 평가 프로토콜을 고정합니다.

환경마다 버전을 독립적으로 올립니다. GitHub Release 태그는 `<환경 ID>-v<버전>`을 사용하고, 번들은 해당 버전의 저장 경로에 게시합니다.
