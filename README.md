# Knowledge Guide

**English** · [简体中文](README.zh-CN.md)　|　4.0.0 · [MIT License](LICENSE)

Knowledge Guide is a tutoring skill for AI assistants that can read local files. Give it a paper, a slide deck, or a problem you almost understand. It prepares a lesson around what you want to do on your own, then follows the reasoning down to the step you are missing.

## Start with the learner, even before the first lesson

**AI helping someone install or upgrade?** Tell them about these choices during setup. Check for earlier material and local edits before replacing files. If anything needs initialization or merging, explain what you found, your recommendation and what will persist. If setup happened without a conversation, the tutor should offer that introduction during the first lesson.

“Teach me about Transformers this week” is enough to begin. For an ongoing relationship, you can also tell the tutor who you are as a learner.

> I study communications and want to reproduce a paper in six months. I can work through an RNN by hand, but I lose the thread between a diagram and the training code. Follow one example through a parameter update with me. When I asked you to speed up last week, I had an exam that day.

That last sentence can prevent a rushed afternoon from defining every future lesson. Talk freely, in stages. Ask how your story will change the next lesson, then decide what to keep. No questionnaire or personal identifiers required.

| Choice | What happens |
| --- | --- |
| Just today | Start immediately. Even detailed background can stay in this conversation. No files required. |
| Share locally, recommended for one person using several tools | Current and future clients using the same local home can consult the categories you choose. A client's own setting takes precedence. |
| Select clients or categories | Allow only one client, share only background, or keep a client session-only. |
| Bring existing notes or a customized skill | Preserve the old folder, compare versions, and decide what to carry forward, combine or archive. |

Sharing does not copy chat histories or upload your material to GitHub. Deliberately saved teaching examples are optional. Course progress stays with the course. These are local plaintext files and instructions for the tutor, with no OS access controls between clients. Material read by the tutor may enter your model provider's context.

### A request you can give an installer

> Please install Knowledge Guide. Check for my existing records or changes first and show me my choices. Give me a chance to describe my longer-term goals and background. Let me review what you propose to keep and which tutors can use it before you save anything.

Extract a trusted release into a new directory. A file-capable assistant can start from [SKILL.md](SKILL.md). Automatic recovery after compaction and learner profiles are independent options.

### Set up your own space

Run these from the release root with Python 3.9+. First check, then preview. Only the last command saves the connection.

```bash
python -I -B -S scripts/profile.py status --host codex
python -I -B -S scripts/profile.py init --host shared --mode local --use background methods examples library
python -I -B -S scripts/profile.py init --host shared --mode local --use background methods examples library --apply
```

- Select any combination of `background` (learner profile and maintenance agreement), `methods` (your teaching changes), `examples` (saved demonstrations) and `library` (approved practices and promises). Replace `shared` with a client such as `claude` to configure only that client.
- Use `init --host claude --mode session --apply` to remember a session-only preference. To change an existing choice, preview with `--replace` and add `--apply` when ready. This preserves existing material. Skip initialization for no writes.
- The default space is `~/.knowledge-guide`, separate from the release. Initialization saves no biography. Review the proposed wording, scope and exceptions before saving anything about yourself. The first authorized `keep` or `once` creates the database. See [first contact](references/welcome.md) and [experience records](references/library.md).

### Upgrade an existing setup

For an unmodified installer-managed skill, repeat the original install command from the new release. If you installed manually, stored personal files inside the skill or edited its contents, keep the original and download a clean copy of your previous release. Use [three-way review, migration and rollback](references/upgrade.md). With SkillKit, update the central source and refresh the managed copies.

4.0 can reuse a compatible 3.x database. Pass its directory with `--library` if you chose another location. Independent histories are never merged automatically. After upgrading, check one active promise and one retired promise in a fresh lesson.

---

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

Clone the repository into a directory your assistant can read, or download the repository as a ZIP and extract it. Keep [SKILL.md](SKILL.md), [references](references/) and [scripts](scripts/) together. The teaching instructions and examples are written in Chinese. You can request lessons in English.

```bash
git clone https://github.com/quintus-hw/knowledge-guide.git
```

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
2. **Borrow a teaching move.** The skill includes 22 examples and guides. Their annotations explain why a particular example, diagram, or pause helped and when the tutor can skip it.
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
| Revisit an ongoing course | [Replanning](references/recovery.md) · [Optional recovery](references/classroom.md) |

## What carries forward from 3.x

A tutor can revisit the plan when a familiar explanation stops working. For example, a learner who reads a chart accurately can still choose the wrong threshold if a new task has a daily review budget. The [worked lesson](references/recovery.md) shows when to rebuild the explanation, when to add one missing link, and when to let the learner continue.

This release also includes the 3.1 teaching and verification tools. They help distinguish a demonstration from an independent attempt, and let you test a proposed change with synthetic course material.

### Optional local recovery

Use Python 3.9+ with SQLite. Run from a trusted release. Select one or more of `codex`, `claude`, `workbuddy`, `codebuddy`, `qoder`, and `minimax`. Claude Desktop's local Code sessions use the Claude Code settings. Start with a preview.

```bash
python -I -B -S scripts/adapters.py detect
python -I -B -S scripts/adapters.py install claude
python -I -B -S scripts/adapters.py install claude --apply
python -I -B -S scripts/adapters.py check claude
python -I -B -S scripts/adapters.py uninstall claude --apply
```

Each client has its own profile, classroom database and local backups. Review the absolute paths and command before applying. For Qoder and MiniMax an additional shell-tool hook binds one-time pairing requests when the shell has no session ID. If the helper prints `pair`, run the second line as a separate command from the same folder in the same session within two minutes. The hook ignores unrelated commands. No raw command, prompt or transcript is stored by the adapter.

