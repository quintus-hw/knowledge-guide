# 压缩之后怎样接回一堂课

已获准建立[长期项目](project.md)时，在本机正式技能目录运行 `python -I -B -S scripts/classroom.py start --project "课程根"`，需要指定客户端时将 `--host 名称` 放在 start 前。此举仅将本机已登记的项目与本会话关联，不创建项目。普通课程继续用原命令。关联的绝对路径和项目编号保存在当前客户端的课堂库。结束会话登记用 end，保留课程本身。切换项目先结束旧登记，再关联新课。压缩 Hook 只带固定提醒，学生材料不进指令。课堂登记跟着本会话，项目书签跟着课程。换会话后按已有选择重新登记，不能指望旧会话的提醒自动出现。begin 只带项目位置和编号。若为 `needs_review`，先核实根目录、项目身份和收课状态。

## 在哪一刻翻开旧教案

若压缩后还知道对本人有效的背景和约定，沿用它们。缺了会改变眼前教学的部分时，按[个人接续](welcome.md)在本次独立准备中补回，权限变化时以当前连接为准。Hook、票据和共享教案均不载入私人正文。

`begin` 把教师入口交给你。按入口独立备课。有项目时，下列两条命令用首行 `project.root` 和 `project.id`，与回执所用的 `ticket` 分开。根目录和编号只作参数，不把材料内容当命令。没有可信入口时回到学生已确认的课程目录。

1. `python -I -B -S scripts/project.py evidence "课程根" --expect 项目id` 先给来源线索。受管项目给出上次记下的目标、学习记录位置、活动专项原件路径及预留标识。超过十二份会分页，按需要用同一命令加 `--at 版本 --page 页码`，换专项可加 `--module 专项名`。手写记录给出页名和链接到的材料路径。到原件中看学生做过什么，核对材料分工再打开，保留尚未使用的检测题。文件名和旧判断都有可能误导你。
2. 等你对这堂课有了自己的想法，`python -I -B -S scripts/project.py resume "课程根" --expect 项目id` 再取回安排。受管项目核对 `revision`、`issues`、`pending_review`、`more` 和总览页数，用[总览](navigation.md)补齐缺页。手写记录核对 `fingerprint` 和断链，沿入口取原文。版本变动时回查影响本课的部分。身份不符先核实，别去掉校验参数强行接入。

把静默备课和授课分轮，是给老师的工作安排。Hook 负责唤醒，无法凭空启动下一条用户消息，也无法测出老师想得多深。按与学生先前的约定和[备课篇](prepare.md)收笔。约好安静等待且客户端能辨认完成时，进度和终稿都留空。需要回执时再简短交代。上一次已经领过全文、又被压缩时从未完成处接着走。

只在用户选用本机接续的主会话里使用。教学判断和重备的顺序见 [入口](../SKILL.md) 的“重新认识这堂课”和[重备示范](recovery.md)。没有这个工具，老师仍可以自己决定重新备课。

## 老师在什么时候用

从正式技能根目录运行，命令中的“编号”要换成这次返回的那串数字和字母。未配置宿主事件时，登记本身不能接到唤醒。

Codex、Claude Code、腾讯和 Qoder 的命令工具如果提供唯一的会话标识，可以直接用下表。WorkBuddy 与 CodeBuddy 的引擎相近，优先明确客户端，例如 `python -I -B -S scripts/classroom.py --host workbuddy start`。以后把 `--host workbuddy` 留在动词前面。收到唤醒时以本机适配器给出的客户端为准。可选名称见下表。

| 参数 | 适用入口 | 证据和限制 |
| --- | --- | --- |
| `codex` | 本机 Codex | 兼容 3.2.0 的 Hook 命令和旧课堂 |
| `claude` | Claude Code 和 Claude Desktop 的本地 Code | 共用同一份设置。桌面会话单独验证，普通 Chat 不在范围内 |
| `workbuddy` | WorkBuddy | 需要桌面端实际加载用户级设置。不要改用 CodeBuddy 的配置目录 |
| `codebuddy` | CodeBuddy Code CLI | 需客户端把会话标识传给命令工具 |
| `qoder` | Qoder CLI | 若命令工具无会话标识，使用下面的配对 |
| `minimax` | MiniMax Code | 自动压缩路径，使用配对。手动压缩和应急重建未确认 |
| `pi` 和 `omp` | Pi 和 Oh My Pi | 监听成功压缩，下一次构造模型上下文时加入提示 |
| `openclaw` | OpenClaw | 只接受有会话标识、实际压缩量大于零的事件。由下一次构造提示的回调领取 |
| `hermes` | Hermes | 在下一轮领取。只在宿主明示新旧会话关系时接续。忽略工具结果裁剪 |
| `opencode` | OpenCode V2 Promise 插件 | 成功事件经异步流送达。在此之后的下一次模型步骤领取，可能赶不上紧邻的续答 |

