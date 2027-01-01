# Knowledge Guide

[English](README.md) · **简体中文**　|　3.4.0-rc.1 · [MIT 许可证](LICENSE)

Knowledge Guide 是一个给能读取本地文件的 AI 助手使用的教学技能。你可以交给它一篇论文、一套课件，或一道已经会算却仍然想不通的题。老师会根据你最后想独立做到的事备课，找到那一步真正需要展开的地方。

[教学偏好与讲法](references/teaching-style.md) · [教学往返案例](references/classroom-cases.md) · [课后维护经验](references/teaching-review.md)

**3.4.0-rc.1 预发布版** · 先看[案例地图](case-map.md)，再用本地工具查找适合下一段课的原文。正式版为 [3.3.2](https://github.com/quintus-hw/knowledge-guide/releases/tag/3.3.2)。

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

下载 [knowledge-guide-3.4.0-rc.1.zip](https://github.com/quintus-hw/knowledge-guide/releases/download/3.4.0-rc.1/knowledge-guide-3.4.0-rc.1.zip)，对照 [SHA256SUMS](https://github.com/quintus-hw/knowledge-guide/releases/download/3.4.0-rc.1/SHA256SUMS) 校验后解压到空目录。直接指定其中的 [SKILL.md](SKILL.md)，保留 [references](references/) 与 [scripts](scripts/) 的相对位置。

让助手打开解压后 knowledge-guide 文件夹的上一级目录，附上材料或给出路径，可以用下面这段话开课。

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
2. **从已有作品里借讲法。** 技能附有 27 份示范和参考资料。旁批解释为什么选这张图、这个例子或这个停顿，也说明什么时候可以把这段课撤掉。
3. **让学生手里的例子走到结果。** 沿一个输入、测量值或判断追到它下一次被使用。复杂讲解写好后，老师只凭学生读到的内容再试做一次，把中间缺的步骤补回来。
4. **根据新证据改课。** 临时插问可以接回原例。目标改变时可以重新备课。备稿写完、实际讲过、学生独立做对，分别记录。

### 从这 27 份参考资料开始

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
| 半途需要重新备课 | [重备与换讲法](references/recovery.md) · [Codex 接续](references/classroom.md) |

## 3.4.0-rc.1 更新日志

本地索引覆盖 27 篇教学资料中 20 篇的 51 个片段。输入中文问题和下一步讲法，先看导读，再取可能改变教案的原段。规则可能漏掉含义不明的问题。全部 27 篇仍可按主题整篇读取。

在解压后的 knowledge-guide 目录运行。先看建议，再选编号。下面用 M2 演示如何查看导读、取回原段或分页阅读。

~~~powershell
python -I -B -S scripts/prepare.py --route "继续" --context "已比较一次和分两步计算" --activity "从小算例推广到任意多个位置" --mode lesson
python -I -B -S scripts/prepare.py --guide M2
python -I -B -S scripts/prepare.py M2
python -I -B -S scripts/reader.py read M2
~~~

## 3.3.2 更新日志

从学生熟悉的图出发，检查答案揭晓前学生能独立判断什么。新例子展示怎样从小算例走回一般关系，以及什么时候可以缩短讲解。

## 3.3.1 更新日志

启用本机可选接续后，手动压缩结束时，原会话会收到一条备课消息，无需学生再发言。自动压缩沿用当前请求的接续流程。若老师漏交完成回执，停止前最多提醒一次。已有的课堂登记可以继续用。

## 3.3.0 更新日志

**从一个学习目标找到合适的课。** 学生只给了主题，教师也可以主动核对一段讲解、试做一道练习，再推荐起点。已经选好教材，就照约定的范围，补足它默认的先修。学生也可以合上书听完整的一课。

**把时间留给学生还接不上的一步。** 整门课覆盖什么、一个操作讲多细、推理过程展开多远，可以分别决定。一个人会给损失函数求导，仍可能不知道一次采样从哪里开始、在哪里结束。[练习示范](references/practice.md)展示提示怎样悄悄替学生做了选择。[论文带读](references/paper.md)沿研究问题找回设计取舍，检查简化示例有没有改变原来的判定条件。

**长材料可以按缺口补读。** 在技能根目录运行 `python -I -B -S scripts/reader.py read entry`，逐页单独跟随 NEXT。需要核对时见[正文与回执](references/reading.md)。只在获得许可后检查本次会话。文字在工具回执里出现过，不能证明教师已经理解。下载不会自动安装任何 Hook。

本地 Codex Desktop 内置服务、Codex CLI 与 Claude Code 使用模拟模型端点做过回环测试。OpenCode、WorkBuddy、Google Antigravity、DeepSeek Harness、Gemini CLI、Cursor 已用事件样例检查，尚未确认实机兼容性。

## 沿用的 3.2.x 教学改进

学生可能看懂了每个等号，合上书却想不到下一步。老师可以停在需要作选择的地方，讲清刚得到的结果还留下什么问题，以及哪条线索让下一步值得尝试。

- **备课时**，同时看专业结论与依据、自然语言里的含义和能让人看出差别的实例。课堂上按需要取舍。
- **讲解时**，用递进节点式推理展示思路怎样产生。[两种推导](references/formula.md)对照采样权重的来路，[教师旁批](references/teaching-style.md)把同样的判断用于分析实验结果和解读公告。
- **案例 N** 收录在[教学往返案例](references/classroom-cases.md)中。它用学习 GRPO 前试拟的错误损失说明教学断点，分开标注了脱敏反馈与尚待试教的改写。

原有六个脚本与课堂、私人库的存储格式保持不变。新增两个 Python 文件提供可选的分页与回执核验。

## 沿用的 3.2.0 功能

老师准备沿用上节课的讲法时，会重新判断它成立的条件是否还在。比如学生能正确读出曲线的最高点，但任务多了一条“每天只能审核十件”的限制，原本的选法就需要重新考虑。[重备示范](references/recovery.md)用具体例子说明什么时候值得重构教学，什么时候只需要补一句，什么时候应该把判断留给学生。

本次也包含 3.1 的教学改进和验证工具，区分教师示范与学生独立做过的步骤，并支持用合成材料核对改课效果。

### 可选的 Codex 压缩后恢复

自动接续是本地 Codex 的可选功能。下载或解压不会安装 Hook。只配置旧版 SessionStart 时，手动压缩后仍需等待下一次请求。

1. 将技能安装到 Codex 主目录的 `skills/knowledge-guide`，准备支持 SQLite 的 Python 3.9+ 和具有同账户本地队列的 Codex CLI。
2. 审阅[课堂脚本](scripts/classroom.py)和[接续脚本](scripts/compact_wake.py)。按[完整配置示例](references/classroom.md)将 SessionStart、PostCompact 和 Stop 合并到 hooks.json。保留其他配置，在 Codex 设置里逐条审核并信任。
3. 在正式技能目录执行 `python -I -B -S scripts/classroom.py start` 登记本课。用 status 检查，end 退出。

手动压缩后，原会话会多出一条可见消息，教师备课产生正常用量。队列依赖本地 App Server 的实验接口。若入队失败，用户会收到提示，下一次接续仍可恢复。事件和信任方式见 [Codex 官方说明](https://developers.openai.com/codex/hooks)。

### 跟进一次性约定

学生说，等自己讲完开场再纠音，排练顺畅多了。老师可以主动建议下次排练只这样试一遍，先讲清楚试完怎么办，再听学生决定。同意后，下一位老师能找回这次约定。确实试过，提醒就从待办中撤下，历史保留约定与状态，具体表现留在原课。

如果学生希望今后也能听到类似建议，那是另一项决定。一次排练可以结束，方法仍能保留。学生只问一句或急着离开，也可以自然收课。

私人库的 once 和 finish 专门处理单次约定。老师负责核对学生的真实意思和是否已经兑现，工具负责保存与核对状态。没有后台任务。

## 课程记录与隐私

对话本身就能上课。如需跨会话继续，可授权助手在单独的课程目录里维护教案。优先沿用已有记录，必要时可从 `planning/lesson.md` 开始。新会话需要能读到原件和获准的记录。

私人库工具可以在明确指定的私人目录里保存获准保留的做法、试用和反馈。学生允许跨课参考时，老师可以另外写一句简短观察。普通查询默认不带出别课的题目与原话。整个数据库是本地明文，命令参数可能进入历史。能直接读取数据库的进程仍可查看原始内容。请只向接手者提供你愿意共享的资料。撤下建议保留历史。

3.4.0-rc.1 可读取的存储格式与 3.2.0 相同。已有的自由文本记录不会自动变成单次约定。仅在同意后保存，结束约定时使用当前版本。早期工具可能读不懂带有跨课观察的记录，升级前请备份，并避免不同版本同时写入。公开包不含个人档案、课程教案、真实对话或数据库。

实验工具只用于模拟材料。可选的 JavaScript 调度模块需要兼容宿主与明确许可。两者都不会在后台运行。

### 可选工具

Python 3.9 及以上，仅用标准库。下列 prepare 和 lesson 命令只读。以下示例均不写入，路径替换为你自己的本地目录。写入示例和权限边界见[私人库用法](references/library.md)。

```bash
python scripts/prepare.py --list
python scripts/prepare.py decisions growth
python scripts/lesson.py discover ../my-course
python scripts/lesson.py resume ../my-course planning/lesson.md
python scripts/lesson.py check ../my-course planning/lesson.md
python scripts/experience.py ../my-private-library list
```

## 验证边界

压缩检查使用本地 Codex 运行环境与模拟模型端点，验证事件传递和状态变化。教师是否每次执行、学生学会多少，仍需在实际教学中观察。

隔离模拟中，我们分别核对学生同意前老师说了什么、实际写入了什么、下一位老师看到了什么。工具检查还覆盖重复与并发写入、已履行与未试用的区别，以及旧库兼容性。样本有限，没有测量真人学习增益。

## 版本号

正式版本使用三段数字，依次为主版本号、次版本号和修订号。不兼容的改动更新主版本，向后兼容的功能更新次版本，兼容性修复更新修订号。
