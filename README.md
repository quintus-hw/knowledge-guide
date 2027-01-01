# Knowledge Guide

**English** · [简体中文](README.zh-CN.md)　|　3.4.0-rc.1 · [MIT License](LICENSE)

Knowledge Guide is a tutoring skill for AI assistants that can read local files. Give it a paper, a slide deck, or a problem you almost understand. It prepares a lesson around what you want to do on your own, then follows the reasoning down to the step you are missing.

[Teaching style](references/teaching-style.md) · [Classroom exchanges](references/classroom-cases.md) · [Lesson review](references/teaching-review.md) (Chinese)

**3.4.0-rc.1** · Preview the [case map](case-map.md) and use the local tools to find a passage for the next part of a lesson. The stable release is [3.3.2](https://github.com/quintus-hw/knowledge-guide/releases/tag/3.3.2).

> “I can compute the hidden state of an LSTM. But if the output gate closes, how can the network remember anything?”

A learner can get every number on the first line right and still have that question. Here is where a tutor can help.

## A minute in a lesson

In a simple RNN, the same hidden state goes to the output layer and to the next time step. If that is the picture you remember, it makes sense to worry when the visible state almost disappears.

Now follow one component of an LSTM. Start with a cell state of 1. Keep 90% of it and write nothing new. Set the output gate to 0.01.

| At the end of step 1 | Value | Where it goes |
| --- | ---: | --- |
| Cell state C₁ | 0.9 × 1 = **0.9** | Into the next cell-state update |
| Hidden state H₁ | 0.01 × tanh(0.9) ≈ **0.0072** | To the layer above and into the next gate and candidate computations |

At step 2 the forget gate again keeps 90%. **Which number does it multiply?**

<details>
<summary>Follow both numbers through the next step</summary>

The cell-state update receives **0.9**. With no new write, C₂ = 0.9 × 0.9 = 0.81. If the output gate opens to 0.9, H₂ = 0.9 × tanh(0.81) ≈ **0.60263**.

We never had to reconstruct the memory from 0.0072. That small value still matters. In a running network it helps determine the next gates and candidate along with the next input. We supplied the gate values here to isolate the two paths.

If you already knew that, the next useful place to look is the code that passes both states to the next call.

</details>

A learner who wants practice can stop at the multiplication. Someone reading on the train can hear the entire explanation. The tutor can make the same choice with a circuit diagram, a loss function, or an unfamiliar proof.

## Try it

Download [knowledge-guide-3.4.0-rc.1.zip](https://github.com/quintus-hw/knowledge-guide/releases/download/3.4.0-rc.1/knowledge-guide-3.4.0-rc.1.zip), check it against [SHA256SUMS](https://github.com/quintus-hw/knowledge-guide/releases/download/3.4.0-rc.1/SHA256SUMS) and extract it into an empty folder. Open [SKILL.md](SKILL.md) and keep the [references](references/) and [scripts](scripts/) directories with it. The examples are in Chinese. You can request a lesson in English.

Open the parent directory in a file-aware assistant. Attach your material or give its path, then try this prompt.

> Read `knowledge-guide/SKILL.md` and use its teaching examples as needed. Teach me this paper in English. I know reinforcement learning from robot navigation. I want to explain how one generated answer changes a language model's parameters.

For a new course or a paper study, expect a preparation turn first. The tutor may ask a question if your answer would change the route. Say **“Start”** when ready. To get a lesson immediately, say **“Teach it in this reply.”** A focused question can be answered directly.

| If you want to… | Try saying… |
| --- | --- |
| Follow the source closely | “I have the PDF open. Walk me through the arrows in Figure 3.” |
| Read without the source | “Bring the relevant figure and data into the explanation. I just want to listen.” |
| Try the hard part yourself | “Set up the problem and stop at the first decision I can make.” |
| Change direction | “I can do the update now. Show me what information the judge actually receives.” |
| Pick up later | “Continue from the last worked example in this course folder.” |

## How a lesson takes shape

1. **Start from the material and the learner.** Check what the source actually establishes. Work out which parts of a familiar method still apply and where the learner needs a new idea.
2. **Borrow a teaching move.** The skill includes 27 examples and guides. Their annotations explain why a particular example, diagram, or pause helped and when the tutor can skip it.
3. **Keep the example alive.** Carry one input, measurement, or decision through the important steps. For a long explanation, reread the draft using only the information the learner has seen. Try to finish the task from there.
4. **Adapt when the learner speaks.** A short detour can return to the same example. A change in the goal can change the plan. A prepared explanation, a delivered lesson and independent performance are tracked separately.

### Browse the teaching examples

| What the learner needs | Examples |
| --- | --- |
| Read a claim and check the evidence | [Papers](references/paper.md) · [Courses](references/course.md) · [Labs](references/lab.md) |
| Follow a calculation or a diagram | [Formulas](references/formula.md) · [Processes and pseudocode](references/process.md) · [Figures](references/image.md) |
| Get through a difficult page | [Reworking a lesson](references/rehearsal.md) · [Wording](references/voice.md) · [Page layout](references/page.md) |
| Take over part of the reasoning | [Practice](references/practice.md) · [Dialogue](references/dialogue.md) · [Revisiting an example](references/spiral.md) |
| Keep a longer course coherent | [Preparing the next lesson](references/rolling.md) · [Changing direction](references/continuity.md) · [Handoff](references/relay.md) |
| Understand the tutor’s plan | [Explaining choices](references/decisions.md) · [After-class conversations](references/coffee.md) |
| Learn from a later lesson | [Revising a teaching approach](references/growth.md) · [Private library](references/library.md) |
| Verify a change | [Teaching experiments and debugging](references/inquiry.md) · [Local fixtures](scripts/teaching_lab.py) · [Optional host adapter](scripts/teaching_matrix.mjs) |
| Revisit an ongoing course | [Replanning](references/recovery.md) · [Optional Codex recovery](references/classroom.md) |

## What changed in 3.4.0-rc.1

The local index covers 51 passages from 20 of the 27 teaching guides. A Chinese question and a short description of the next teaching step help the tool suggest passages. It returns pointers first. Read only the passages that could change your plan. The rules can miss ambiguous questions. All 27 guides remain available by topic.

Run these commands in the extracted knowledge-guide directory. Review the suggestions and choose an ID. Here M2 illustrates how to read a guide, get the full passage or read it in pages.

~~~powershell
python -I -B -S scripts/prepare.py --route "继续" --context "已比较一次和分两步计算" --activity "从小算例推广到任意多个位置" --mode lesson
python -I -B -S scripts/prepare.py --guide M2
python -I -B -S scripts/prepare.py M2
python -I -B -S scripts/reader.py read M2
~~~

## What changed in 3.3.2

The tutor starts with the learner’s last familiar diagram and checks what the learner can decide before seeing the answer. The revised examples show how to move from a small calculation to the general rule and when to shorten a lesson.

## What changed in 3.3.1

With the optional local hooks enabled, manual compaction queues a preparation request in the original thread. Automatic compaction continues without an extra queue entry. If a completion receipt is missing, the stop check can request one retry. Existing course registrations carry over.

## What changed in 3.3.0

**Choosing material.** A learner can start with just a topic. The tutor can recommend a route after checking a real explanation and working through a relevant exercise. If you already have a course, the tutor works within its scope and fills in missing prerequisites. You can also ask for a self-contained lesson.

**Choosing the next step.** The tutor distinguishes course coverage, the detail needed for a particular operation, and how much reasoning to show. A learner may know how to differentiate a loss and still need to see exactly what counts as one sample. The [practice examples](references/practice.md) show how a hint can quietly give away the choice. The [paper guide](references/paper.md) follows a design decision back to its evidence and checks whether a simpler example still satisfies the original conditions.

**Reading long files.** The optional [reader](references/reading.md) issues numbered pages and supports targeted rereads. From the skill directory, run `python -I -B -S scripts/reader.py read entry` and follow each NEXT command separately. A matching receipt establishes which text appeared in a particular tool result. It cannot establish comprehension. Only use current-session checks with permission. No host hooks are installed automatically.

The reader was exercised with local Codex Desktop and CLI backends and Claude Code using a simulated endpoint. OpenCode, WorkBuddy, Google Antigravity, DeepSeek Harness, Gemini CLI and Cursor adapters were checked with event fixtures. Live compatibility on those hosts remains unverified.

## Teaching guidance from 3.2.x

A learner may understand every equation on the page and still wonder how anyone thought of the next step. The tutor can pause at that choice, shows what the last result leaves unresolved and explains why a particular move is worth trying.

- **Preparing a lesson.** Keep the precise claim and its evidence, its meaning in everyday language and a revealing example in view. Choose how much to show for the question at hand.
- **Explaining a decision.** [Two derivations](references/formula.md) compare different ways to expose a sampling weight. [Teaching notes](references/teaching-style.md) apply the same approach to evaluating experimental results and interpreting an announcement.
- **Case N.** The [edited classroom exchange](references/classroom-cases.md) separates the learner’s feedback from a proposed rewrite. The example examines a deliberately flawed loss while preparing for GRPO.

The six existing scripts and classroom and library data formats carry over. Two new Python files implement optional reading and receipt checks.

## Features carried over from 3.2.0

A tutor can revisit the plan when a familiar explanation stops working. For example, a learner who reads a chart accurately can still choose the wrong threshold if a new task has a daily review budget. The [worked lesson](references/recovery.md) shows when to rebuild the explanation, when to add one missing link, and when to let the learner continue.

This release also includes the 3.1 teaching and verification tools. They help distinguish a demonstration from an independent attempt, and let you test a proposed change with synthetic course material.

### Optional recovery after Codex compaction

Local Codex recovery is optional. Extracting the package installs no hooks. With SessionStart alone, manual compaction still waits for the next request.

1. Install the skill under `skills/knowledge-guide` in your Codex home. Use Python 3.9+ with SQLite and a local Codex CLI that shares the host account and queue.
2. Review [classroom.py](scripts/classroom.py) and [compact_wake.py](scripts/compact_wake.py). Merge the [three hook entries](references/classroom.md) into hooks.json, preserving other entries. Review and trust each in Codex settings.
3. Run `python -I -B -S scripts/classroom.py start` in the installed skill directory from the course thread. Check with status and opt out with end.

Manual recovery adds a visible message to the same thread. Preparation consumes ordinary model usage. The queue uses an experimental local App Server interface. If submission fails, a warning asks the tutor to recover at the next request. See [Codex hooks](https://developers.openai.com/codex/hooks) for event and trust details.

### Following up on a one-time agreement

A student says the rehearsal went better when the tutor waited until the end of the opening to correct a pronunciation error. The tutor can suggest trying that once at the next rehearsal and tell the student up front what will happen afterward. If they agree, the next tutor gets the commitment. Once the learner has had that opportunity, the reminder leaves the active list. The agreement and its status remain on file. The learner's performance stays in the course.

A learner might prefer a method that can be suggested again. That is a different decision. An individual rehearsal can end while a reusable method stays available. A quick question or a hurried goodbye need not turn into an interview.

The optional library supports single commitments with `once` and `finish`. Running either one is a deliberate action by the tutor. The script cannot tell whether the student agreed or the exercise happened. It never runs in the background.

## Course notes and privacy

You can work entirely in conversation. For continuity, authorize notes in a separate course folder. The tutor looks for an existing record first. A new plan can start at `planning/lesson.md`. Give a new session access to the same source materials and approved notes.

An optional tool stores agreed teaching approaches, trials and feedback in a private folder you specify. With permission, a tutor can attach a short observation for other courses. Normal lookups omit other courses’ raw excerpts and exercises. The local database is plaintext, and command arguments may appear in shell history. Anyone with direct file access can read the underlying data. Share only the material a new tutor may read. Retiring a suggestion preserves history.

Version 3.4.0-rc.1 reads the same storage formats as 3.2.0. It leaves older free-text reminders unchanged. Use the current tool to close a one-time commitment. Earlier tools may not read records containing cross-course observations. Back up your library before upgrading and avoid concurrent writes from different versions. The public package contains no learner profiles, course notes, private transcripts or databases.

The lab helper works on synthetic inputs. The optional JavaScript module requires a compatible native host and explicit permission. Neither runs in the background.

### Optional tools

Use Python 3.9+ with the standard library. The prepare and lesson commands below are read-only. All the examples below are read-only. Substitute your own local paths. See the [private library guide](references/library.md) for write operations and permissions.

```bash
python scripts/prepare.py --list
python scripts/prepare.py decisions growth
python scripts/lesson.py discover ../my-course
python scripts/lesson.py resume ../my-course planning/lesson.md
python scripts/lesson.py check ../my-course planning/lesson.md
python scripts/experience.py ../my-private-library list
```

## What we tested

Compaction checks used local Codex runtimes and a simulated model endpoint. They cover delivery and state transitions. They cannot establish how often a tutor follows the prompt or how much a person learns.

In isolated teaching simulations, we checked what the tutor proposed before the learner agreed, what was actually saved, and what a new tutor could retrieve. Separate command tests cover duplicate writes, concurrent completion attempts, the difference between an unused and a fulfilled commitment, and compatibility with older records. The simulations are small and do not measure learning gains in people.

## Version numbers

Releases use three numeric components. Increase the major version for breaking changes, the minor version for compatible features and the patch version for compatible fixes.