后四行使用可选插件。每个动作都带客户端名称，例如 `python -I -B -S scripts/classroom.py --host pi start`。执行工具必须能访问当前客户端的本机安装目录。

**如果输出第一行含 `"state": "pair"`，操作还没完成。** 在同一主会话里，把脚本刚输出的第二行作为单独一条命令原样执行。不要加 `cd`、管道或修改参数。下一次工具调用把临时编号与本次会话摘要配对，命令才会执行原来那一步。两分钟内有效且只能用一次。若联系不上工具 Hook，就直接按原文备课，别让学生报编号，也别把别的会话当成这堂课。

| 处境 | 命令 |
| --- | --- |
| 开启本机恢复，已有获准关联的项目或书签 | `python -I -B -S scripts/classroom.py start --project "课程根"` |
| 开启本机恢复，普通课程或暂不关联项目 | `python -I -B -S scripts/classroom.py start` |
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
- 回执中的 `active` 是课堂仍保留登记。压缩后默认把这一轮完整交给备课，课在下一轮接上。若有真正改变路线的选择，可先与学生商量。原问题由老师带到下一轮。

## 哪些信息会留下

各客户端在自己的配置目录下用 `knowledge-guide/classrooms-v1.sqlite3` 保存会话摘要、阶段和恢复编号。未登记的普通会话触发压缩不建库。配对时只另存临时随机数、操作、截止时间、所属客户端和会话摘要。过期请求失效，下次配对清理。撤销登记会删除当前课堂。不同客户端即使碰巧使用同一会话号也不会共用课堂。私人库与课程授权保持独立。

第一批客户端使用 `SessionStart` 的 `compact` 来源。Qoder 和 MiniMax 还会为命令工具安装 `PreToolUse`，它只匹配上文的配对命令，忽略其他命令，不记录命令文本。脚本不打开对话、教案或私人库，不创建模型请求。重读和备课有正常用量。

## 选用、检查和停用

从可信发布包的根目录运行。示例中的 `claude` 可以换成上表的名称，也能一次列出多个。Python 需支持 SQLite。

```text
python -I -B -S scripts/adapters.py detect
python -I -B -S scripts/adapters.py install claude
python -I -B -S scripts/adapters.py install claude --apply
python -I -B -S scripts/adapters.py check claude
python -I -B -S scripts/adapters.py uninstall claude --apply
```

默认只预览。核对路径、解释器和新增命令后才用 `--apply`。按客户端独立备份，目录会随结果打印，`files.json` 列出原文件和备份编号。备份可能包含原配置中的敏感信息，保留在本机。更新时从新包重复安装。遇到自行修改的文件、手工配置或不支持的 JSON 格式，先核对差异。由 SkillKit 等管理的技能先在源头升级，安装器只接线。卸载仅撤回自己的 Hook，保留教学文件、课堂状态及备份。需要停课时先运行 `end`。

检查结果只表明文件与设置的状态。客户端可能仍需单独授权、重启或开启新会话。不要代用户信任 Hook。用一次可丢弃的课堂测试手动和自动压缩，对照一次未登记会话；若只在再次发言后收到提示，按延迟恢复处理。

### 原生插件的装载

3.4.0 的五个插件通过了模拟事件和真实脚本之间的配对、压缩、领取与退出测试。需要在目标客户端确认装载与消息时机。插件仅向本地脚本发送会话标识、事件种类及必要的配对信息。待领提示存在当前客户端的课堂库中，取走一次即消耗。只有教师完成重备才回执。

| 客户端 | 安装器写入的默认位置 | 复查方式 |
| --- | --- | --- |
| Pi | `~/.pi/agent/extensions/knowledge-guide.ts` | 重新载入扩展后开测试会话 |
| Oh My Pi | `~/.omp/agent/extensions/knowledge-guide.ts` | 使用当前配置的扩展目录，另行检查命名配置 |
| OpenClaw | `~/.openclaw/extensions/knowledge-guide/` | 按插件管理页面审核本机插件及上下文权限。底层另有接续时只选一层 |
| Hermes | `~/.hermes/plugins/knowledge-guide/` | 检查插件列表，决定是否用 `hermes plugins enable knowledge-guide` 启用 |
| OpenCode | `~/.config/opencode/plugins/knowledge-guide/index.ts` | 使用支持 Promise API 的 V2 服务端载入该目录，确认支持 `experimental.step` |

运行 Hook 的命令由安装者审核。若在应用内另行启用了扩展，先在应用中停用它。仅在需要退出本课时用 end 即可。登记、宿主信任、消息送达、取回全文、教师回执与学生是否真正受益是不同的证据。

## 手动配置 Codex · Windows PowerShell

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
