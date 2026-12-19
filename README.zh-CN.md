# Knowledge Guide

[English](README.md) · **简体中文**　|　4.0.0 · [MIT 许可证](LICENSE)

Knowledge Guide 是一个给能读取本地文件的 AI 助手使用的教学技能。你可以交给它一篇论文、一套课件，或一道已经会算却仍然想不通的题。老师会根据你最后想独立做到的事备课，找到那一步真正需要展开的地方。

## 第一次见面，除了今天的题目，还可以说说你自己

**如果是 AI 帮用户安装或升级，请在操作时就告诉他下面的选择。** 先检查是否有旧资料或改过的版本。发现需要初始化或合并时，当场说明发现了什么、建议怎么处理、哪些内容会留到下次。安装时没人讲过，老师在第一次上课时主动补上。不要等学生先问“你能记住我吗”。

你只说“这周带我学 Transformer”，老师可以直接开课。如果希望它长期带你，可以这样说：

> 我学通信，半年后想自己复现一篇论文。概率学过，矩阵求导忘了不少。RNN 我能手算，但看论文经常对不上代码。我希望你先带我读原图，再跟一个样本走到参数更新。上次我说“快一点”，其实是那天赶考试。

这几句话能让老师决定从哪儿开始、哪些细节值得反复练、哪次要求只在当时有效。**不必填表，也不用一次讲完。** 让老师先用自己的话说说它会怎样调整这堂课，再一起选哪些值得留下。无需提供姓名、联系方式等与学习无关的资料。

| 你想怎样用 | 实际会发生什么 |
| --- | --- |
| 只学今天这一课 | 直接开始。无需建档，也可以说很多背景但只用于这一次 |
| 常在几个工具间切换，推荐 | 同一系统账户、同一本机目录下的老师共享你选定的资料。换到新客户端也会沿用，单独设置的例外优先 |
| 只让指定客户端接续 | 可只给一个客户端用，或让它只看背景，另一个只用本课对话 |
| 带着旧资料或改过的 Skill 来 | 先保留旧目录，展示差异，决定哪些沿用、合并或封存。不要直接解压覆盖 |

共享不会复制聊天记录，也不会同步到 GitHub。课内进度留在原教案。你明确留下的讲课实录是例外，可以单独选择是否共享。个人空间是本机明文文件，使用范围靠老师遵守约定；它不隔离同一系统账户下的其他进程。老师读入的材料可能进入所用模型服务的上下文。

### 让 AI 安装时，直接发这一句

> 请帮我安装 Knowledge Guide。先看我有没有旧资料或自己改过的讲法，解释接续选择和是否需要合并。给我机会讲讲长期学习背景，先让我看你建议留下什么，再按我选的范围处理。今天的任务我稍后再说。

没有旧资料也能使用完整教学功能。下载发布包后解压到新目录，能读本地文件的助手可以从 [SKILL.md](SKILL.md) 开始。自动压缩恢复另行选择，和保存个人资料互相独立。

### 自己操作

从可信发布包根目录运行，Python 3.9+。以下示例先查状态、再预览。只有最后一条会写入连接选择，执行前先确认范围。

```bash
python -I -B -S scripts/profile.py status --host codex
python -I -B -S scripts/profile.py init --host shared --mode local --use background methods examples library
python -I -B -S scripts/profile.py init --host shared --mode local --use background methods examples library --apply
```

- `background` 是学习背景和维护约定，`methods` 是自己改过的讲法，`examples` 是主动保留的示范，`library` 是私人经验与一次性约定。只写你想启用的项。用 `--host claude` 等代替 `shared` 可只设置一个客户端。
- 只关掉某一端的接续，用 `init --host claude --mode session --apply`。替换已有选择时先加 `--replace` 预览，确认后再加 `--apply`。它保留已有资料。完全不希望写入时跳过 init。
- 默认个人空间为 `~/.knowledge-guide`，独立于技能包。`init` 不会假装已经了解你。老师应先给你看准备保留的原话、适用范围与例外。第一次同意用 `keep` 或 `once` 保存时才会建库。[第一次对话示例](references/welcome.md) · [经验库](references/library.md)

### 从旧版升级

用原安装器且没有改过文件，可以在新发布包中重复原安装命令。手工安装、技能包内有旧档案或自行改过教学内容时，保留旧目录，取当年同版的干净发布包，按[三方比较、迁移和撤回](references/upgrade.md)做。使用 SkillKit 时只升级中央源，再刷新客户端。

