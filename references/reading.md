# 正文读取与回执核验

资料已经完整可见时直接读。系统备课要通读入口，已选定的作品读完再用。短问不额外加载整套作品。以下命令从技能根目录运行，Python 3.9 以上，无第三方依赖。

## 通用分页

1. 执行 `python -I -B -S scripts/reader.py read entry`。其他材料用 `python -I -B -S scripts/prepare.py --list` 查代号，例如 `read taste`。一次只读一个文件。
2. 依次单独执行页尾 NEXT，每次原样返回正文，不要只报行数或摘要。看到 LAST PAGE 后，检查同一票据的页号是否从 1 连续到总页数、正文块与结束标记是否齐全。标记只用于导航。头尾都在，中间仍可能被截断。
3. 缺整页用 `python -I -B -S scripts/reader.py page T 2`，缺一块用 `python -I -B -S scripts/reader.py block T 3`。把 T 换为首行 KGR1 与竖线之间的完整票据。第一行丢失又找不到票据时重新 read。默认每页至多 7800 字节，若同一区域持续截断，可用 `read entry --bytes 3600` 重新开始，范围 1536 到 16000。不要把多页拼到同一次工具返回中。
4. 正文变动或进入新一轮重备时用新票据，上一轮回执不能替本轮作证。原来的课堂恢复命令和编号仍然有效，reader 不注册、不回执、不操作课堂数据库。若原文仍未读全，保留实际缺口。

## 可选核验

只核验本次 reader 产生、带相同票据的正文。裸读的文件没有阅读票据。回执匹配不能判断阅读理解，也不能保证后来的上下文一直保留材料。

- **Codex Desktop 或 CLI**。已获准检查当前会话工具结果时，用 `python -I -B -S scripts/reader.py check T --current`。只有明确给出 --current 才定位本机最近 8 个日期目录中的当前会话，核实会话标识，选择最新记录段，在末尾 32 MiB 范围内按票据筛选工具输出，不输出历史内容。检测到压缩事件会丢弃此前匹配。若记录未及时落盘，可在下一次工具调用重查一次。同一主会话不必为多个段跨历史拼接。
- **宿主导出的事件流**。仅提供本课授权的工具结果，每行一个真实 JSON 事件。运行 `python -I -B -S scripts/reader.py check T --stdin --host HOST --session SID`。HOST 用下表代号，SID 来自可信的本课调度端。禁止传整份私人会话或把待核验原文复制为事件。每行至多 4 MiB，总计至多 32 MiB。
- **按需保留小型回执**。只在临时测试或本课已授权的宿主内，将单次事件送至 `python -I -B -S scripts/reader.py tap --host HOST --session SID --store DIR`，DIR 必须是已存在、绝对路径的本地专用目录。该命令只在匹配到本次技能原文的完整块时保存零字节标记，文件名含块序号与摘要，不保存正文。stdout 仅返回空 JSON，不改变工具结果。查询用 `python -I -B -S scripts/reader.py check T --host HOST --session SID --store DIR`。也可由调用者用 KG_READER_SESSION 传 SID。不要把临时事件范围改成所有对话。保留期由调用方管理，本包不会安装全局钩子或自动清理。回执目录应由本课控制，不能当作防伪凭证。

| HOST | 接受的事件与结果字段 |
|---|---|
| codex-desktop、codex-cli | 当前会话工具输出，或 PostToolUse 的 tool_response，或 item/completed 中成功命令的 aggregatedOutput |
| claude-code | PostToolUse、PostToolBatch、用户消息内的 tool_result 文本（JSONL 或 stream-json） |
| opencode | 已完成 ToolPart 的 state.output，可为 message.part.updated 内的 part |
| workbuddy | 企业版文档中的 PostToolUse 与 tool_response.stdout，仅在真实事件格式符合时使用 |
| antigravity | Google Antigravity 原生 PostToolUse 的 conversationId、toolCall.id 与 result |
| deepseek-harness | 第二梯队。DSH 的 Claude Code 或 Codex 兼容 Hook 桥输出 PostToolUse 的纯文本 tool_response；也可使用可信导出器绑定会话的 tool/result 事件 |
| gemini-cli | AfterTool 的 tool_response.llmContent |
| cursor | postToolUse 的 tool_output，按 JSON 解码 |
| generic | 调度端提供的 type=tool_result、session_id、ok=true、text 字段 |

DSH 的原生单条事件没有独立会话标识。可信导出端应从已授权的单会话流取出完整事件，封装为 `{"session_id":"本次会话 ID","event":原生事件对象}`，保留 type、seq、data.message.content 及错误字段。裸事件和无匹配会话均不采信。本工具不打开 DSH 的压缩会话库。兼容桥仅能证明桥返回过文字。

执行 `python -I -B -S scripts/reader.py probe` 查看本工具支持的输入和环境线索。版本名不能证明某项能力存在；只有事件中能匹配相同票据的结果才计入。不同会话、不同轮次票据、不同观察点不拼接。记录点分为日志、命令输出、Hook、批次、工具事件和导出，各自只能证明该点出现过文字。其他宿主无可用事件时继续通用分页。

**怎样处理结果**　matched 表示本次所有块均在同一种回执中精确出现过。incomplete 时先看 affected_lines，再用 next 所列命令定向补读。也可以用原核验命令加 --fill 返回第一组缺块，单独执行后再查；若没有进展，不要无限重试。unverified 表示没有可用证据，不能声称已核验。退出码 0 为匹配或成功输出，2 为缺块，3 为没有匹配记录，4 为输入或运行条件异常。核验时仅规范换行，保留空格、缩进、反斜杠和数学公式；宿主改写文本可能要求人工复核。
