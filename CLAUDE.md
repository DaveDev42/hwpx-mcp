# CLAUDE.md

## 프로젝트 개요

HWPX (한컴오피스 XML) 문서를 읽고, 편집하고, 생성하는 MCP 서버입니다. `python-hwpx` 위에 FastMCP(`mcp.server.fastmcp`)로 도구를 노출하며 stdio transport로 동작합니다.

## 개발 환경

- Python `>=3.10` (`pyproject.toml`).
- 빌드 백엔드: Hatchling. 패키지 소스는 `src/hwpx_mcp/`.
- 의존성: `mcp>=1.0`, `python-hwpx>=2.8`.
- 권장 도구: `uv` (lockfile은 `uv.lock`).

로컬 개발 환경 준비:

```bash
uv sync
uv run hwpx-mcp --help
```

글로벌 설치 확인(배포 후):

```bash
uv tool install .            # 로컬 체크아웃에서 설치
uv tool install hwpx-mcp     # PyPI 배포본
uvx hwpx-mcp                 # 설치 없이 실행
```

## 명령어

- `uv run hwpx-mcp` — 콘솔 스크립트 실행. `pyproject.toml`의 `[project.scripts]` → `hwpx_mcp.server:main`.
- `uv run hwpx-mcp --allowed-dirs /abs/path1 /abs/path2` — 파일 접근을 해당 디렉터리들로 제한. `path_utils.validate_path`가 `..` 경로 순회와 범위 밖 경로를 거부합니다.
- `uv build` — wheel/sdist 생성 (Hatchling).

## 의존성 주의

- `python-hwpx>=2.8`는 **하한만** 지정되어 있습니다. 이 라이브러리는 아직 API가 변할 수 있으므로, 업그레이드 시 `HwpxDocument.open/new/save_to_path`, `export_text/html/markdown`, `replace_text_in_runs`, `set_header_text/set_footer_text`, `ObjectFinder.iter` 등 `src/hwpx_mcp/server.py`에서 사용 중인 심볼이 여전히 유효한지 확인하세요. 필요 시 `pyproject.toml`에서 상한을 고정합니다.
- `mcp>=1.0`는 `FastMCP` 데코레이터 API (`@mcp.tool()`)에 의존합니다.
- 라이선스: 본 프로젝트는 MIT. `python-hwpx`는 GitHub README상 MIT이지만 PyPI classifier는 non-commercial을 명시한다는 점을 README에서 안내하고 있습니다. 사용 전 해당 라이브러리 LICENSE를 직접 확인하세요.

## 테스트

이 저장소는 아직 자동화 테스트 스위트가 없습니다. 수동 검증은 실제 `.hwpx` 파일이 필요합니다.

MCP Inspector로 빠르게 확인:

```bash
npx @modelcontextprotocol/inspector uv run hwpx-mcp
```

Python에서 직접:

```python
from hwpx_mcp.document_manager import DocumentManager

mgr = DocumentManager()
doc_id = mgr.open_document("/abs/path/to/sample.hwpx")
print(mgr.get_document(doc_id).export_text(include_tables=True))
mgr.close_document(doc_id)   # 반드시 호출 — 미호출 시 레지스트리에 남아 메모리 누수
```

규칙:

- 열린 문서는 `DocumentManager._documents` 딕셔너리에 계속 머뭅니다. 사용 후 `close_document`를 호출하지 않으면 해제되지 않습니다.
- `save_document`는 원본 경로 없이 생성된 문서에는 `path` 인자가 필수입니다.
- `remove_paragraph` 직전에는 항상 `list_paragraphs`로 최신 인덱스를 다시 확인합니다 (편집 시 인덱스가 이동).
