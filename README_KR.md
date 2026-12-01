# Quadruped Robot Dog

[English](README.md) · **한국어**

다리 서보 12개와 머리·귀·꼬리, OLED 2개, 카메라, 스피커를 갖춘 Raspberry Pi 기반 4족 로봇 프로젝트입니다. 제어·센서는 커스텀 컨트롤러로 통합하고, 서보 연결은 관절명이 표시된 전용 포트로 정리하고 있습니다.

**현재 작업: [Servo Distribution Rev C](hardware/robot_hat/rev_c/README.md) — 기존 Rev B 컨트롤러에 앞 10포트·뒤 7포트 분배 PCB를 연결하는 설계입니다.**

메인 PCB와 PWM 채널 맵은 유지합니다. 양끝 조립이 끝난 GH 케이블 세 개로 분배 PCB를 연결하고, 각 서보의 원래 3핀 플러그를 관절명이 적힌 **GND / V+ / PWM** 헤더에 꽂습니다. 다리와 머리·꼬리의 구동 전원은 별도 입력으로 분리합니다. 머리 4개 모델과 최종 전원 설정은 아직 확인되지 않았으며, KiCad 파일·배선도·제작 전 확인 항목은 [Rev C 문서](hardware/robot_hat/rev_c/README.md)에 기록합니다.

**Rev B 컨트롤러 CAD 상태:** ERC 위반 0건, PCB DRC 오류 0건, 미연결 0건이며, 남은 경고 9건은 [검증 보고서](hardware/robot_hat/rev_b/validation/VALIDATION.md)에 기록합니다. 이 결과는 Rev B에 해당하며, [Rev C 검증 결과](hardware/robot_hat/rev_c/validation/VALIDATION.md)는 별도입니다. CAD 검사 통과가 실물 제작·실험 완료를 뜻하지는 않습니다.

**설계 파일:** [KiCad 프로젝트](hardware/robot_hat/rev_b/kicad/robot_hat_rev_b.kicad_pro) · [회로도 PDF](hardware/robot_hat/rev_b/manufacturing/schematic.pdf) · [Gerber ZIP](hardware/robot_hat/rev_b/manufacturing/robot_hat_rev_b_gerbers.zip) · [BOM / CPL](hardware/robot_hat/rev_b/manufacturing/) · [검증 보고서](hardware/robot_hat/rev_b/validation/VALIDATION.md)

<p align="center">
  <img src="docs/images/v1-prototype.webp" width="720" alt="기존 4족 로봇 프로토타입">
  <br>
  <sub>기존 로봇의 모습입니다. 신규 Rev B PCB의 제작 완료 사진은 아닙니다.</sub>
</p>

## 문서 안내

| 내용 | 문서 |
| --- | --- |
| 원래 서보 플러그를 받는 연결부 개편 | [Servo Distribution Rev C](hardware/robot_hat/rev_c/README.md) |
| 서보 모델·커넥터·정격 확인 근거 | [Servo identification](hardware/robot_hat/rev_c/docs/SERVO_IDENTIFICATION.md) |
| 하드웨어 프로젝트와 검증 상태 | [Rev B 하드웨어](hardware/robot_hat/rev_b/README.md) |
| 전원 및 통신 구조 | [Architecture](hardware/robot_hat/rev_b/docs/ARCHITECTURE.md) |
| Raspberry Pi 및 외부 커넥터 핀맵 | [Pinout](hardware/robot_hat/rev_b/docs/PINOUT.md) |
| JLCPCB 제작·실장 절차 | [Manufacturing](hardware/robot_hat/rev_b/docs/MANUFACTURING.md) |
| 최초 전원 인가 및 통합 시험 | [Bring-up](hardware/robot_hat/rev_b/docs/BRINGUP.md) |
| 컴파일된 진단 펌웨어와 UART 프로토콜 | [Firmware](hardware/robot_hat/rev_b/firmware/README.md) |
| 이전 개발 기록 | [2026년 9월 문서 보관본](docs/archive/README_2026-09-28_KR.md) |

## Rev B 구성

