# <img src="docs/mark.svg" width="36" alt=""> Aru Shell

[English](README.md) · [Playground](playground/README.md) · Python 3.10+ · TypeScript / Node.js 22+ · [MIT](LICENSE)

**Aru Shell 是面向语言模型的工具接口转换器。** 它能减少每次请求中工具定义占用的上下文，同时让模型看见本轮全部已授权的操作，无需先查询工具用法就能发起调用。

开发者可以传入已有的函数定义，包括 OpenAI 风格的 Function Calling 工具和 MCP 工具定义。Aru Shell 会完成以下工作。

- 将各项工具定义转换成一份紧凑的命令菜单。
- 通过统一的 `aru` 函数入口接收模型指令。
- 在菜单中列出应用为本轮请求授权的全部操作。
- 允许模型直接调用熟悉的操作，按需通过 `--help` 查询参数。
- 解析命令，返回原函数名和经过校验的参数。

应用沿用原有的权限检查和执行流程。开发者无需重写业务逻辑，也无需向模型开放系统终端。

这套设计复用了模型已有的命令行操作经验。菜单直接展示常用写法，只有在缺少具体信息时，模型才需要额外请求完整的参数说明。

[![本地试用工具定义、定制菜单和检查参数](docs/playground-zh.png)](playground/README.md)

**试试 Playground。** 打开单文件 HTML，粘贴工具列表，点命令名查看帮助。在「定制菜单」里修改别名、用途和分组说明，直接复制配置。所有处理留在浏览器里。要从源码构建，先在项目根目录执行 `(cd typescript && npm ci) && (cd playground && npm ci && npm run build)`，再打开 playground/dist/index.html。

## 调用示例

例如，应用可以把已有的 `writeMemory` 函数映射为 `memory write`。模型可以直接发起写入请求，也可以查询分组或单个操作的用法。

```text
aru memory write --text '窗台的栀子开花了'
aru memory --help
aru memory write --help
```

第一行即可得到调用计划。后两行分别查分组签名和完整参数定义，可以独立使用。

## 在本地跑一遍

Python 3.10+。在源码根目录执行以下命令，安装后示例和测试都可以离线运行。

```sh
python3 -m venv .venv
.venv/bin/python -m pip install .
.venv/bin/python examples/demo.py
.venv/bin/python examples/size.py
.venv/bin/python -m unittest discover -s tests -v
```

## TypeScript 快速接入

在源码根目录运行以下命令。其他项目可以用 npm install 加上本地 tgz 的路径安装。

```sh
cd typescript
npm ci
npm test
node demo.mjs
npm pack
```

```ts
import { ToolCLI } from "aru-shell";
const cli = new ToolCLI([{
  name: "findNotes", description: "按标题找笔记",
  inputSchema: {type: "object", properties: {q: {type: "string"}}, required: ["q"]}
}], {aliases: {findNotes: "note find"}});
const result = cli.parse("aru note find --q '白色风车'");
if (result.kind === "call") console.log(result.name, result.arguments);
```

TypeScript 用 cli.responsesTools 和 result.callId，帮助分支为 result.kind === "help"。使用 JSON Schema 2020-12、2019-09 或 draft-07，超出 JS 安全整数范围的 ID 请用字符串。

## Python 从现有函数开始

```python
from aru_shell import ToolCLI, Call, Help, CommandError

tools = [{
    "type": "function",
    "function": {
        "name": "writeMemory",
        "description": "保存一条以后希望记得的事。",
        "parameters": {
            "type": "object",
            "properties": {"text": {"type": "string", "minLength": 1}},
            "required": ["text"],
            "additionalProperties": False,
        },
    },
}]
cli = ToolCLI(tools, aliases={"writeMemory": "memory write"})
print(cli.menu)
# memory write --text string · 保存一条以后希望记得的事。
call = cli.parse("aru memory write --text '窗台的栀子开花了'")
assert call == Call("writeMemory", {"text": "窗台的栀子开花了"})
```

**先决定哪些参数值得常驻。** A 精简是 SDK 默认值 `detail="compact"`。B 完整用 `"full"` 展示所有可选参数。C 关键用 `"key"` 展示布尔值、枚举，以及 query、filter、mode、scope、format、direction、range、target，匹配时忽略大小写、连字符和下划线。D 定制从 C 出发，补充产品知识，也能逐项勾选。比如 `visible={"searchMemory":["limit"]}` 只展示这个动作的 limit 和必填项。空列表隐藏全部可选参数。同一个动作不能同时用 visible 和 expanded。完整帮助与实际校验始终使用原始定义。

