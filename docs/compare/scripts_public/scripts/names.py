# 도구 이름표(결과 글에 쓰는 이름)와 대표 기능
NAMES = {
 "on": "On 문서(내 PC 판)", "kordoc": "kordoc", "treesoop": "treesoop/hwp-mcp", "treesoop_md": "treesoop/hwp-mcp (마크다운 변환)",
 "airmang": "hwpx-mcp-server(airmang)", "airmang_text": "hwpx-mcp-server (본문 글 보기)", "dayoun": "dayoooun/hwpx-mcp", "flamingo": "flamingo8006/hwpx-mcp",
 "pyhwpx": "python-hwpx", "claw": "claw-hwp 스킬", "claw_md": "claw-hwp 스킬 (마크다운)", "jkf87skill": "jkf87/hwpx-skill", "jkf87skill_tables": "jkf87/hwpx-skill (표 포함 선택)",
 "imsebeom": "imsebeom/hwpx-skills", "jkf87hwp": "jkf87/hwp-mcp",
}
FUNC = {
 "on": "on_read", "kordoc": "parse_document", "treesoop": "read_hwp", "treesoop_md": "convert_hwp_markdown", "airmang": "document_to_markdown", "airmang_text": "get_document_text",
 "dayoun": "open_document→get_document_text", "flamingo": "open_document→get_document_text", "pyhwpx": "HwpxDocument.open().text.plain()",
 "claw": "extract_text.js", "claw_md": "extract_text.js --format markdown", "jkf87skill": "text_extract.py", "jkf87skill_tables": "text_extract.py --include-tables",
 "imsebeom": "hwpx_edit.py --list-text", "jkf87hwp": "hwp_read_file",
}
PRIMARY = ["on", "kordoc", "treesoop", "airmang", "dayoun", "flamingo", "pyhwpx", "claw", "jkf87skill", "imsebeom", "jkf87hwp"]
VARIANT = ["treesoop_md", "airmang_text", "claw_md", "jkf87skill_tables"]
NAMES.update({"on_tables": "On 문서 (on_tables 기본)", "on_tables_all": "On 문서 (on_tables all:true)", "treesoop_tables": "treesoop/hwp-mcp (read_hwp_tables)",
              "dayoun_tables": "dayoooun/hwpx-mcp (get_tables+get_table)", "flamingo_tables": "flamingo8006/hwpx-mcp (get_tables+get_table)"})
VARIANT += ["on_tables", "on_tables_all", "treesoop_tables", "dayoun_tables", "flamingo_tables"]
