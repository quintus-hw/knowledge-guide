# Knowledge Guide

**English** · [简体中文](README.zh-CN.md)　|　v3.0.0-rc.2 · [MIT License](LICENSE)

Knowledge Guide is a tutoring skill for AI assistants that can read local files. Give it a paper, a slide deck, or a problem you almost understand. It prepares a lesson around what you want to do on your own, then follows the reasoning down to the step you are missing.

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
2. **Borrow a teaching move.** The skill includes 19 examples and guides. Their annotations explain why a particular example, diagram, or pause helped and when the tutor can skip it.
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

## What changes in this release

A learner once asked for corrections at every pause during a presentation rehearsal. Later, they realized the hard part was resuming an argument after an interruption. The tutor can let them finish the next rehearsal before revisiting the difficult passage. Making this a standing agreement still takes a conversation.

RC2 helps a tutor distinguish the original concern, the actual trial and the evidence that came later. The tutor can skip a drill that no longer helps. The learner decides whether to retire the suggestion permanently. When time is short, the tutor explains what will be dropped and what the learner will still get to practice.

## Course notes and privacy

You can work entirely in conversation. For continuity, authorize notes in a separate course folder. The tutor looks for an existing record first. A new plan can start at `planning/lesson.md`. Give a new session access to the same source materials and approved notes.

An optional third tool stores agreed teaching approaches, trials and feedback in a private folder you specify. With permission, a tutor can attach a short observation for other courses. Normal lookups omit other courses’ raw excerpts and exercises. The local database is plaintext, and command arguments may appear in shell history. Anyone with direct file access can read the underlying data. Share only the material a new tutor may read. Retiring a suggestion preserves history.

RC2 reads RC1 libraries. Once you add a cross-course observation, the old tool cannot parse that entry. Back up your library first and keep the two versions from writing to the same database. The public package contains no learner profiles, course notes, private transcripts or databases.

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

Isolated teaching simulations covered preparation, resuming a course, revising advice and the difference between permission to try something once and permission to share an observation. In a paired handoff, the tutor who saw an updated observation skipped an old drill. The other tutor offered it again. The sample is too small to estimate reliability or learning gains in people. Separate tool checks covered concurrent writes, course filtering, older records and retirement.
