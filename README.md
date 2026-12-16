# Knowledge Guide

**English** · [简体中文](README.zh-CN.md)　|　v2.0.0 · [MIT License](LICENSE)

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

The cell-state update receives **0.9**. With no new write, C₂ = 0.9 × 0.9 = 0.81. If the output gate opens to 0.9, H₂ = 0.9 × tanh(0.81) ≈ **0.55522**.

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
2. **Borrow a teaching move.** The skill includes 15 worked pieces. Their annotations explain why a particular example, diagram, or pause helped and when the tutor can skip it.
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

## Course notes and privacy

The skill can work entirely in conversation. For a longer course, you can authorize the assistant to maintain notes in a **separate course folder**. It looks for an existing record first. A new plan can start at `planning/lesson.md`. Give a new session access to the same materials and notes to resume.

This distribution contains no personal learner profile, private conversation archive or student course files. Keep your materials outside the public repository. The assistant you choose determines which files it can access and how it handles their contents.

### Optional tools

Both scripts are read-only and use the Python standard library. Run these examples from the repository root with Python 3.9 or later. Replace `../my-course` with your course folder and use a note path relative to it.

```bash
python scripts/prepare.py --list
python scripts/prepare.py paper process
python scripts/lesson.py discover ../my-course
python scripts/lesson.py resume ../my-course planning/lesson.md
python scripts/lesson.py check ../my-course planning/lesson.md
```

## What we tested

During development, four AI reviewers each compared five anonymous drafts on a single topic. The topics were visual question answering, an LSTM, an RC circuit and a solar-cell model. A student-perspective revision was preferred on three topics. A lesson written in two installments was preferred on the LSTM task.

The revision condition used a separate generation turn and produced about 31% more Chinese characters in total than the first drafts. This release incorporates the review into the tutor's guidance for complex lessons. The comparison measured preferences for those drafts. It did not measure learning gains in people or establish a universal advantage for longer answers.
