# 本机 Codex 怎样接回一堂课

只在已安装的 Codex 主会话中使用本机接续。教学判断和重备的顺序见 [入口](../SKILL.md) 的“重新认识这堂课”和[重备示范](recovery.md)。没有这个工具，老师仍可以自己决定重新备课。

## 老师在什么时候用

从正式技能根目录运行，命令中的“编号”要换成这次返回的那串数字和字母。未配置宿主事件时，登记本身不能接到唤醒。

| 处境 | 命令 |
| --- | --- |
| 开课或在新对话接手长期课程 | `python -I -B -S scripts/classroom.py start` |
| 中断后不确定是否正在重备 | `python -I -B -S scripts/classroom.py status` |
| 收到压缩唤醒，取回入口全文 | `python -I -B -S scripts/classroom.py begin 编号` |
| 老师主动决定完整重备 | `python -I -B -S scripts/classroom.py begin` |
| 工具截断时按返回的页数分别补读 | `python -I -B -S scripts/classroom.py page 1` |
| 已经完成重备 | `python -I -B -S scripts/classroom.py finish 编号` |
| 结束课程、撤销或离开教学任务 | `python -I -B -S scripts/classroom.py end` |

- `active` 是已登记。正常讲课无需逐轮调用。短暂插问保留主线，换成无关任务时撤销。跨课先结束旧登记，再按新课开启。
- `pending` 有一项待处理的唤醒。用本次编号读取。旧消息可能在后面仍然可见，收到 `stale` 不再照旧消息执行。
- `preparing` 表示已经取过入口，继续当前工作。若工具截断或阅读中再次压缩，先补回缺失的入口部分。给读取命令足够的输出空间，例如 18000 tokens，出现截断标记就分段核对。再次压缩沿用当前任务，不反复重开。
- `inactive` 或没有登记能力时，仍按入口正常备课。未获准记录、只读受限、教学实验副本或其他宿主不借用正式会话。
- 自动压缩后继续原问题，不必让学生重复请求。收到手动压缩排队的备课消息时，在原会话重备并简短确认，等待学生继续。若只剩一个会改变目标的分歧，可以先问。没有完成就不回执。

## 3.3.1 · 在原会话自动启动重备

只装 SessionStart 时，唤醒会在下一次模型请求时送达。手动压缩通常会单独结束，可能要等学生再发消息。需要立即接续的本机用户可以选用[接续脚本](../scripts/compact_wake.py)。

| 事件 | 已登记主会话中的行为 |
| --- | --- |
| PostCompact | 手动压缩时，通过本地 Codex CLI 的 App Server 向原线程排入一条可见的备课消息。自动压缩由宿主继续，不额外排队。 |
| SessionStart · compact | 送达原课堂恢复编号，已经在重备就接着完成。 |
| Stop | 正常停止前检查本次恢复状态。缺回执时一小时内最多自动提醒一次。若仍未完成就提示并保留状态。 |

课堂教师在原线程亲自完成重备。助手进程只初始化本地接口并调用 thread/queue/add。它不创建或恢复其他会话，不启动子代理，不选择模型。手动压缩回合可能先显示结束，再自动接续。原线程处理排队消息会产生正常用量。

**环境要求**  使用同一台机器、同一账户、同一个 Codex 主目录和可共享队列的兼容 CLI。thread/queue/add 是实验接口。本版在 Windows 上通过 Codex Desktop 内置引擎 0.180.0-alpha.5.1 和 CLI 0.180.0 测试，模型端使用本地模拟响应。请在升级宿主后复核。其他平台未经同等验证。

## 配置与升级 · Installation and upgrade

安装前审核两个 Python 脚本和命令。把下方三个事件的条目分别追加到 Codex 主目录 hooks.json 对应数组，保留其他集成。已有 SessionStart 条目可沿用，不要重复。替换绝对路径，示例使用 Windows 正斜杠。若已有指向旧版独立接续脚本的两个 Hook，改为指向本包脚本或同步更新原路径的副本，二选一。打开设置 → Hooks 或 /hooks 审核并信任新条目。注册课堂后再测试。

Review both scripts before enabling. Merge the entries into the matching arrays in hooks.json under your Codex home. Keep existing integrations. Reuse an existing SessionStart entry. Replace placeholders with trusted absolute paths. On Windows use forward slashes. Review new entries in Settings → Hooks or /hooks. Register the main course thread with classroom.py start. The CLI must share the local host's account and queue. Only Windows was tested. The queue API is experimental.

~~~json
{
  "hooks": {
    "SessionStart": [
      {
        "matcher": "^compact$",
        "hooks": [
          {
            "type": "command",
            "shell": "powershell",
            "command": "& '<PYTHON_EXE>' -I -B -S '<SKILL_DIR>/scripts/classroom.py' hook",
            "commandWindows": "& '<PYTHON_EXE>' -I -B -S '<SKILL_DIR>/scripts/classroom.py' hook",
            "timeout": 5
          }
        ]
      }
    ],
    "PostCompact": [
      {
        "matcher": "^(manual|auto)$",
        "hooks": [
          {
            "type": "command",
            "shell": "powershell",
            "command": "& '<PYTHON_EXE>' -I -B -S '<SKILL_DIR>/scripts/compact_wake.py' '<CODEX_EXE>'",
            "commandWindows": "& '<PYTHON_EXE>' -I -B -S '<SKILL_DIR>/scripts/compact_wake.py' '<CODEX_EXE>'",
            "timeout": 16
          }
        ]
      }
    ],
    "Stop": [
      {
        "hooks": [
          {
            "type": "command",
            "shell": "powershell",
            "command": "& '<PYTHON_EXE>' -I -B -S '<SKILL_DIR>/scripts/compact_wake.py' '<CODEX_EXE>'",
            "commandWindows": "& '<PYTHON_EXE>' -I -B -S '<SKILL_DIR>/scripts/compact_wake.py' '<CODEX_EXE>'",
            "timeout": 5
          }
        ]
      }
    ]
  }
}
~~~

其他平台使用本地命令 Hook 时，去掉 shell 和 commandWindows 字段，删除 command 开头的 & 和空格，保留解释器、脚本、CLI 的绝对路径。仅在宿主支持共享队列时启用。若希望只在下次请求时唤醒，仅保留课堂的 SessionStart。

On a compatible POSIX host, omit shell and commandWindows and remove the leading ampersand and space from command. Keep all three paths absolute. For recovery at the next request only, use SessionStart alone.

## 验收、停用和数据

用一条已登记的测试课手动压缩，此后无需发言。原线程应自动收到一次备课请求。核实老师执行 begin、读回全文、重新备课并执行 finish。另用未登记对话确认没有消息。若客户端未加载更新，重新打开客户端后在原会话核对。发生中断、队列不兼容、账户不匹配或额度不足时，检查 status，保留未完成的编号。教师重备质量需结合后续讲解判断。

登记状态保存在 Codex 主目录的 knowledge-guide/classrooms-v1.sqlite3。课堂以会话标识摘要为键，保存阶段与恢复编号。执行 end 删除本课登记，其他课不变。可选接续还使用同目录 compact-wake.sqlite3，每个参与的课堂最多一行，包含会话摘要、回合标识、编号、阶段和更新时间。后续登记课堂发生压缩时会清理超过 30 天的旧行。脚本不打开聊天原文、教案或私人库，排队消息作为原会话的一部分可见。课堂登记不授予跨课记录权限。

仅退出本课时运行 end。关闭即时接续时只停用指向 compact_wake.py 的 PostCompact 和 Stop。完全关闭唤醒时再停用本技能的 SessionStart。保留其他集成。