| 항목 | 설계 방향 |
| --- | --- |
| 메인 컴퓨터 | Raspberry Pi 5, 40핀 헤더 연결 |
| 서보 제어 | RP2354A MCU + PCA9685 2개, 서로 독립된 I²C 버스 |
| PWM 출력 | 앞다리 6핀, 머리·귀 4핀, 뒷다리·꼬리 7핀 |
| 서보 전원 | Rev C의 로컬 분배 PCB에서 공급; 다리와 보조 전원은 모델별 정격에 맞춰 별도 입력 |
| IMU | BNO085, Pi의 전용 SPI 인터페이스 |
| 배터리 측정 | INA229 + 전원 분기 앞단의 외부 션트 |
| 디스플레이 | 외부 SPI OLED 2개 |
| 오디오 | MAX98357A I²S 앰프 + 외부 스피커 |
| 카메라 | 카메라–Pi CSI 직결, PCB는 케이블 통과 공간 확보 |
| USB-C | MCU 펌웨어·디버그용 USB 2.0 Full Speed |
| PCB 목표 | 75 × 56.5 mm 커스텀 HAT 형태, 4층, 상면 SMT 중심 |

보드 폭은 기존 HAT 기준의 65 mm보다 10 mm 넓은 75 mm입니다. 표준 폭으로 간주할 수 없으며, 실제 몸체·쿨러·카메라/PCIe 케이블과의 간섭은 조립 전에 확인해야 합니다.

일반 운용에서는 **Pi UART → MCU → 독립 I²C 버스 2개 → PCA9685 → PWM**으로 서보 명령을 전달합니다. IMU·OLED·오디오는 Pi에서 각각의 통신 인터페이스로 직접 연결합니다.

메인 HAT의 서보용 JST 커넥터 3개에는 PWM 신호만 배치합니다. Rev C에서는 이 신호를 완성 케이블로 앞·뒤 분배 PCB에 보내고, 각 서보 포트에서 로컬 구동 전원·GND·PWM을 합칩니다. 서보 전류는 분배 PCB와 벅의 전원 배선을 통해 흐르며, 메인 HAT과 Pi 헤더를 통과하지 않습니다. 공통 GND는 기존 전원 배선에 필요합니다. OLED·배터리 입력 등 나머지 커넥터에는 각 기능에 필요한 전원과 GND가 포함됩니다.

## 현재 상태

기존 로봇은 실제로 조립하여 별도의 하드코딩 프로그램으로 제어했습니다. 당시 사용한 전체 제어 코드는 아직 이 저장소에 추가되지 않았습니다. [`test_code/callibration.py`](test_code/callibration.py)는 과거의 보정 예제이며 신규 보드 펌웨어가 아닙니다.

신규 [진단용 펌웨어](hardware/robot_hat/rev_b/firmware/README.md)는 RP2354A 대상 크로스 컴파일과 [프로토콜 검증](hardware/robot_hat/rev_b/firmware/VALIDATION.json)을 통과했습니다. 이 이미지는 PWM 출력을 계속 비활성화한 상태에서 115200-baud UART 진단, PCA9685 초기화, INA229 버스전압·션트전압·칩온도 읽기를 제공합니다. 신규 Rev B PCB에서 실제로 실행한 상태는 아닙니다. 모터 구동·관절 보정, 보정된 전류·에너지·SOC 측정, USB CDC는 아직 구현하지 않았습니다.

[하드웨어 검증 보고서](hardware/robot_hat/rev_b/validation/VALIDATION.md)에 완료한 CAD 검사와 남은 제작 검토 항목을 기록합니다. 발열·전기적 노이즈·실제 로봇 동작은 제작된 시제품에서 평가합니다.

이전 문서의 머리·귀·꼬리·스피커 제거 계획은 개발 이력으로 보관합니다. 현재 PCB 통합 범위에는 해당 기능을 포함합니다.

## 다음 단계

완료된 CAD 검사와 남은 경고를 검토하고, 부품 수급·제조 공정·실장 미리보기를 확인한 뒤 소량 시제품을 제작합니다. 이후 벤치에서 전원과 통신을 확인하고, 기존 제어 코드를 새 핀맵에 이식한 뒤 로봇 통합·보행·상태 추정·ROS 2 작업을 진행합니다.

공식 데이터시트와 설계 참고 자료는 [Sources](hardware/robot_hat/rev_b/docs/SOURCES.md)에 정리합니다. 저장소 전체에 적용할 하드웨어·소프트웨어 라이선스는 아직 선정하지 않았으며, 외부 부품 라이브러리에는 각 라이선스가 적용됩니다.

