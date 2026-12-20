# Working on Knowledge Guide

For installation, upgrades or handoff, read [INSTALL.md](INSTALL.md) from the new package first. Never overwrite an unknown old installation. For an actual lesson start with [SKILL.md](SKILL.md). A learner's course files and agreements stay outside the public repo.

For development start with [MAINTAINING.md](MAINTAINING.md). Identify what could change for an existing learner, including old readers and saved locations. From the repository root run `python -I -B -S tools/release.py --quick`. The full history check runs before packaging. Do not silence a changed contract by copying in new hashes. Preserve the old format or supply and test the transition. Keep decisions and synthetic fixtures in source control, never user records. No publishing or deployment is implied by an edit.

在 SkillKit 中发现安装副本时，先回有维护工具的源码工作区。正式版由验证后的同一份通用包升级。不要直接在用户正在上课的目录做迁移实验。
