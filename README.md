# 안상균 포트폴리오

![밤의 전국 지도. 화요일 밤 9시 40분에 문을 연 소아과가 노란 빛기둥으로 서 있음](./assets/night-map.webp)

**https://emotigom.github.io/portfolio/**

곰도리([gomdory.com](https://www.gomdory.com/))는 아이 사정에 맞는 공공정보를, 사는 동네 숫자로, 그림 한 장에 보여 주는 홈페이지입니다. 저는 곰도리를 만들고 운영하는 안상균입니다. 2020년 7월 인천 SW미래채움 강사로 시작했고, 이름이 남아 있는 학교 수업은 2021년부터입니다.

| 읽는 분 | 볼 곳 |
|---|---|
| 심사위원 | [열어 볼 그림 네 장, 쓴 공공데이터, 지금 어디까지인가](https://emotigom.github.io/portfolio/#jury) |
| 학교·기관 | [새로 여는 강의 둘, 지난 수업](https://emotigom.github.io/portfolio/#school) |
| 채용 | [한 일과 증거](https://emotigom.github.io/portfolio/#hire), [이력서 한 장](https://emotigom.github.io/portfolio/resume.html) |

## 곰도리

- 나가 있는 그림 68장, 골라 볼 수 있는 시·군·구 230곳 (2026년 12월 25일)
- 내보내기 전에 다시 읽은 38장 가운데 35장에서 사실, 낱말, 화면 배치, 키보드 318건을 고쳤습니다. 먼저 나간 30장은 이 셈에 없습니다.
- 방향과 규칙, 내보내기는 사람이 합니다. Claude가 공문을 자료로 옮기고 그림과 코드를 만들고, 앞의 대화를 모르는 채 새로 시작한 같은 Claude가 그림 페이지를 한 번 더 읽습니다. 지원 편지는 DeepSeek가 한 번 더 읽었습니다.
- 교실에서 쓰는 학급 보드가 나머지 절반입니다. 공개 코드는 2026년 10월 판입니다: [emotigom/gomdory](https://github.com/emotigom/gomdory)

## 다른 일

| 일 | 한 줄 | 근거 |
|---|---|---|
| SK7 · 상균7데이즈 | 로그인한 사람의 토큰을 DB까지 넘겨 소유권을 지키는 생활습관 기록 서비스 | [열기](https://hyeol.app/), [코드](https://github.com/AI-HealthCare-05/AH_05_07) |
| 행사 현장지원 | 3일 교사 워크숍의 일정, 협의실, 현장 질문. 질문을 담던 서버는 이제 없어 지난 답변은 볼 수 없습니다 | [코드와 운영 기록](https://github.com/emotigom/gomdori-event-support/blob/19529fcda22707baf2842fbb23048b70a26a8b73/README.md) |
| Mighty Spares | 호주 자동차 부품 쇼핑몰의 화면 재구성과 상품 자료 정리 (프리랜서, 2026년 10월부터) | [쇼핑몰](https://mightyspares.com.au/) |
| 3D 부품 대시보드 | 합성 데이터로만 도는 데모 (브랜드 이름만 실제 이름) | [데모](https://emotigom.github.io/gomdori-car/), [코드](https://github.com/emotigom/gomdori-car) |
| LG Aimers 6기 Phase2 문제 | 팀 기록. 제출 최고 AUC 0.74232, 최종 채택 0.74231. 제 계정으로 확인되는 몫은 v5.1과 v6 노트북, 모델 계보 정리 | [기록](https://github.com/nanimnoworry/PSP/blob/main/docs/model_lineage.md) |
| 스트레스 점수 예측 | 3인 팀 기록. 실험 기록과 재현, 대안 모델 연구를 맡음. Public MAE 0.12669, Private MAE 0.1473 | [기록](https://github.com/thisisstress/stress_project_UNIFIED) |
| Gomdory Play | 학생 코드를 그대로 실행하지 않고 허락한 문법만 명령으로 바꾸는 3D 게임 | [코드](https://github.com/emotigom/gomdory-play) |
| Backend Evidence Lab | 동시에 온 요청을 한 번만 저장하는 과정을 Spring Boot와 PostgreSQL로 재현 | [코드](https://github.com/emotigom/backend-evidence-lab) |

## 이 저장소가 스스로 확인하는 것

```bash
python scripts/check_site.py
python -m unittest discover -s tests -p "test_*.py"
node --test tests/theme.test.cjs
```

- 화면의 숫자는 단위와 앞뒤 말까지 [`assets/numbers.json`](./assets/numbers.json)의 목록에 있어야 합니다. 목록에 없는 숫자가 들어가면 시험에 걸립니다. 근거가 비공개 기록인 것은 그렇게 적었습니다.
- 코드로 증명하는 말은 [`assets/evidence-map.json`](./assets/evidence-map.json)의 고정된 판으로 이어집니다.
- 전화번호, 직함이 붙은 다른 사람의 이름, 다른 사람의 메일이 들어가면 시험에 걸립니다.
- 팀의 결과는 팀이라는 말과 제 몫이 함께 있어야 합니다.
- 이력서 PDF는 `resume.html`을 인쇄한 것입니다. 글을 고치면 PDF도 다시 뽑고 `python scripts/check_site.py --printed`를 돌립니다.

## 연락과 권리

- 메일: ahnsangkyoon@gmail.com
- 홈페이지 코드는 [MIT](./LICENSE), 글과 그림은 [모든 권리 보유](./CONTENT_NOTICE.md), 제목 글꼴 Do Hyeon은 [SIL OFL 1.1](./assets/fonts/OFL-DoHyeon.txt)입니다.