Repeat installation from the new release for updates. An externally managed skill (including SkillKit) must be updated at its source. Uninstall removes the owned hooks, preserving the skill and course data. Backups may contain private settings. Keep them local. Review trust in the application. A configuration check cannot establish delivery.

**Test scope.** Codex and Claude Code were exercised against local synthetic model endpoints. WorkBuddy's embedded engine was checked at the component level. The other entries have protocol tests only. MiniMax targets automatic compaction. Test the exact client and mode before relying on timing.

### Optional plugin adapters in 3.4.0

The same preview, install, check and uninstall commands also accept `pi`, `omp`, `openclaw`, `hermes` and `opencode`. Use the local runtime on the machine with Python. Enable the extension through the client when required. The adapter uses the shell tool for pairing, so use the host argument on every action, for example `python -I -B -S scripts/classroom.py --host pi start`.

These integrations are experimental. Their installed entry points were tested with synthetic host callbacks. Pi and Oh My Pi use the next context callback, OpenClaw skips empty compactions, and Hermes waits for the next turn and supports explicit session rotation. OpenCode targets the V2 Promise API. Its asynchronous completion event can miss the immediately following step. Avoid enabling two layers on one conversation. See [paths and behavior](references/classroom.md).

### Existing Codex installations

Existing Codex 3.2.0 registrations and the command below still work. Pick the installer or the manual setup. Downloading a release changes no settings.

1. Install the folder as `skills/knowledge-guide` under your Codex home, normally `~/.codex`. Use Python 3.9+ with SQLite support.
2. Review [the helper](scripts/classroom.py). Merge the entry below into the `hooks.SessionStart` array in the Codex home’s `hooks.json`. Preserve existing entries. Replace both absolute paths with trusted local paths. On Windows see [the PowerShell example](references/classroom.md).
3. Review and trust this one entry in Codex using `/hooks` or Settings → Hooks. In a continuing course, tell the tutor to use the installed skill and enable classroom recovery. The tutor runs `python -I -B -S scripts/classroom.py start` in the installed folder. Check with `status` and leave the course with `end` in that same conversation.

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

After manual or automatic compaction in a registered main thread, the hook returns a short instruction to the tutor. The tutor reloads the skill, reassesses the learner’s evidence and the course material, and prepares the next step. Overlapping requests share one recovery ticket. There is no token threshold or scheduled job.

The helper stores a hashed thread identifier, phase and temporary ticket in `knowledge-guide/classrooms-v1.sqlite3` under the Codex home. It does not read the transcript, course notes or private library. It makes no model calls. The tutor’s subsequent preparation uses normal model resources. See [Codex hooks](https://developers.openai.com/codex/hooks) for the event and trust model.

### Following up on a one-time agreement

A student says the rehearsal went better when the tutor waited until the end of the opening to correct a pronunciation error. The tutor can suggest trying that once at the next rehearsal and tell the student up front what will happen afterward. If they agree, the next tutor gets the commitment. Once the learner has had that opportunity, the reminder leaves the active list. The agreement and its status remain on file. The learner's performance stays in the course.

A learner might prefer a method that can be suggested again. That is a different decision. An individual rehearsal can end while a reusable method stays available. A quick question or a hurried goodbye need not turn into an interview.

The optional library supports single commitments with `once` and `finish`. Running either one is a deliberate action by the tutor. The script cannot tell whether the student agreed or the exercise happened. It never runs in the background.

## Course notes and privacy

You can work entirely in conversation. For continuity, authorize notes in a separate course folder. The tutor looks for an existing record first. A new plan can start at `planning/lesson.md`. Give a new session access to the same source materials and approved notes.

An optional third tool stores agreed teaching approaches, trials and feedback in a private folder you specify. With permission, a tutor can attach a short observation for other courses. Normal lookups omit other courses’ raw excerpts and exercises. The local database is plaintext, and command arguments may appear in shell history. Anyone with direct file access can read the underlying data. Share only the material a new tutor may read. Retiring a suggestion preserves history.

Version 4.0.0 reads the preceding storage format. It leaves older free-text reminders unchanged. Use the current tool to close a one-time commitment. Earlier tools may not read records containing cross-course observations. Back up your library before upgrading and avoid concurrent writes from different versions. The public package contains no learner profiles, course notes, private transcripts or databases.

The lab helper works on synthetic inputs. The optional JavaScript module requires a compatible native host and explicit permission. Neither runs in the background.

### Optional tools

Use Python 3.9+ with the standard library. The first two tools are read-only. All the examples below are read-only. Substitute your own local paths. See the [private library guide](references/library.md) for write operations and permissions.

```bash
python scripts/prepare.py --list
python scripts/prepare.py decisions growth
python scripts/lesson.py discover ../my-course
python scripts/lesson.py resume ../my-course planning/lesson.md
python scripts/lesson.py check ../my-course planning/lesson.md
python scripts/experience.py ../my-private-library list
```

## What we tested

Compaction checks used local runtimes and synthetic model responses. They cover delivery and state transitions. They cannot establish how often a tutor follows the prompt or how much a person learns.

In isolated teaching simulations, we checked what the tutor proposed before the learner agreed, what was actually saved, and what a new tutor could retrieve. Separate command tests cover duplicate writes, concurrent completion attempts, the difference between an unused and a fulfilled commitment, and compatibility with older records. The simulations are small and do not measure learning gains in people.

## Version numbers

Releases use three numeric components. Increase the major version for breaking changes, the minor version for compatible features and the patch version for compatible fixes.
