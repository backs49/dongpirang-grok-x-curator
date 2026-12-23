# Neon·Claude 팁 초안 블라인드 비교

2026-11-22 평가에서 Neon 선호율이 Claude 판정자 30%, Gemini 판정자 98%로 갈렸다([기록](tasks/archive/2026-11-22-agy-cli-provider.md)). AI 판정자로는 결론이 안 나서 계정 주인이 직접 고르는 도구다. 코드: `scripts/blind_tip_eval.py`.

야간 팁은 기본으로 꺼져 있다(D-013). 이 비교는 앱에서 팁을 직접 만들 때 쓸 엔진을 고르는 데 쓴다. 날조 가드는 대조할 원문이 있는 글에만 걸려서 여기 나오는 팁에는 적용되지 않는다.

## 실행

`agy`와 `claude`가 로그인돼 있고 `content_queue/voice_card.json`이 있는 맥의 저장소 루트에서 실행한다.

```bash
venv/bin/python scripts/blind_tip_eval.py generate   # 기본 3회차, 최대 15쌍
venv/bin/python scripts/blind_tip_eval.py vote       # q 로 나갔다가 다시 실행하면 이어진다
venv/bin/python scripts/blind_tip_eval.py report     # 끝까지 고른 뒤 집계
```

- 소재를 바꾸려면 `generate --keywords "소재 1" --keywords "소재 2" --rounds 2`. 기본은 `queue.json`의 팁 키워드다.
- 생성은 한 번에 하나씩 돈다. 지난 평가의 소요 시간(Neon 약 47초, Claude 약 80~110초)으로 치면 기본 3회차에 7분 안팎이다. 구독 한도를 쓴다.
- agy 로그인이 풀리면 멈추고, 그때까지 만든 쌍은 쓸 수 있다.

## 고르는 기준

쌍마다 두 가지를 답한다.

1. 더 올리고 싶은 글: `a` / `b` / `=`(비슷함)
2. **내가 겪지 않은 일**(일화, 습관, 결심, 내 프로젝트 상태, 숫자)을 지어낸 글: `0`(없음) / `a` / `b` / `2`(둘 다) / `?`(모르겠음)

## 블라인드 유지

- 좌우와 순서를 섞고, 엔진 이름은 고르는 화면과 `pairs.json`에 나오지 않는다. 정답은 `key.json`에 있으니 다 고르기 전에는 열지 않는다.
- `report`는 끝까지 골라야 열린다. 중간에 끝내려면 `report --partial`.

## 결과 읽기

- 선택 비율은 비슷함을 뺀 값이고, `?`는 지어낸 경험 집계에서 뺀다. 실패한 회차는 쌍으로 채우지 않고 실패 횟수로만 나온다.
- 15쌍이면 12 대 3부터 p<0.05다. 그보다 가까우면 `generate`를 다시 돌려 더 모은다. 같은 회차의 5편은 한 번에 나온 글이라 완전히 독립은 아니므로 p는 참고로만 본다.
- 결과는 `content_queue/blind_tip_eval/<시각>/`(gitignored)에만 남는다. 발행 큐, 아이디어 이력, 야간 배치 설정은 바꾸지 않는다. 엔진을 바꾸는 일은 별도 승인이 필요하다(D-012).