4.0 沿用兼容的 3.x 经验库。库在其他位置可用 `--library` 指定所在目录。两个不同的库先核对各自历史，不会自动拼接。升级后试一条该记住的约定和一条已结束的约定，看老师能否分清。

---

> “LSTM 的隐状态我会算。可输出门都快关上了，网络怎么还能记得前面的东西？”

即使第一拍每个数字都算对，学生也完全可能有这个疑问。

## 先听一分钟

回想普通 RNN 的结构图。同一个隐状态向上交给输出层，向右送到下一拍。记着这张图，看到隐状态快变成零，自然会担心下一拍还剩什么。

现在只看 LSTM 的一个分量。上一拍留下 1，这一拍保留九成，没有新写入，输出门只开到 0.01。

| 第一拍结束 | 算出来的值 | 送到哪里 |
| --- | ---: | --- |
| 内部状态 C₁ | 0.9 × 1 = **0.9** | 进入下一拍的内部状态更新 |
| 隐状态 H₁ | 0.01 × tanh(0.9) ≈ **0.0072** | 向上给其他层，同时参与下一拍各个门和候选内容的计算 |

第二拍的遗忘门仍保留九成。**这次乘的是上面哪一个数？**

<details>
<summary>把这两个数都追到下一拍</summary>

沿内部状态这条路传过来的是 **0.9**。仍然没有新写入，C₂ = 0.9 × 0.9 = 0.81。假设输出门开到 0.9，H₂ = 0.9 × tanh(0.81) ≈ **0.60263**。

原来的记忆一直有路可走，完全用不着从 0.0072 里把它还原出来。那个很小的数也有用。在实际网络里，它和下一拍的新输入一起影响各个门和候选内容。这里直接给出门值，是为了只看清两条路径。

如果你早已分得清这两条线，就可以直接去读代码，看看为什么下一次调用要接收一对状态。

</details>

想自己试，可以停在第二拍的乘号前。只想听，老师可以顺着两条线讲完。换成电路图、损失函数或陌生的数学证明，老师同样要判断，哪一步应该铺垫，哪一步值得留给学生。

## 开始使用

将仓库克隆到助手能够读取的位置，或下载 ZIP 并解压。保留 [SKILL.md](SKILL.md)、[references](references/) 和 [scripts](scripts/) 的相对位置。教学指令和示范用中文编写，也可以指定其他授课语言。

```bash
git clone https://github.com/quintus-hw/knowledge-guide.git
```

让助手打开仓库的上一级目录，附上材料或给出路径，可以用下面这段话开课。

> 请读取 `knowledge-guide/SKILL.md`，按需要参考配套示范，带我读这篇论文。我做过机器人导航的强化学习，希望最后能讲清楚，模型生成的一条回答怎样影响语言模型的参数。

新开一门课或精读论文时，默认第一轮先备课。遇到会改变教学路线的信息，老师可能先问一句。准备好后说 **“开始”** 即可。如果希望当轮讲完，直接说 **“这条消息里就讲完”**。局部疑问可以当场回答。

| 想怎么学 | 可以直接这样说 |
| --- | --- |
| 对照原件 | 我开着 PDF，带我沿图 3 的箭头读一遍。 |
| 合上书听 | 把需要的原图和数据放在讲解旁边，我只想听。 |
| 亲自尝试 | 帮我读懂题目，停在第一个可以由我做决定的地方。 |
| 中途改道 | 参数更新我会了。现在我想知道裁判究竟拿到了哪些信息。 |
| 换个会话继续 | 这是课程目录，从上次没走完的例子接着讲。 |

## 老师如何准备一堂课

1. **同时看原件和学生的起点。** 回到材料核对知识成立的条件。学生熟悉的方法能借到哪一步，哪里第一次需要新知识，都影响讲解顺序。
2. **从已有作品里借讲法。** 技能附有 22 份示范和参考资料。旁批解释为什么选这张图、这个例子或这个停顿，也说明什么时候可以把这段课撤掉。
3. **让学生手里的例子走到结果。** 沿一个输入、测量值或判断追到它下一次被使用。复杂讲解写好后，老师只凭学生读到的内容再试做一次，把中间缺的步骤补回来。
4. **根据新证据改课。** 临时插问可以接回原例。目标改变时可以重新备课。备稿写完、实际讲过、学生独立做对，分别记录。

