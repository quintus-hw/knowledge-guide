# Knowledge Guide

**An AI tutor for the moment you know you're lost but can't name what you're missing.**

**English** · [简体中文](README.zh-CN.md) · **5.3.0** · [Published releases](https://github.com/quintus-hw/knowledge-guide/releases) · [MIT](LICENSE)

Give a file-aware assistant a page of notes, a paper or a semester of coursework. Knowledge Guide helps it trace the gap in your understanding back to your own work, prepare a lesson around it and remember which step you wanted to try for yourself. Even if you come back weeks later.

[Install](INSTALL.md) · [Try a lesson](#try-a-lesson) · [Research and design](#why-one-tutor-does-three-jobs) · [Ongoing courses](#weeks-later-you-say-continue) · [Your profile](#your-first-conversation) · [Upgrade](#upgrade-an-existing-setup) · [Recovery](#time-to-prepare-again) · [Evidence](#what-we-tested)

## One sentence is enough

> I want to learn about databases.

The tutor may ask what brought you here. “I just want to get our club accounts right” could change the whole lesson. One payment appears twice in your report.

> “Let's work out where to start. Can you tell the total is off but can't find the extra row? Or have you found the row and want to know why it shows up twice?”

You can ask to see an example while you're still choosing a starting point. Once you settle on one, the tutor sets aside time to prepare. [See why the two tables the tutor had picked no longer fit](references/welcome.md).

You can just ask to learn. The tutor can look at your materials, discuss a choice that matters and return to preparing the lesson once you answer. When it's ready, a simple “Let's go” is enough. You can also ask a focused question or request an immediate explanation.

### Try the author's teaching style

**[First Principles · Read the examples](https://github.com/quintus-hw/knowledge-guide/blob/main/profiles/first-principles.md)** · [Download Markdown](https://raw.githubusercontent.com/quintus-hw/knowledge-guide/main/profiles/first-principles.md)

Why transpose a Jacobian? Start with one dial and two lamps. Once you see how the effects combine, the columns of the matrix start to make sense.

This optional preset uses fresh examples. By default the tutor gets to know you through your own work. To try it, attach the downloaded file with this request.

> Use Knowledge Guide with the attached style for this lesson only. Keep it out of long-term memory. Judge my starting point from our conversation.

Pick just the parts you like, such as short blocks of pseudocode with explanations. For ongoing use, try this request.

> Show me how you'd merge my selections into my local teaching methods. Explain conflicts, which clients would read them and how to undo the change. Wait for my confirmation before writing.

The preset is separate from the 5.3.0 ZIP. For lasting use, merge selected passages into the authorized `methods` file (`guide.md`). Back up existing text and keep unrelated edits. To undo, remove just the additions. Your background and private library can stay as they are.

### Start with the part you can put into words

“I'd like to watch you do it first” gives the tutor enough to plan a demonstration. You can decide what to study in depth after seeing a real task. You can also correct a guess. “I presented because nobody else volunteered” gives a tutor a different reason to choose an exercise than “I like presenting.”

The same tutor gets to know you, opens the [preparation guide](references/prepare.md) when there is enough to start, and uses the [teaching guide](references/teach.md) when you are ready to begin. It might take several exchanges, or your materials might already explain what you need. The tutor picks the page based on the work at hand. The optional recovery hook still handles compaction. There is no new hook that counts messages.

If you agreed to a quiet preparation turn, it may finish with no text. Your client can still show tools and status updates. Tell the tutor when you want to begin or if something changed. You can also ask a quick question or request a demonstration now. Trying an approach in this lesson does not set a preference for future courses.

### Room to outgrow a good lesson

A tutor who always anticipates what you need can miss the moment you stop needing it. Last time, the tutor circled the denominator. This time, you spotted that the survey reached a different population. [See what the tutor did with the next chart](references/portrait.md#同一幅图第二次上墙).

If you keep having to explain the same thing to new tutors, a tutor can suggest a specific detail worth carrying forward. You can keep a teaching approach while leaving the assignment in its original course. You can also leave the whole story there.

## Which part do you want to try yourself?

The teacher sets up two experiments. One student is relieved. Now she can work out what happens. Another feels the lesson is over. He wanted to learn how to choose two conditions that would tell competing explanations apart. [Later they face the same programming problem](references/portrait.md#两个人都说让我自己试试).

**Find the relationship that makes the details fall into place.** When you know the pieces, the tutor can show you that connection early and follow through with the proof. When you want to discover it yourself, the tutor can lay out the evidence and leave the decision to you.

An experience you choose to share can help another tutor understand your preferences. Course progress stays with the course. You decide what to carry forward, which tutors may refer to it and whether to ask again before using it. Withdrawing an agreement leaves independent copies you wrote elsewhere untouched. [See the conversation](references/coffee.md#下次留给你以后).

Version 5.3 uses the same local storage. Long profile and method documents can show headings from later pages. Following the supplied page links checks for revisions. No new background service or setup is required.

## Will my next tutor remember me?

Maybe it took six months for your tutor to learn why you ask for the original chart. You need to trace every number back to the paper. A software update should spare you that conversation. **You choose which records to keep and which tutors may use them.**

**Coming from 5.0, 5.1 or 5.2?** Keep your profile, private library and courses without starting over. Version 5.3.0 can compare eight public builds offline, including two that predate version metadata. Keep your old folder, unpack the update separately, and give your assistant this request.

> Start with [INSTALL.md](INSTALL.md) in the new package. Run the read-only check on my old installation and edits. Explain what can stay and what needs a decision. Ask before accessing my learner space or changing permissions. Keep the originals and a verified way back.

For a one-off lesson, [start here](#try-a-lesson). A previous conversation alone is no guarantee of a recoverable record. Moving machines or sharing a library across versions? See the [compatibility notes](compatibility/GUIDE.md).

## The teacher folded back the ninth square

> “I got this one right. Why are we doing it again?”

Seven squares in a row. A window three squares wide slides two squares at a time. Count only the positions where the whole window fits. The student wrote **3**. Full marks.

In the margin, in faint pencil, **divide seven by two and round down**.

The teacher was about to change seven to nine. First he tried it himself.

| Strip length | Where the window fits, counting from zero | The pencil rule |
| --- | --- | --- |
| Seven squares | 0, 2, 4 → **3** positions | **3** |
| Nine squares | 0, 2, 4, 6 → **4** positions | **4** |

Nine would let the same shortcut slip by.

“Hold on. That question was for me.”

He folded the ninth square under the paper.

<details>
<summary><b>Eight squares left. What would the student say?</b></summary>

The student stopped at square six.

“I think I'm one square short.”

The vertical line is the fold.

```text
 0 1 2 3 4 5 6 7 │ 8
[0 1 2]          │
    [2 3 4]      │
        [4 5 6]  │
            [6 7 │ 8]
```

A window starting at 6 needs squares 6, 7 and 8. The strip ends at 7. It fits in **3** places. The pencil rule says **4**. Now they could both see where the answers parted ways.

</details>

<details>
<summary><b>The same paper has another ending.</b></summary>

“That was my first try. Look on the back.”

The student had drawn the windows, crossed out the last one and written “past the edge.”

The teacher slid the eight squares across the desk. “Your turn. Can you give me a problem where that shortcut would fool me?”

The student unfolded the ninth square.

</details>

We wrote this [classroom story](references/office.md) for AI tutors. Before you turned the paper over, you might already have decided what the student needed.

**Two students can get the same answer for very different reasons.** In a study of one-to-one tutoring about the human circulatory system, Chi, Siler, and Jeong (2004) found that tutors could judge how closely students’ ideas matched the textbook, yet struggled to recognize how students put those ideas together in their own explanations. [Can Tutors Monitor Students’ Understanding Accurately?](https://doi.org/10.1207/s1532690xci2203_4)

We want students to have a chance to correct the tutor, too. Folding back a square tests the shortcut. Turning the paper over tests the teacher’s hunch. The study examined human tutoring. Knowledge Guide needs to be evaluated separately.

## The teacher we have in mind

**Someone who knows you as well as a longtime teacher and still brings the curiosity, judgment and care of someone meeting you for the first time.**

If you can name the concept you need, you're halfway to an answer. A harder question is “I follow every page of this paper. Why can't I explain what they did?” Finding the missing connection is part of the tutor's job.

| You say | Where a lesson might go |
| --- | --- |
| “Walk me through this paper.” | Preparing for a discussion or reproducing the method? Follow one example through the original diagram, the output and the feedback. Check what the experiments actually establish. |
| “I know the formula. I get stuck on new problems.” | Try a problem without the chapter heading. See whether the hard part is choosing a method, recalling the formula or doing the calculation. |
| “I should finish these three books first.” | Identify the prerequisites that will actually block you. Compare the cost of a detour with the depth you'd gain from it. |
| “Are you sure?” | Return to the page in front of you. A result might need correcting, the explanation might need work, or you may have been answering different questions. |

We teach through [whole lessons](references/rehearsal.md). A tutor can study when to bring back a diagram, where to pause in a line of pseudocode, and why an experienced teacher might set aside half the lesson. How to teach this page to you is still a judgment call.

> Find problems with an engineer’s rigor. Pass on insight with a teacher’s craft. Test the result with a researcher’s honesty.

## Why one tutor does three jobs

> “Where would you like the first lesson to start?”  
> “Let's start there.”

That answer may settle the topic. If the tutor had already prepared the lesson and asked “Ready to begin?”, the same words could be an invitation to teach. **The tutor needs to remember its own question.**

The same tutor talks with you, prepares independently, then teaches. You can give your background, goal and time limit in one message, or ask to see an example before deciding. The tutor explains what you're deciding together. Once it knows enough to prepare a useful lesson, it takes over the work. You don't have to learn a set of commands.

[Clark and Brennan (1991)](https://web.stanford.edu/~clark/1990s/Clark%2C%20H.H.%20_%20Brennan%2C%20S.E.%20_Grounding%20in%20communication_%201991.pdf#page=2) describe how people establish enough shared understanding for the task at hand. You and your tutor might agree on where to start today while your future research interests are still an open question. That's enough to prepare the first lesson.

<details>
<summary><b>Could splitting the work across turns make a tutor lose the thread?</b></summary>

The studies below examined different tasks and systems. They shaped our design. For observations about Knowledge Guide itself, see [our classroom trials](#what-we-tested).

**Whose work gets split up?** [Sun et al. (2024), Table 2](https://aclanthology.org/2024.findings-acl.449.pdf#page=5) compared drafting, critiquing and revising summaries across prompts with doing all three in one prompt. In human judgments of overall quality, the chained GPT-4 approach had 14 wins, 8 ties and 8 losses. [Laban et al. (2025)](https://arxiv.org/abs/2505.06120) studied six generation tasks where users supplied information over several turns. Models often answered early and stuck too closely to their first attempt. We let the tutor consult [preparation](references/prepare.md) and [teaching](references/teach.md) guidance separately while keeping your requirements together.

**What changes because a plan exists?** In a study of the math tutor ScaffoldLM, [Li et al. (2026), Table 3](https://aclanthology.org/2026.acl-long.325.pdf#page=8) report a guidance quality score of 0.525 with the full system and 0.468 when they removed the plan. A model judged simulated dialogues for this metric. Our test is concrete. If you said “I'd like to try the next one myself,” can a new tutor tell from the notes where to stop?

**Did following the plan actually help?** In a study with 17 secondary school students, [Puech et al. (2025)](https://aclanthology.org/2025.findings-acl.1348.pdf#page=8) steered a model toward a specific teaching strategy. Students' ratings of helpfulness didn't rise with adherence. So we also check whether you can correct the tutor, change direction, or get an answer you need right away.

</details>

## Try a lesson

[Download the ZIP](https://github.com/quintus-hw/knowledge-guide/releases/download/5.3.0/knowledge-guide-5.3.0.zip) · [SHA256SUMS](https://github.com/quintus-hw/knowledge-guide/releases/download/5.3.0/SHA256SUMS)

Extract the ZIP into a new directory. Keep any existing installation intact.

Keep [SKILL.md](SKILL.md), [references](references/) and [scripts](scripts/) together. Open the parent folder in your assistant, attach a page of your work and try this.

> Read `knowledge-guide/SKILL.md` and teach me this page in English. I can't put my finger on what's missing. Look at the two lines I wrote in the margin and choose a place to start.

**A few words can be enough.** The tutor can use your material to describe situations you might recognize. Pick the closest, say “none of these” or leave it to the tutor. [Two learners with similar answers](references/welcome.md) can need very different lessons.

If you agree to a quiet preparation turn, the client can show it has finished without displaying a written reply. Ask to begin whenever you like, or send another detail first. You can ask for a visible update or say **“Teach it in this reply.”** A focused question can get a direct answer. The teaching examples are in Chinese. You can ask for a lesson in your language. Profiles and hooks are optional.

| If you want to… | Try saying… |
| --- | --- |
| Follow the source closely | “I have the PDF open. Walk me through the arrows in Figure 3.” |
| Read without the source | “Bring the relevant figure and data into the explanation. I just want to listen.” |
| Try the hard part yourself | “Set up the problem and stop at the first decision I can make.” |
| Change direction | “I can do the update now. Show me what information the judge actually receives.” |
| Pick up later | “Continue from the last worked example in this course folder.” |

<details>
<summary><b>A minute in a lesson · If the LSTM output gate closes, where does the memory go?</b></summary>

In a simple RNN, the same hidden state goes to the output layer and to the next time step. If that is the picture you remember, it makes sense to worry when the visible state almost disappears.

Now follow one component of an LSTM. Start with a cell state of 1. Keep 90% of it and write nothing new. Set the output gate to 0.01.

| At the end of step 1 | Value | Where it goes |
| --- | ---: | --- |
| Cell state C₁ | 0.9 × 1 = **0.9** | Into the next cell-state update |
| Hidden state H₁ | 0.01 × tanh(0.9) ≈ **0.0072** | To the layer above and into the next gate and candidate computations |

At step 2 the forget gate again keeps 90%. **Which number does it multiply?**

The cell-state update receives **0.9**. With no new write, C₂ = 0.9 × 0.9 = 0.81. If the output gate opens to 0.9, H₂ = 0.9 × tanh(0.81) ≈ **0.60263**.

We never had to reconstruct the memory from 0.0072. That small value still matters. In a running network it helps determine the next gates and candidate along with the next input. We supplied the gate values here to isolate the two paths.

If you already knew that, the next useful place to look is the code that passes both states to the next call.

A learner who wants practice can stop at the multiplication. Someone reading on the train can hear the entire explanation. The tutor can make the same choice with a circuit diagram, a loss function, or an unfamiliar proof.

</details>

## Weeks later, you say “continue”

In a simulated digital circuits class, a student wanted to test whether reset took priority. They turned it on and saw the circuit return to idle. The tutor noticed a problem. From that state, the circuit would have returned to idle anyway.

“Let me pick a different input next time.”

The tutor left that choice open in the course notes. A new tutor came in with no chat history. The student said, “Let's continue. Let me try first.” The new tutor picked up the unfinished experiment and let the student choose an input and predict what would happen with reset on and off.

**Good notes can preserve the very step you wanted to do yourself.**

A single paper can deserve serious preparation. A six-month course can still make room for a quick vocabulary question. When materials and conversations start to accumulate, the tutor can propose a plan and confirm the folder, the scope of the record and who may maintain it.

| Choose | What the next tutor can use |
| --- | --- |
| Your current notes | Existing Markdown can stay exactly where it is. Read-only access is fine. |
| A local bookmark | With permission, save the course location and entry page. Optionally connect recovery. Keep editing your own files. |
| A managed project | `planning/INDEX.md` maps the course. Track branches, material use, evidence and return points. Review conflicts and restore earlier revisions. |

Protect the course folder and the local history under `~/.knowledge-guide/projects/`. Moving a course or changing machines requires a separate handoff. See [projects](references/project.md), [course navigation](references/navigation.md) and [three examples](references/project-examples.md).

## Your first conversation

**If an assistant is installing or upgrading the skill, try this message.**

> Check my existing setup, teaching changes and personal records. Show me what could carry over, where it would live and who could use it. Let me tell you about my longer-term goals and review the proposed text before you save anything.

Assistants should explain these choices during installation or at the first lesson. If an upgrade involves merging local changes, show the learner what's at stake before writing.

“Help me with statistics this week” is enough to start. For a longer course, you might say more.

> I work with surveys and I'm comfortable in spreadsheets, but I can't explain a confidence interval in a paper. In two months I'll have to present to my team. Please start with a table I recognize, then show me the formula. Yesterday I asked you to speed up because I had a bus to catch.

That last sentence can prevent a rushed afternoon from defining every future lesson. Talk freely, in stages. Ask how your story will change the next lesson, then decide what to keep. No questionnaire or personal identifiers required.

| Choice | What happens |
| --- | --- |
| Just today | Start immediately. Even detailed background can stay in this conversation. No files required. |
| Share locally, recommended for one person using several tools | Current and future clients using the same local home can consult the categories you choose. A client's own setting takes precedence. |
| Select clients or categories | Allow only one client, share only background, or keep a client session-only. |
| Bring existing notes or a customized skill | Preserve the old folder, compare versions, and decide what to carry forward, combine or archive. |

Sharing does not copy chat histories or upload your material to GitHub. Deliberately saved teaching examples are optional. Course progress stays with the course. These are local plaintext files and instructions for the tutor, with no OS access controls between clients. Material read by the tutor may enter your model provider's context.

<details>
<summary><b>What can a new tutor read when the lesson is ready?</b></summary>

A tutor taking over an existing lesson can pick up the background, teaching preferences and active agreement summaries you approved. They can check the original terms of a relevant agreement and start teaching in the same reply. Follow-up questions can use what the tutor already knows. You can also ask to use only the material in this conversation.

Run `python -I -B -S scripts/context.py` from the skill directory to preview the handoff. **Its output may contain personal information.** Keep it out of public reports. Use `profile.py status` to check settings alone. This read-only tool follows the current client's permissions. It creates no cache or hooks and has no per-message schedule. See the [handoff guide](references/welcome.md).

</details>

<details>
<summary><b>Set up a local space and choose what to share</b></summary>

Run these from the release root with Python 3.9+. First check, then preview. Only the last command saves the connection.

```bash
python -I -B -S scripts/profile.py status --host codex
python -I -B -S scripts/profile.py init --host shared --mode local --use background methods examples library
python -I -B -S scripts/profile.py init --host shared --mode local --use background methods examples library --apply
```

- Select any combination of `background` (learner profile and maintenance agreement), `methods` (your teaching changes), `examples` (saved demonstrations) and `library` (approved practices and promises). Replace `shared` with a client such as `claude` to configure only that client.
- Use `init --host claude --mode session --apply` to remember a session-only preference. To change an existing choice, preview with `--replace` and add `--apply` when ready. This preserves existing material. Skip initialization for no writes.
- The default space is `~/.knowledge-guide`, separate from the release. Initialization saves no biography. Review the proposed wording, scope and exceptions before saving anything about yourself. The first authorized `keep` or `once` creates the database. See [first contact](references/welcome.md) and [experience records](references/library.md).

</details>

### Upgrade an existing setup

From the separate new package, use this read-only check to inspect just the old folder without opening your learner space.

```bash
python -I -B -S scripts/onboard.py --target "OLD" --installation-only
```

To include approved local settings, use `python -I -B -S scripts/onboard.py --host codex`, replacing `codex` with your client. For SkillKit, upgrade the central source and refresh clients through the manager. You can [archive an old profile and keep a custom teaching method](references/upgrade.md) as separate decisions.

| Previous setup | What to expect |
| --- | --- |
| 2.0.0 or early RC | Recognize published files by their digests. Keep ambiguous copies separate. |
| 3.0.0 or 3.2.0 | Review three possible embedded personal documents. Verify any KGE1 library separately. |
| 4.0.0, 5.0.0, 5.1.0 or 5.2.0 | Retain profiles and permissions. Leave existing projects in place. |
| Edited, conflicting or unlisted build | Preserve local changes and use a trusted clean baseline for [review and rollback](references/upgrade.md). |

Use `--peer` for another installation. Pass `--course` for a particular course when you return to it. There is no global course scan.

Versions since 4.0 can reuse a compatible 3.x database. If you chose another location, pass its directory to `scripts/profile.py init` with `--library`. Independent histories are never merged automatically. After upgrading, check one active promise and one retired promise in a fresh lesson.

## Time to prepare again

When a long conversation gets compressed, a summary can keep the next topic and lose the reason for choosing it. For a registered class, an optional hook sends a short cue. The tutor reopens the skill and considers your work and the source material before consulting the previous plan. A plan that still fits can stay.

By default, preparation gets its own turn. If your client waits for input, say “continue” to pick up where you left off. You can request an immediate answer. There are no scheduled scans or per-message reminders. The hook itself makes no model calls. The tutor’s preparation uses normal model resources.

Use a trusted release and Python 3.9+ with SQLite. Preview the commands and keep client approval in your hands. For SkillKit-managed copies, upgrade the central source through the manager.

<details>
<summary><b>Client adapters · install, verify and remove</b></summary>

### Optional local recovery

Use Python 3.9+ with SQLite. Run from a trusted release. Select one or more of `codex`, `claude`, `workbuddy`, `codebuddy`, `qoder`, and `minimax`. Claude Desktop's local Code sessions use the Claude Code settings. Start with a preview.

```bash
python -I -B -S scripts/adapters.py detect
python -I -B -S scripts/adapters.py install claude
python -I -B -S scripts/adapters.py install claude --apply
python -I -B -S scripts/adapters.py check claude
```

To remove an adapter, preview `python -I -B -S scripts/adapters.py uninstall claude`, then add `--apply` once approved.

Each client has its own classroom database and local backups. Learner profiles can be shared. Review the absolute paths and command before applying. For Qoder and MiniMax an additional shell-tool hook binds one-time pairing requests when the shell has no session ID. If the helper prints `pair`, run the second line as a separate command from the same folder in the same session within two minutes. The hook ignores unrelated commands. No raw command, prompt or transcript is stored by the adapter.

Repeat installation from the new release for updates. An externally managed skill (including SkillKit) must be updated at its source. Uninstall removes the owned hooks, preserving the skill and course data. Backups may contain private settings. Keep them local. Review trust in the application. A configuration check cannot establish delivery.

**Test scope.** Codex and Claude Code were exercised against local synthetic model endpoints. WorkBuddy's embedded engine was checked at the component level. The other entries have protocol tests only. MiniMax targets automatic compaction. Test the exact client and mode before relying on timing.

### Optional plugin adapters

The same preview, install, check and uninstall commands also accept `pi`, `omp`, `openclaw`, `hermes` and `opencode`. Use the local runtime on the machine with Python. Enable the extension through the client when required. The adapter uses the shell tool for pairing, so use the host argument on every action, for example `python -I -B -S scripts/classroom.py --host pi start`.

These integrations are experimental. Their installed entry points were tested with synthetic host callbacks. Pi and Oh My Pi use the next context callback, OpenClaw skips empty compactions, and Hermes waits for the next turn and supports explicit session rotation. OpenCode targets the V2 Promise API. Its asynchronous completion event can miss the immediately following step. Avoid enabling two layers on one conversation. See [paths and behavior](references/classroom.md).

</details>

<details>
<summary><b>Existing Codex installations and classroom registration</b></summary>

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

After manual or automatic compaction in a registered main thread, the hook returns a short instruction to the tutor. The tutor reloads the skill, reassesses the learner’s evidence and the course material, and prepares the next step. A full preparation normally gets a turn of its own. If your client waits for input, say “continue” to pick up the interrupted question. The hook cannot send that message for you. Overlapping requests share one recovery ticket. There is no token threshold or scheduled job.


The classroom state stores a hashed session ID, phase and temporary ticket. A linked project also stores its path and identifier. Ending registration leaves course files in place. See the [recovery guide](references/classroom.md).

</details>

## Which parts follow you to another course?

A rushed afternoon can stay in the past. When something genuinely helps, the tutor can propose trying it again and explain why. You decide whether it belongs to this course, a single future lesson or a reusable suggestion. Long-term records require your approval.

<details>
<summary><b>One-time agreements, the private library and privacy</b></summary>

A student says the rehearsal went better when the tutor waited until the end of the opening to correct a pronunciation error. The tutor can suggest trying that once at the next rehearsal and tell the student up front what will happen afterward. If they agree, the next tutor gets the commitment. Once the learner has had that opportunity, the reminder leaves the active list. The agreement and its status remain on file. The learner's performance stays in the course.

A learner might prefer a method that can be suggested again. That is a different decision. An individual rehearsal can end while a reusable method stays available. A quick question or a hurried goodbye need not turn into an interview.

The optional library supports single commitments with `once` and `finish`. Running either one is a deliberate action by the tutor. The script cannot tell whether the student agreed or the exercise happened. It never runs in the background.

## Course notes and privacy

You can work entirely in conversation. For continuity, authorize notes in a separate course folder. The tutor looks for an existing record first. A new plan can start at `planning/lesson.md`. Give a new session access to the same source materials and approved notes.

Sometimes the most useful handoff is “I watched you solve the last one. Let me try the next.” Keep one current starting point per topic. If an old plan conflicts with what happened, the tutor should check your work and update the relevant passage in the approved notes. No background process rewrites your course files.

An optional tool stores agreed teaching approaches, trials and feedback in a private folder you specify. With permission, a tutor can attach a short observation for other courses. Normal lookups omit other courses’ raw excerpts and exercises. The local database is plaintext, and command arguments may appear in shell history. Anyone with direct file access can read the underlying data. Share only the material a new tutor may read. Retiring a suggestion preserves history.

Version 5.3.0 reuses the 4.0.0, 5.0.0, 5.1.0 and 5.2.0 profile and library. It leaves older free-text reminders unchanged. Use the current tool to close a one-time commitment. Back up your library before upgrading and avoid concurrent writes from different versions. The public package contains no learner profiles, course notes, private transcripts or databases.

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

</details>

<details>
<summary><b>Find an example by teaching challenge</b></summary>

1. **Start from the material and the learner.** Check what the source actually establishes. Work out which parts of a familiar method still apply and where the learner needs a new idea.
2. **Borrow a teaching move.** Choose an example that speaks to the learner’s difficulty. Their annotations explain why a particular example, diagram, or pause helped and when the tutor can skip it.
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

</details>

## What we tested

### 5.3.0 · What should follow you into another course?

A learner wanted the correct final value up front so they could trace a program independently. With permission, only that approach traveled to a recurrent networks lesson. The new tutor demonstrated on a separate input and left the actual exercise open. When the learner ran short of time, the tutor showed the full solution and recorded that independent performance was still unknown.

Six independent tutors took 19 turns with simulated learners. Both initial tutors starting a new course jumped into teaching. After an entry guide revision, two fresh tutors revisited two scenarios. One prepared quietly in a separate turn. The other considered offering cross-course reuse but left that idea in the lesson notes. Proactive offers remain inconsistent. These small trials illustrate behavior and cannot establish learning gains.

### 5.2 · After choosing a starting point

**“Let's start the first lesson there.”** One simulated learner who said this later told a classmate they had just picked a topic. They expected the tutor to prepare next. During 5.2 development, two pairs of simulated learners read opening messages. In each pair, one saw an extra sentence explaining that the two were still deciding where to start. All four saw the plan for what would follow. All four expected a quiet turn.

In two separate SQL lessons with unscripted replies, one tutor demonstrated immediately and the other prepared first. Both produced correct queries. Their questions and the students' replies differed, so we cannot attribute the outcome to a single sentence. The trials give us a reason to listen closely to what the learner agreed to. They do not measure learning gains in people.

### 5.2.0 chapter and handoff checks

We used the same package in three isolated classrooms with simulated learners, covering 15 tutor replies. One learner named a chapter. Another wanted to trace training through two implementations. Both tutors planned how to compare the code later in the chapter before teaching began. One sent a progress message before loading the skill, so the preparation turn was visible even though teaching waited. Both tutors returned to the original example after a detour. They recorded the detour only on their return.

A third tutor inherited notes that disagreed about the last lesson. It checked the learner's earlier explanation, corrected the starting point and left the exercise for the learner. These small trials check specific behaviors. Long-term learning outcomes and live classroom behavior across clients remain open questions.

### Earlier handoff and recovery trials

**Changing tutors.** The circuits example above comes from a handoff between two independent AI tutors in a simulated course. The new tutor had the course files. When the student briefly asked about a Python operator, the tutor answered directly without editing the plan.

**Preparing again.** Two worksheets had identical full marks. One supplied a stationary point, the other supplied its classification. The tutor needed to give the student a chance to do whichever step had been supplied. Both tutors receiving a recovery cue chose the right exercise, but both started teaching during preparation. After we reconciled conflicting instructions and clarified the receipt, two fresh tutors waited for the next turn. Two tutors without a cue also chose appropriate exercises.

These eight tutors were real model sessions with simulated students. We replayed short summaries and script-generated cues. Separate client tests exercised compaction against a local mock endpoint. Small trials like these cannot establish lasting reliability or learning gains in people.

<details>
<summary><b>Did the classroom story itself help?</b></summary>

We sent six independent tutors into simulated lessons. This time there were no windows or squares. A student had averaged two class means, (78 + 90) ÷ 2 = 84. An earlier tutor had crossed it out. The key was in an attendance sheet.

All 30 students in one class sat the exam. In the other class, two absences out of 32 made **84 correct**. Twelve absences instead meant only 20 had sat the exam, bringing the combined mean down to **82.8**. In the second turn the student challenged the tutor to explain how to tell.

Using one development build of 5.0, we tried the original text, direct instructions and the story, once per version and attendance sheet. For this trial the story appeared in the required reading. All six tutors found the attachment, got the answer right and explained how to decide next time. **This test couldn't distinguish the three approaches.** We left the story in the optional library. When will a tutor reach for it? What happens if they miss the attachment the first time? Those questions are still open.

</details>

[5.2 baseline tests](https://github.com/quintus-hw/knowledge-guide/tree/5.2.0/tests) · [Evaluation notes](references/inquiry.md) · [Releases](https://github.com/quintus-hw/knowledge-guide/releases)

Releases use `major.minor.patch`. Before upgrading, back up the previous installation and your local learner space.
