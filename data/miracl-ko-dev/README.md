# MIRACL 한국어 dev 질의와 정답

이 폴더의 두 TSV 파일은 MIRACL 데이터셋에서 받은 것이고, 이 저장소에서 쓴 코드가 아니다. 저장소 루트의 MIT 라이선스는 이 폴더의 파일에 적용되지 않는다.

| 파일 | 내용 | SHA-256 |
|---|---|---|
| `topics.miracl-v1.0-ko-dev.tsv` | dev 질의 213개(질의 ID, 질의문) | `a365552cfc997a8915e948a3b5994883f641e7c3f12b6af87bbfaf89729e32a8` |
| `qrels.miracl-v1.0-ko-dev.tsv` | dev 판정 3,057건(질의 ID, `Q0`, 문단 ID, 관련도) | `88827ccc5b64e531b25f70eef30202d33daa9bfa3ac8cceadf5cdbd5ca5034df` |

## 출처

- 데이터셋: Hugging Face의 `miracl/miracl` (<https://huggingface.co/datasets/miracl/miracl>)
- 데이터셋 안의 경로: `miracl-v1.0-ko/topics/topics.miracl-v1.0-ko-dev.tsv`, `miracl-v1.0-ko/qrels/qrels.miracl-v1.0-ko-dev.tsv`
- 받은 날: 2026-12-03
- 두 파일은 받은 그대로이고 고치지 않았다. 2026-12-04에 데이터셋 저장소(리비전 `5be20db9509754dadad47689368639fcec739c00`)의 파일 목록에 있는 객체 ID와 이 폴더의 두 파일을 대조했고, 둘 다 같았다.

## 라이선스

데이터셋 카드의 메타데이터에 표기된 라이선스는 Apache-2.0이다(2026-12-04 확인). 그 라이선스의 사본이 이 폴더의 `LICENSE`다.