### 从这 22 份参考资料开始

| 学生遇到的困难 | 可以参考的作品 |
| --- | --- |
| 读懂主张，判断证据 | [论文](references/paper.md) · [课程](references/course.md) · [实验](references/lab.md) |
| 跟上推导或读图 | [公式](references/formula.md) · [过程与伪代码](references/process.md) · [图示](references/image.md) |
| 每个字都认识，连起来却读得费力 | [换个学生重新备课](references/rehearsal.md) · [措辞](references/voice.md) · [页面组织](references/page.md) |
| 听懂了，自己做又无从下手 | [练习](references/practice.md) · [对话](references/dialogue.md) · [跨章复用](references/spiral.md) |
| 长课改道、换人、接续 | [滚动备课](references/rolling.md) · [重排](references/continuity.md) · [交接](references/relay.md) |
| 知道老师打算怎么教 | [提前说明取舍](references/decisions.md) · [课后交流](references/coffee.md) |
| 让后来的证据影响下一课 | [何时放下旧做法](references/growth.md) · [私人库用法](references/library.md) |
| 验证讲解与复盘中的判断 | [教学实验与工程排查](references/inquiry.md) · [本地模拟工具](scripts/teaching_lab.py) · [可选调度模块](scripts/teaching_matrix.mjs) |
| 半途需要重新备课 | [重备与换讲法](references/recovery.md) · [本机接续](references/classroom.md) |

## 延续 3.x 的课堂恢复

老师准备沿用上节课的讲法时，会重新判断它成立的条件是否还在。比如学生能正确读出曲线的最高点，但任务多了一条“每天只能审核十件”的限制，原本的选法就需要重新考虑。[重备示范](references/recovery.md)用具体例子说明什么时候值得重构教学，什么时候只需要补一句，什么时候应该把判断留给学生。

本次也包含 3.1 的教学改进和验证工具，区分教师示范与学生独立做过的步骤，并支持用合成材料核对改课效果。

### 选择需要的客户端

从可信发布包的根目录运行。可以选 `codex`、`claude`、`workbuddy`、`codebuddy`、`qoder` 和 `minimax`。Claude Desktop 的本地 Code 与 Claude Code 共用设置。下面以 Claude Code 为例。

```bash
python -I -B -S scripts/adapters.py detect
python -I -B -S scripts/adapters.py install claude
python -I -B -S scripts/adapters.py install claude --apply
python -I -B -S scripts/adapters.py check claude
python -I -B -S scripts/adapters.py uninstall claude --apply
```

先预览，检查路径和命令，再用 `--apply`。每个客户端独立备份，需在应用内自行审核。升级时用新包重复安装。SkillKit 等管理的技能先在源头更新。卸载撤下本工具安装的 Hook，保留技能和本机记录。Qoder 和 MiniMax 另用命令工具 Hook 配对，具体见[接续与停用](references/classroom.md)。

**验证范围**　Codex 和 Claude Code 跑过本地模拟模型端点。WorkBuddy 做了内置引擎组件验证。其余入口只做过协议测试。MiniMax 仅以自动压缩路径为目标。客户端是否采纳配置、提示何时送达，还要按具体环境验证。

### 3.4.0 的可选插件

同一套命令还接受 `pi`、`omp`、`openclaw`、`hermes` 和 `opencode`。这些入口属于实验性适配，测试使用合成事件驱动安装后的插件代码。实际装载和首条续答时机仍需在目标客户端核验。插件与命令工具需能访问同一份本机安装。开课时显式标明宿主，例如 `python -I -B -S scripts/classroom.py --host pi start`，后续操作保留相同参数。

Pi 与 Oh My Pi 在下一次构建上下文时领取。OpenClaw 跳过未压缩任何内容的事件。Hermes 可接续明确的会话编号变更，在下一轮领取。OpenCode 面向 V2 Promise API，异步事件可能赶不上紧邻的模型步骤。多层嵌套时只选一处接续。

### 手动接入 Codex

已有的 Codex 3.2.0 课堂和 Hook 命令继续有效。安装器与手动配置任选其一。下载不会修改设置。

