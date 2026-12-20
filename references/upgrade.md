# Upgrading without losing a learner's work · 升级与保留

**AI installers** — Inspect before replacing a folder. Tell the user immediately if you discover older records, edited files or incompatible data. Offer the choices in [first contact](welcome.md) in the user's language. Show the changes to future teaching and the scope of access before applying anything. Never infer permission to read notes, save a profile or share records from an installation request.

## 先选正确的升级方式

先从新包的 [INSTALL.md](../INSTALL.md) 进入。用只读 `scripts/onboard.py` 对照现状。2.0 和早期 RC 按原件指纹识别，3.x 到 5.0 按来源与组件区分。具体差异和并存版本见[旧版接续](../compatibility/GUIDE.md)。

| 手头的情况 | 建议 |
| --- | --- |
| 第一次安装 | 保留通用技能，先说清楚背景、示范和经验可分别选择。无需历史资料即可开课 |
| 安装器管理，文件没改过 | 从新发布包运行原安装命令，先预览，后应用。个人空间保持原位 |
| 旧包内有私人资料、手工安装或直接改过内容 | 停止覆盖。用下方三份材料比较，先预览，备份后再接续 |
| 用 SkillKit 等统一管理 | 比较和更新管理器的源目录，之后经管理器刷新。不要在多个客户端的受管副本上分别操作 |
| 以前只在对话里谈过 | 先问是否有可访问的原记录。没有原件就从学生确认的现状接起，不编造过去 |

有本地修改时不要先解压到旧目录。已登记的公开版本可以离线用指纹比对，省略下面的 `--base BASE`。这种模式只有文件级差异和本地、新版原文。要逐行比较，仍需同版可信原件。未识别版本保留原目录，先人工核对。暂停旧写入，新旧版本不同时写同一个库。

## Compare three versions / 三份材料各是什么

Run the new release's commands from its own directory. Use an untouched copy of the **old** release as BASE, your existing installation as OLD and a separate directory for the new release. For SkillKit use the central source. The first command only inspects, the second writes a private review folder after approval. With a known public build you can omit `--base BASE` for a fingerprint comparison. Supply BASE for full text diffs and merge previews.

```text
python -I -B -S scripts/upgrade.py OLD --base BASE
python -I -B -S scripts/upgrade.py OLD --base BASE --prepare
```

OLD 和 BASE 换成真实目录。个人空间不在默认位置时，所有命令带同一 `--space PATH`。首条命令读取待比较文件，若涉及个人材料先获得许可。第二条在个人空间下的 `migrations/` 生成本次 REVIEW。只写本机，可能含个人原文，切勿发布。

工具按清单逐文件比对旧版、本地版与新版。普通自建文件原地保留，但老师不会自动知道哪些可以读。若要跨端使用，单独批准迁入个人空间并将用途记入 guide。未知扩展、脚本依赖、相对链接和文件夹外的资料需单独确认。工具从不运行旧包的代码。

## Review before applying / 先看未来会怎样教

Review `plan.json`, the original copies under `base`, `local`, `official`, and the edits in `diff`. Non-overlapping Markdown changes may have a suggested three-way `preview`. Overlap stays unresolved. You must review even a clean text merge. **The installed engine stays identical to the official release.** The preview is evidence for the personal teaching layer, never executed or installed as a replacement.

逐项说明原本想解决的困难、新版已经解决了多少、还差什么。如果用户希望保留“碰到证明先试反例”，给他看换一道新题时老师会在何处停笔。合并文字正确，也可能在练习课中提前泄露解法。

确认后只修改 REVIEW 内的 `decisions.json`。未处理的 `review` 和 `conflict` 都会阻止应用。

| 值 | 结果 |
| --- | --- |
| `methods` | 仅 Markdown。把本人确认的讲法、适用条件和例子写到 REVIEW 的 `approved.md`。程序把这份材料作为整体附到个人空间 `customizations/guide.md`，保留旧原文供核查 |
| `archive` | 在审核目录与备份中保留原件。个人旧档从技能目录移除，不导入使用。自改代码只能在确认停用后选这个，仍需运行就停止升级并单独移植 |
| `move` | 仅用于旧版 learner-profile、teaching-cases、maintenance。先按原字节安放到 profile、examples、preferences，目标有不同内容就停止。成功后旧技能目录不再存这些文件 |

Choose `methods` only for reviewed Markdown, and supply the agreed content in `approved.md`. Choose `archive` to preserve the original in the private backup without activating it. For embedded personal documents this removes the old in-package file. Choose `move` for any recognized documents you wish to carry forward. Stop if a code change must keep running. Review the **actual** suggested text with the learner before proceeding.

```text
python -I -B -S scripts/upgrade.py OLD --apply REVIEW
python -I -B -S scripts/profile.py status --host codex
python -I -B -S scripts/upgrade.py OLD --restore REVIEW
```

Apply checks for drift, backs up the replaced files and records their hashes. Restore is a preview until you append `--confirm-restore`. Do not restore if a later change needs preserving. A rollback of skill files does not roll back learner permissions, experience or client settings. Never apply a review supplied by an untrusted party.

应用后按原方式刷新客户端。官方安装器用户重新运行 `adapters.py install HOST` 预览并应用，更新安装收据和插件；SkillKit 用户刷新源。打开新会话，确认 status 返回的是本人同意的资料范围。迁移资料与授权使用资料分开。旧档案里的相对链接以现行入口和迁移后路径为准。看到的条件已经变化时重新判断。

If interrupted, preview restoration from the same review. Already restored files are skipped. A file differing from both known versions stops restoration. Keep the trusted new package separate for this operation.

## Experience library / 私人经验

3.x 的 KGE1 事件格式可以原地接续。数据库版本独立于技能版本。旧约定的范围、撤回历史和一次性状态保持不变。迁移两个独立历史时先选主库，保留另一份待比较，不能用时间戳自动覆盖。以下命令接受数据库所在的**目录**。

```text
python -I -B -S scripts/profile.py audit OLD_LIBRARY
python -I -B -S scripts/profile.py copy-library OLD_LIBRARY NEW_LIBRARY
python -I -B -S scripts/profile.py copy-library OLD_LIBRARY NEW_LIBRARY --apply
```

Audit replays all entries, including retired ones, and reports counts and a digest without printing their contents. Copy uses a SQLite snapshot and verifies the full event stream. It never overwrites the destination or switches clients. Point an approved connection at the verified directory with `init --library NEW_LIBRARY`. Retain the original until verified. An unknown schema or unsupported version blocks conversion. Do not create a replacement empty database.

**升级是否真的成功**还要看新课。核查一条应该提的约定和一条已经结束的约定，再换一个不适合旧办法的情境。老师既能找回用得上的经验、又能放下过期的做法，才有教学接续的证据。