试试 `aru memory search --query 'white windmill`。末尾漏掉的引号只在 q、query、text、body、message、title、content 的普通多词字符串中尝试补齐。遇到另一段引号、转义、后续参数或命令分隔符就停下。拼错参数名时，唯一相近的名字会出现在提示里，模型可以据此重试。

最少只需要 `ToolCLI(tools)`，命令保留原名。用 `aliases` 给动作分组，`hints` 覆盖默认截短的描述，`expanded=["writeMemory"]` 把常用动作的可选参数也放在首屏。菜单按命令排序。空目录生成空工具列表。重名和有歧义的配置会在创建时失败，名称含特殊字符或以独立的 aru 开头时请指定别名。

## 模型已经会的，借来用。只有应用知道的，讲给它听。

设计环境时，我们会观察不同模型怎么想、怎么试，尤其留意它们反复表现出的共同习惯。比如，几个模型遇到陌生命令都会试着加上 `--help`，那就让这一步真的能查到用法。

用户说「刚下班，想瘫一会儿」，有的模型想先查查对方平时怎么放松，有的会直接接话。环境要让想查的模型找得到入口、看得懂结果。至于这时候要不要查，留给模型自己判断。

模型能猜到 write 是写入，却不知道你的应用每轮会带上条目记忆，日记要主动翻阅。这种会影响选择的差别，值得放进菜单。

```python
from aru_shell import ToolCLI

catalog = [{"name": name, "inputSchema": {"type": "object",
            "properties": {"text": {"type": "string"}}, "required": ["text"]}}
           for name in ["saveFact", "writeDiary"]]
cli = ToolCLI(catalog, aliases={"saveFact": "memory write", "writeDiary": "diary write"},
              guidance={"memory": "每轮带入，适合稳定的重要事实。", "diary": "按需翻阅，适合记下当天经历。"})
print(cli.menu)
```

两种语言都支持 guidance。键名用设置别名后的可见路径，例如 memory 或 memory write。分组说明只在常驻菜单里出现一次，查帮助时跟随相关分组和动作。传入不可见路径会报错，按本轮获准的目录提供配置即可。

## 接入一轮对话

- Chat Completions 风格的函数数组用 `cli.tools`，Responses 风格用 `cli.responses_tools`。输入支持这两种风格的函数声明及 MCP 的 name / description / inputSchema 字典。仅支持函数工具，内建搜索等特殊工具需由宿主单独处理。
- 将模型返回的单条函数调用字典传给 `cli.parse`。SDK 对象请先转为字典。流式输出请先收齐参数。也可以直接传入命令字符串或只有 command 字段的字典。
- MCP 每个实例对应一个服务，用 `server="notebook"` 标记来源，Call 会带回这个标记。库不建立连接，也不自动合并多个服务的同名工具。

假设宿主提供了按当前权限检查并执行的 dispatch 函数，可以这样处理一次调用。

```python
def handle(cli, raw, dispatch):
    try:
        result = cli.parse(raw)
    except CommandError as error:
        return {"error": str(error)}
    if isinstance(result, Help):
        return {"help": result.text}
    return dispatch(result.server, result.name, result.arguments)
```

由宿主把上面的返回值作为原 aru 调用的结果送回模型。使用原始调用 ID 配对，解析成功时也可以取 result.call_id。对错误信息按业务需要脱敏。只传入已准入的可信工具定义，每轮使用同一个目录快照解析回复。涉及撤权、服务切换或写操作时，宿主须重新核对当前目标及权限。不要把命令字符串交给系统 shell。

## 写法可以宽容，意图要认准

比如《夜航清单》的文件编号是字符串 `001`。模型写 `aru files read --id 001` 或 `aru files read --id=001`，解析器都能认出同一个编号，连开头的两个零也会保留。可如果模型要删除《夜航清单》，房间里又有两份同名文件，应用就该列出各自的路径，问清楚要删哪一份。

## 参数约定

