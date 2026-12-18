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
- 已在讲课时，完成恢复就继续原问题，不必让学生重复请求。若只剩一个会改变目标的分歧，可以先问。没有完成就不回执。

## 哪些信息会留下

脚本只在 Codex 主目录的 `knowledge-guide/classrooms-v1.sqlite3` 保存会话标识的摘要、阶段与当前一次性编号。用当前进程中的 `CODEX_THREAD_ID` 定位会话，不接受任意课名或学生资料。只要不登记就不会建库。退出时删掉本会话的记录。其他会话互不影响。与私人经验库、教案分开，登记不产生私人保存权限。

宿主只需要一条本机命令 Hook，匹配 `SessionStart` 的 `^compact$`，手动或自动压缩都适用。它不分析聊天记录，不统计 token，不创建模型请求。教师受唤醒后阅读、备课和继续授课仍有正常用量。脚本不主动打开新一轮会话。换机器需重新核对解释器路径、正式安装位置和 Codex 的 Hook 信任状态。

运行 Hook 的命令由安装者审核。收回时在 Codex 的 Hooks 界面停用这一条，或移除对应的 knowledge-guide 命令组，保留其他集成。仅在需要退出本课时用 end 即可。登记、宿主信任、消息送达、取回全文、教师回执与学生是否真正受益是不同的证据。

## Windows · PowerShell

打开 Codex 主目录下的 `hooks.json`，将下面的对象并入 hooks.SessionStart 数组。把两个路径占位符换成实际的绝对路径，例如可用正斜杠。请在 Codex 中单独审核这一项。不要复制其他机器的信任记录。

Merge this object into the hooks.SessionStart array. Replace both placeholders with trusted absolute Windows paths using forward slashes. Review this entry in Codex before enabling it.

~~~json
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
~~~
