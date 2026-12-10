# LGE Demo Padlock

실제 demonstration으로 만든 사내 로봇 시뮬레이션 벤치마크 저장소입니다. 첫 환경은 **`lge-demo-padlock@0.1.1`**입니다.

[데이터셋 생성과 평가](docs/padlock-workflow.ko.md)

환경마다 로봇·컨트롤러, 궤적으로 식별한 응답 모델, 원본 demonstration S3 경로, 카메라·물체·초기 상태, 성공 판정과 평가 조건을 함께 고정합니다. 새 환경은 별도 manifest와 runtime을 등록하며, 다른 로봇에 Vega 설정을 자동으로 적용하지 않습니다.

## 실행

Linux / Python 3.12 / C++20 컴파일러가 필요합니다. 사내 AWS 계정으로 S3 접근을 인증한 뒤 아래 명령을 실행합니다. 기본 캐시 경로를 사용하는 예시이므로 `SIMBENCH_HOME`은 설정하지 않습니다. 상태만 확인하는 smoke에는 GPU가 필요 없습니다. RGB에는 EGL 또는 OSMesa가 필요합니다.

```bash
git clone https://github.com/configinc/real2sim.git
cd real2sim
python -m venv .venv
source .venv/bin/activate
pip install '.[dev]'
mkdir -p dist
aws s3 cp s3://configinc-praxis/action-model/doyeol/real2sim/environments/lge-demo-padlock/0.1.1/lge-demo-padlock-0.1.1.tar.gz dist/
simbench install dist/lge-demo-padlock-0.1.1.tar.gz --sha256 38c2ac964874d063d14390a46fff5db4854eb80660b2a768bdb3de9d877df35e
python ~/.cache/config-sim-bench/bundles/lge-demo-padlock/0.1.1/bootstrap/build_native.py ~/.cache/config-sim-bench/bundles/lge-demo-padlock/0.1.1
simbench smoke lge-demo-padlock --version 0.1.1
```

다른 머신에는 배포용 `tar.gz`와 SHA-256을 전달합니다. `simbench install ARCHIVE --sha256 HASH`로 검증·등록한 뒤, 출력된 BUNDLE 경로의 `bootstrap/build_native.py`로 네이티브 컨트롤러를 빌드합니다. 실행 시 원래 연구 폴더나 전체 demonstration 다운로드는 필요하지 않습니다. 캐시·등록 위치는 `SIMBENCH_HOME`으로 지정합니다.

```python
import config_sim_bench as bench
from config_sim_bench.cli import hold_action

if __name__ == "__main__":
    with bench.make("lge-demo-padlock", version="0.1.1", images=False) as env:
        obs, info = env.reset(seed=0, options={"episode_id": "02801f02"})
        obs, reward, terminated, truncated, info = env.step(hold_action(obs))
```

`reset/step/close`를 제공하고, 반환값은 Gymnasium 형식을 따릅니다. Gymnasium에 등록된 `Env` 클래스나 robosuite 플러그인은 아직 아닙니다. 액션은 양손 각각 `XYZ + XYZW quaternion + opening`인 16차원 절대 좌표입니다. `step`은 10 Hz이며 계산·전달 지연을 시뮬레이션 시간으로 고정합니다. 현재 API는 한 번에 pose 한 스텝을 발행합니다. 기존 모델의 chunk/RTC 실행과 비교할 때에는 별도의 버전 고정 어댑터가 필요합니다.

## 데이터와 평가

`environments/lge-demo-padlock/manifest.json`에 제작 궤적 80개와 공통 초기 자세용 실기 인퍼런스 기록 1개를 기록했습니다. 전체 ID, S3 경로, 원본/가공 기록 관계, manifest 해시, 원래 split과 dynamics fitting fold를 포함합니다. S3 경로 81개는 실제 객체 조회로 확인했습니다.

식별한 것은 주로 **명령을 주었을 때 로봇이 따라가는 응답**입니다. 모든 질량·관성·마찰을 데이터에서 식별한 모델이라는 뜻은 아닙니다. 정책 평가는 80개 전체로 fitting한 `h_all`을 사용합니다. 평가 시작 조건 20개는 생성된 정책 학습 데이터에서 제외했지만 dynamics fitting에서는 제외하지 않았습니다.

```bash
MUJOCO_GL=egl simbench evaluate lge-demo-padlock --version 0.1.1 --policy my_policy:act --images --output results/model-a.json
```

모델·환경 버전·해시·seed·에피소드별 성공 여부를 저장합니다. 단순 smoke 결과를 정책 성공률로 취급하지 않습니다.

첫 버전은 internal preview입니다. 현재 채택한 retained23 설정, 23 mm 삽입 게이트, 5° 회전 후 축방향 유지, 1 mm 인출 히스테리시스, 임시 열쇠 파지 weld를 그대로 보존합니다. 0.1.1의 실기 명령 replay는 51/80(기존 0.1.0은 54/80)이며, 71/71 정렬 oracle과 다릅니다. 카메라·형상 보정에 사용한 정확한 에피소드 부분집합은 추가 추적이 필요합니다. 캐비닛을 6 mm 뒤로 옮기되 자물쇠·고리의 초기 위치는 유지했습니다. 기존/수정 환경 모두 80회 전체 replay를 검증했습니다.

환경 추가·배포 절차와 제약은 [영문 README](README.md), [환경 계약](../../docs/environment-contract.md), [환경 추가](../../docs/adding-environments.md)를 참고하십시오.

이번 버전의 실제 검증 결과와 미검증 범위는 [검증 기록](docs/validation.md)에 정리했습니다. 원본 80개 궤적으로 응답 모델을 재생성하는 `environments/lge-demo-padlock/tools/fit_response.py`도 포함되어 있습니다.

캐비닛 간격 수정 검증: [80개 전체 비교 결과](validation/cabinet-clearance-2026-12-09/README.md). 성공률 감소를 확인한 뒤, 사용자가 왼손의 과도한 캐비닛 접촉 감소를 우선해 6 mm 후보를 0.1.1로 채택했습니다. 기존 0.1.0도 버전을 명시하면 사용할 수 있습니다.