1. 将技能目录安装到 Codex 主目录下的 `skills/knowledge-guide`。默认主目录为 `~/.codex`。准备支持 SQLite 的 Python 3.9 或更高版本。
2. 审阅[本地脚本](scripts/classroom.py)。将下面的对象合并到 Codex 主目录 `hooks.json` 的 `hooks.SessionStart` 数组，保留原有条目。两个绝对路径都要替换成自己的可信路径。Windows 请看 [PowerShell 示例](references/classroom.md)。
3. 在 Codex 的 `/hooks` 或设置里的 Hooks 页面审核并信任这一条。开始长期课程时，告诉老师使用已安装的技能并启用课堂恢复。老师会在技能根目录运行 `python -I -B -S scripts/classroom.py start`。在同一会话用 `status` 检查登记，用 `end` 退出。

```json
{
  "matcher": "^compact$",
  "hooks": [
    {
      "type": "command",
      "command": "'/absolute/path/to/python3' -I -B -S '/absolute/path/to/knowledge-guide/scripts/classroom.py' hook",
      "timeout": 5
    }
  ]
}
```

已登记的主会话手动或自动压缩后，Hook 提供简短唤醒。老师重新阅读技能，核对学生实际做过什么、课程要求什么，再为下一段备课。重备中再次压缩会沿用当前编号。不按 token 数或固定时间触发。

脚本只在 Codex 主目录下的 `knowledge-guide/classrooms-v1.sqlite3` 保存会话标识摘要、阶段和临时编号。它不读聊天原文、教案或私人库，也不调用模型。教师随后重读与备课仍会产生正常用量。事件与审核机制见 [Codex 官方文档](https://developers.openai.com/codex/hooks)。

### 跟进一次性约定

学生说，等自己讲完开场再纠音，排练顺畅多了。老师可以主动建议下次排练只这样试一遍，先讲清楚试完怎么办，再听学生决定。同意后，下一位老师能找回这次约定。确实试过，提醒就从待办中撤下，历史保留约定与状态，具体表现留在原课。

如果学生希望今后也能听到类似建议，那是另一项决定。一次排练可以结束，方法仍能保留。学生只问一句或急着离开，也可以自然收课。

私人库的 once 和 finish 专门处理单次约定。老师负责核对学生的真实意思和是否已经兑现，工具负责保存与核对状态。没有后台任务。

## 课程记录与隐私

对话本身就能上课。如需跨会话继续，可授权助手在单独的课程目录里维护教案。优先沿用已有记录，必要时可从 `planning/lesson.md` 开始。新会话需要能读到原件和获准的记录。

第三个工具可以在明确指定的私人目录里保存获准保留的做法、试用和反馈。学生允许跨课参考时，老师可以另外写一句简短观察。普通查询默认不带出别课的题目与原话。整个数据库是本地明文，命令参数可能进入历史。能直接读取数据库的进程仍可查看原始内容。请只向接手者提供你愿意共享的资料。撤下建议保留历史。

4.0.0 可读取上一版的存储格式。已有的自由文本记录不会自动变成单次约定。仅在同意后保存，结束约定时使用当前版本。早期工具可能读不懂带有跨课观察的记录，升级前请备份，并避免不同版本同时写入。公开包不含个人档案、课程教案、真实对话或数据库。

实验工具只用于模拟材料。可选的 JavaScript 调度模块需要兼容宿主与明确许可。两者都不会在后台运行。

### 可选工具

Python 3.9 及以上，仅用标准库。前两个脚本只读。以下示例均不写入，路径替换为你自己的本地目录。写入示例和权限边界见[私人库用法](references/library.md)。

```bash
python scripts/prepare.py --list
python scripts/prepare.py decisions growth
python scripts/lesson.py discover ../my-course
python scripts/lesson.py resume ../my-course planning/lesson.md
python scripts/lesson.py check ../my-course planning/lesson.md
python scripts/experience.py ../my-private-library list
```

## 验证边界

压缩检查使用本地运行环境与模拟模型端点，验证事件传递和状态变化。教师是否每次执行、学生学会多少，仍需在实际教学中观察。

隔离模拟中，我们分别核对学生同意前老师说了什么、实际写入了什么、下一位老师看到了什么。工具检查还覆盖重复与并发写入、已履行与未试用的区别，以及旧库兼容性。样本有限，没有测量真人学习增益。

## 版本号

正式版本使用三段数字，依次为主版本号、次版本号和修订号。不兼容的改动更新主版本，向后兼容的功能更新次版本，兼容性修复更新修订号。
