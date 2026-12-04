"""색인 코드의 검사. OpenSearch 서버가 필요한 확인은 `make index`가 실행할 때 스스로 한다."""

from search.index import bulk_body


def test_bulk_body_pairs_each_passage_line_with_an_action_line() -> None:
    lines = [
        '{"docid": "5#0", "title": "지미 카터", "text": "첫 문단"}\n'.encode(),
        '{"docid": "5#1", "title": "지미 카터", "text": "둘째 문단"}\n'.encode(),
    ]

    # 문단마다 두 줄이다: 문단 ID를 _id로 주는 줄, 그리고 부분집합 파일의 줄 그대로.
    assert bulk_body(lines) == (
        b'{"index":{"_id":"5#0"}}\n'
        + lines[0]
        + b'{"index":{"_id":"5#1"}}\n'
        + lines[1]
    )