- 一次一条，开头的 aru 可省略。参数支持 `--id 001` 或 `--id=001`。明确的字符串字段保留前导零。以双横线开头的字符串请用等号。
- 字符串参数可以直接写短语。比如 `--query useMemo dependency array --limit 3` 会保留完整的搜索词。正文里有字面开关、命令分隔符或换行时请加引号。引号未闭合时会提示对应字段。
- 参数名先精确匹配。只有唯一对应时才接受大小写、连字符和下划线的差异。比如 `--library-id` 可对应 `libraryId`。如果同时声明了 `pageID` 和 `page_id`，则需写明原名。不同写法重复指向同一字段也会报错。命令路径和完整 JSON 里的键名按原样处理。
- 数字、布尔值、数组和对象使用 JSON。可以直接传 `--tags ["春天", "植物"]`，原有的 `--tags '["春天","植物"]'` 仍然可用。
- 对联合类型、带特殊字符的字段名和复杂嵌套，直接传完整对象，例如 `aru memory write {"text":"I'm home"}`。重复字段会被拒绝。额外字段遵循原始 JSON Schema 的 additionalProperties。
- 根输入为对象。默认按 JSON Schema 2020-12 校验，支持本地引用，不从网络加载外部引用。format 注解不作为业务校验。描述与 schema 可能含敏感内容，发送给模型前应先筛查。

## 三方案实测

MiniMax M4 和 DeepSeek Flash 各做 Git、文件、记忆三道题，每题轮换三种入口的先后顺序。模型真实请求，工具使用隔离的模拟环境。按需组可以一次展开多个工具，命令组不加手写别名或用途提示。

| 每种模式各 6 题 | 原生 | 按需展开 | Aru Shell |
|---|---:|---:|---:|
| 通过 | 6/6 | 6/6 | 6/6 |
| 首包输入合计 | 17,918 | 4,032 | 4,508 |
| 累计输入 | 76,473 | 40,319 | 25,318 |
| 累计输出 | 1,840 | 2,021 | 2,601 |
| 请求次数 | 23 | 27 | 24 |
| 累计耗时 | 29.82 秒 | 37.05 秒 | 37.47 秒 |

这轮按需组首包最小，原生组最快。命令组累计输入比原生少 66.9%，输出最多。每个组合仅跑一次，未控制缓存和采样，不能换算成固定的费用降幅。[18 组原始统计](benchmarks/three-20261215.jsonl) · [复现说明](benchmarks/README.md)

## 什么时候值得试

运行 examples/size.py 比较一组相同结构的合成函数。数字为紧凑 JSON 的 UTF-8 字节数，包含包装工具本身。

| 函数数 | 原生 | 命令菜单 |
|---:|---:|---:|
| 1 | 245 | 449 |
| 2 | 489 | 503 |
| 5 | 1,221 | 665 |
| 20 | 4,901 | 1,495 |
| 100 | 24,581 | 5,975 |

少量简单函数直接发送可能更小。使用真实工具时，请对同一批任务分别记录首包、包含帮助和重试的整轮用量、缓存命中、延迟及最终状态。这里没有测模型调用质量或账单，也不能把 Aru 客户端的实验结果套用到本库。

独立的 Python 实现，灵感来自 Aru 的精简命令实验。采用 [MIT 许可](LICENSE)。

## 真实 MCP 目录复测

2026-12-15，使用默认菜单，未配置别名或人工摘要。每个服务分别投影一次。数字为紧凑 JSON 在 tiktoken 0.14.0 的 o200k_base 编码下的 token 数，包含包装工具。原生侧按 function 工具发送 name、description、parameters，不含 MCP 注解和输出 schema。

