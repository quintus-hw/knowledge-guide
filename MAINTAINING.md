# 接手这个项目 · Maintainer guide

这门课上次停在了哪里？学生答应留下什么？他亲自做了哪一步？下一位老师还找得到吗？这几个问题贯穿安装、更新和教学。目录、数据库与回执是证据的一部分。看学生实际能得到怎样的课，才能判断教学改动。仅做安装时见 [INSTALL.md](INSTALL.md)。

## 为什么要保留这些边界

早期 2.0.0 和 3.0 候选版在文件里没有发布号。5.0 的比较工具曾拒绝这两种旧包，名字相同不足以证明来源。现在按公开 Git 对象记录核心文件指纹。旧文件只当数据读取。没有识别到就保留、询问、人工核对。不能靠执行用户旧代码来恢复它。

手写资料有价值。之前一位教师留下了完整的课程记录，却没有选择正式项目库。只读接课、按需登记与带历史项目分别存在。改变项目入口、摘要或数据库前，实际演练一门已有课。介入旧课的授权不随升级扩大。

在一次短课堂回放中，两位教师读完材料并回执，却立即在本轮出题。重备指令与操作说明曾相互矛盾。后来两次回放分轮了。这个结果不能保证长期收益。若改变恢复逻辑，至少保留一个普通对话、一个旧课堂、一次独立重备和重复唤醒。用户的教学偏好、进度和真实语料不要带进公共仓库。

## 改动前后

1. 从正式源码建隔离副本。SkillKit 是部署目标。用 `python -I -B -S tools/release.py --quick` 检查当前版本的契约和已审核的文件指纹。正常的文档改稿不需要递增数据格式号。
2. 教学方法改变时，在[教学研究](references/inquiry.md)中找一个可能推翻本次改进的情形。原本的行为仍然合适时，新版本应当能保留它。模拟材料和付费教师实验分开，后者单独征得授权。
3. 查看 [格式清单](compatibility/manifest.json) 与 [历史说明](compatibility/GUIDE.md)。涉及旧读写、授权、脚本、文件移动或删除时先给出失败样例。改了工具却没审阅，快速检查会报告相应组件和当前指纹。先核对变更与测试，再在 `tools/compatibility-review.json` 手动更新对应项的决定及指纹。指纹只指出需要审阅，不能证明审阅质量。
4. 正式打包前运行下方完整命令。它复核历史 Git 对象、公开文件、安装与回退测试。工具和配置变化还需在临时用户目录核对宿主及适配器。不把“有配置”写成“真实用户已触发”。

## 新版本怎样接进来

- 更新 SKILL.md、两份 README 和 manifest 的产品号。使用三段数字。已有正式版本添加到 history，使用完整提交号和它当时的格式组合，保留所有旧行。用 `python -I -B -S tools/history.py --write` 从本地完整 Git 历史重新计算 sources.json。不要从日用目录生成指纹。
- 每个持久组件分别声明可读、可写和当前格式。格式不变就沿用。发生真实变化时，先决定旧读法、混用写入和降级边界。为每一步写确定性的转换与回退测试，声明有向路径，显式实现操作、注册处理并更新 release.py 中的实施核对。路径规划只能使用已经实现并允许的操作。没有实现的边会被拒绝，清单本身不能执行任意代码。
- 现有唯一需要迁走的内嵌文档转换名为 review_documents。它由 upgrade.py 的预览、逐项决策、带校验的写入与恢复实施。KGE1、个人连接、项目、书签和压缩协议的原格式保持不变。程序没有自动转换尚不存在的数据库世代。旧格式不能可靠接续时，明确阻止写入或提供独立试用目录。
- 变动涉及多人或多端写入时，先让旧写入者暂停。旧进程不会遵守未来新加的锁。保留当前可读副本、核对历史，必要时选择隔离迁移或先升级其他端。记录范围、混合历史合并和客户端授权仍由本人决定。
- 旧版文件如要退休，需设计保留和恢复路径。版本号更大、校验通过、Markdown 可以合并，都不自动授权删除原件或使用个人资料。

## 完整检查和打包

需要完整公开 Git 历史、Python 3.9+、Git 和用于适配器测试的 Node.js。请为每次构建指定一个新目录。

```bash
python -I -B -S tools/release.py
python -I -B -S tools/release.py --build ../kg-release
```

第二条包含第一条的全部检查。解压源码没有 .git 时加 `--history-repo PATH`，指向有完整历史和标签的干净公开仓库。不要用缺少旧提交的浅克隆做正式发布。当前包只装载教学与安装所需内容。源码另含测试、维护者入口和 CI。每次发布前还应人工检查 Git 树、历史合成材料和发布说明中是否夹带身份信息。

GitHub 工作流在拉取请求、主分支和数字标签上运行，仅读取仓库。若要让它在远端成为必经步骤，需要仓库管理者实际设置受保护分支和标签。工作流不会主动发布。获得发布授权后，确认提交、同名附注标签、发布件和下载回验一致，用户的 SkillKit 中央源和各客户端再单独验证。不要在开发时触碰个人资料。

## English

Use the quick check before and after edits. If a surface changes, identify the impact on existing installations, add or update regression tests, and review the decision before recording the new digest. Keep historical sources pinned. A digest is a prompt for review. The full command tests archived clean and modified installations in disposable homes. Only a successful full check can create a distribution. CI has no deployment credentials or release step. A hosted required-check policy must be configured separately by the repository owner.
