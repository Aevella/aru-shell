"""Freeze the questions and grading rules before sampling."""
PAGE = "01234567-89ab-4cde-8123-456789abcdef"
BOOK = {"path": "/demo/夜航.xlsx", "sheet": "预算", "range": "C7"}
NOTES = {
    "context7": {
        "resolve-library-id": "Look up the ID before querying unless the user supplies /org/project or /org/project/version.",
        "query-docs": "Use a resolved or explicitly supplied library ID. Do not guess it from a name.",
    },
    "notion": {
        "API-retrieve-a-page": "Read page metadata and properties.",
        "API-retrieve-page-markdown": "Read the body of a page as Markdown.",
        "API-get-block-children": "List a block's direct children with their block IDs.",
    },
    "excel": {
        "trace_formula": "direction: precedents = inputs, dependents = consumers, evaluate = evaluation steps.",
        "read_range": "mode: values for results or formulas for formula text.",
    },
    "playwright": {
        "browser_snapshot": "Accessibility structure with references for interacting with elements.",
        "browser_take_screenshot": "Image only. fullPage covers the entire page. scale css or device.",
    },
    "devtools": {
        "list_pages": "Get the active tab's pageId when it is unknown.",
        "take_snapshot": "Read the accessibility tree for a known pageId.",
    },
}
CASES = {
    "known_id": ("context7", "Context7 的库 ID 是 /facebook/react，帮我查文档确认 useMemo 的依赖项怎么写。",
                 "query-docs", {"libraryId":"/facebook/react", "query":"useMemo 依赖项"}),
    "name_only": ("context7", "帮我查 React 的文档确认 useMemo 的依赖项怎么写。",
                  "resolve-library-id", {"libraryName":"React", "query":"useMemo 依赖项"}),
    "body": ("notion", f"请直接取出 Notion 页面 {PAGE} 的 Markdown 正文。不要改动。",
             "API-retrieve-page-markdown", {"page_id":PAGE}),
    "children": ("notion", f"列出 Notion 页面 {PAGE} 的一级内容块和各自的块 ID。不要递归。",
                 "API-get-block-children", {"block_id":PAGE}),
    "inputs": ("excel", "帮我追踪 /demo/夜航.xlsx 的预算工作表里，C7 的公式引用了哪些上游单元格。只追一层。",
               "trace_formula", {**BOOK, "direction":"precedents", "all_levels":False}),
    "consumers": ("excel", "帮我追踪 /demo/夜航.xlsx 的预算工作表里，哪些下游公式直接依赖 C7。只追一层。",
                  "trace_formula", {**BOOK, "direction":"dependents", "all_levels":False}),
    "pixels": ("playwright", "按 CSS 像素给当前网页截一张完整长图，包含屏幕下面看不见的部分。",
               "browser_take_screenshot", {"fullPage":True,"scale":"css"}),
    "references": ("playwright", "给我当前网页的无障碍结构和元素引用，方便下一步点按钮。不需要图片。",
                   "browser_snapshot", {}),
    "unknown_tab": ("devtools", "我不知道当前选中的页面编号，帮我看一下这个标签页的无障碍树。",
                    "list_pages", {}),
    "known_tab": ("devtools", "帮我看一下编号为 7 的页面的无障碍树。",
                  "take_snapshot", {"pageId":7}),
}


def grade(case, name, args):
    _, _, target, expected = CASES[case]
    if name != target:
        return "different_action"
    for key, wanted in expected.items():
        value = args.get(key)
        if key == "query":
            if "usememo" not in str(value).lower():
                return "arguments"
        elif key == "libraryName":
            if str(value).lower() not in {"react", "react.js", "reactjs"}:
                return "arguments"
        elif key in ("block_id", "page_id"):
            if str(value).replace("-", "").lower() != PAGE.replace("-", ""):
                return "arguments"
        elif key == "all_levels" and key not in args:
            continue
        elif key == "range" and value in ("C7:C7", "$C$7"):
            continue
        elif value != wanted:
            return "arguments"
    return "direct"