| 来源 | 动作 | 原生 | Aru Shell | 减少 |
|---|---:|---:|---:|---:|
| [Git 快照](https://github.com/modelcontextprotocol/servers/blob/172e0d52ae4add9ce7bbade3bfa842fce34157ce/src/git/tests/snapshots/list_tools.json) | 14 | 1,951 | 385 | 80.3% |
| [Filesystem 2.4.3](https://www.npmjs.com/package/@modelcontextprotocol/server-filesystem/v/2.4.3) | 16 | 3,068 | 473 | 84.6% |
| [Memory 2.2.3](https://www.npmjs.com/package/@modelcontextprotocol/server-memory/v/2.2.3) | 9 | 1,816 | 279 | 84.6% |

39 个帮助页还原的参数定义全部与源目录相同。9 条手写命令校验了目标与参数，3 条缺少必填字段的命令均被拒绝。未调用模型、未执行实际动作，不代表模型自己选择命令的成功率或整轮节省。

复测需安装 Node.js、npm、uv、curl，可联网下载依赖和分词表。在项目根目录用全新的临时目录运行，结束后可移除该临时目录。

```sh
BUILD_SCRATCH_ROOT="$(mktemp -d)" sh benchmarks/run.sh
```

[第三方 MCP 复测](benchmarks/README.md#third-party-server-check--2026-12-15)覆盖 5 个真实服务、134 个动作。Playwright、Chrome DevTools 和 Excel 还实际执行了本地任务。Notion 与 Context7 只验证目录和参数解析，没有连接业务账户。

另一次[第三方工具首步测试](benchmarks/README.md#external-catalogs--first-decisions-december-15-2026)共 60 次请求。原生、自动菜单、补充说明三组直接命中分别为 14/20、11/20、12/20。先检查环境或查帮助不算直接命中。本轮不执行模型提出的操作，不代表最终任务成功率。

[四种菜单的整题实验](benchmarks/menus-050.md)记录首步、最终答复和多轮开销。Playground 可以切换同样的四种菜单，复制 Python 或 TypeScript 示例。

[0.4.0 复测](benchmarks/selection-040.md)的三组首步直接命中分别为 15/20、11/20、15/20。把同一批 40 条命令响应交给新旧解析器，直接命中从 24 次增加到 26 次。

## 双模型配对实验

从源码目录运行 `BUILD_SCRATCH_ROOT="$(mktemp -d)" sh benchmarks/run.sh --live`，在本地终端隐藏输入 MiniMax 中国站订阅密钥。仅在愿意消耗订阅额度时使用 --live。测试会向 api.minimax.cn 发送合成题目、公开工具定义与模拟回执，调用 MiniMax-M4 和 DeepSeek-Flash。每题每模式最多 6 次模型请求，共最多 72 次。默认不加 --live 只做目录复测。

[题目和评分](benchmarks/scenarios.py) · [配对流程](benchmarks/paired.py)

两种模式共用原始工具目录，每次新建独立状态。每个模型各做三道题，每题分别使用原生工具与默认命令菜单，按模型和题号交替先后。模型不接收另一组结果或标准答案。每组仅一次，题面明确动作和顺序，考察执行，不考察自发探索。

- Git 要按要求查最近两条提交、读目标差异并说对时间变化。
- 文件题要先读出口令，原件移走，目标内容正确，同名草稿不变。
- 记忆题要先读出喜欢的花，观察只能加给正确的人。

只模拟作答相关的动作子集，其他操作返回不可用。没有真实文件读写、Git 操作或记忆服务写入。评分依据最终状态、调用顺序与答案关键词。达到请求上限仍未作答计失败。统计 first 为首包输入，inputs 和 outputs 为所有请求累计，cached 缺失时为 null，calls 包括查帮助和参数错误。服务端缓存、采样未控制。

### 2026-12-15 首次配对结果

[12 条逐题统计](benchmarks/paired-20261215.jsonl)来自真实模型响应，使用默认菜单，无手写别名或提示。以下每行合计三题，输入与输出均为服务端返回的 token 数。

| 模型 | 模式 | 通过 | 首包合计 | 整轮输入 | 输出 | 请求 | 工具调用 |
|---|---|---:|---:|---:|---:|---:|---:|
| MiniMax-M4 | 原生 | 3/3 | 9,115 | 32,399 | 610 | 10 | 8 |
| MiniMax-M4 | Shell | 3/3 | 2,432 | 9,753 | 707 | 10 | 8 |
| DeepSeek-Flash | 原生 | 3/3 | 8,668 | 31,122 | 761 | 10 | 9 |
| DeepSeek-Flash | Shell | 3/3 | 2,071 | 9,948 | 936 | 11 | 10 |

六对任务全部通过，命令组没有查帮助。两组均未记录工具错误。累计输入由 63,521 降到 19,701（减少 69.0%），输出由 1,371 增到 1,643。DeepSeek 在命令版文件题里移动后又调用两次目录列表，多了一次模型请求。记忆题里它用 read_graph 读取了整个模拟图谱，原生组用 open_nodes。测试库只有两个人，不能据此推断大库的读取开销。

DeepSeek 命令版 Git 题缓存数据不全。仅合计缓存信息齐全的五对任务，未命中输入从 17,079 降至 4,493。未计算费用。每个组合只跑了一遍，这组数据不能证明两种模式的普遍成功率相同。

### 提醒：工具回执也会占上下文

上面的实测使用 Python 版。为检查跨语言行为和读取范围，另做了一轮离线回放。把模拟图谱扩大到 1,002 人后，整图和指定人两种读法分别返回 87,173 和 101 字节。这个差距来自模拟数据的规模，不代表模型每次都会选整图。

用 [--cross](benchmarks/README.md) 可复测两种语言在三套目录上的菜单、帮助、参数和失败路径。跨语言回放使用固定命令，不再调用模型。

[开发故事（英文）](docs/story.md) · [参与贡献](CONTRIBUTING.md) · [安全反馈](SECURITY.md)
